#Requires -Version 7
#Requires -Modules Microsoft.Graph.Authentication, Microsoft.Graph.Users, Microsoft.Graph.Identity.SignIns
<#
.SYNOPSIS
    Report Entra ID users without MFA and stale accounts, and export the results to CSV.
.NOTES
    Connect first with read-only scopes, for example:
    Connect-MgGraph -TenantId <tenant-id> -Scopes User.Read.All, UserAuthenticationMethod.Read.All
    Add AuditLog.Read.All to include sign-in activity (needs an Entra ID P1/P2 licence).
#>
param(
    [int]$StaleDays = 90,
    [string]$OutFile = "entra_mfa_report_$(Get-Date -Format 'yyyyMMdd_HHmm').csv"
)

$ErrorActionPreference = 'Stop'

if (-not (Get-MgContext)) {
    Write-Host "Not connected to Microsoft Graph. Run Connect-MgGraph first." -ForegroundColor Red
    exit 1
}

# Try to include sign-in activity; fall back cleanly if the tenant cannot provide it
$canSeeSignIns = $true
try {
    $users = Get-MgUser -All -Property Id, DisplayName, UserPrincipalName, AccountEnabled, CreatedDateTime, SignInActivity -ErrorAction Stop
}
catch {
    $canSeeSignIns = $false
    Write-Warning "Sign-in activity unavailable, so the stale-account check is skipped. It needs AuditLog.Read.All and an Entra ID P1/P2 licence."
    $users = Get-MgUser -All -Property Id, DisplayName, UserPrincipalName, AccountEnabled, CreatedDateTime
}

$cutoff = (Get-Date).AddDays(-$StaleDays)
$riskOrder = @{ HIGH = 0; MEDIUM = 1; REVIEW = 2; LOW = 3; OK = 4 }

$report = foreach ($u in $users) {
    $isExternal = $u.UserPrincipalName -like '*#EXT#*'
    $notes = @()

    # Registered authentication methods
    try {
        $types = @(Get-MgUserAuthenticationMethod -UserId $u.Id -ErrorAction Stop |
            ForEach-Object { ($_.AdditionalProperties['@odata.type'] -replace '#microsoft.graph.', '') -replace 'AuthenticationMethod', '' })
        $hasMfa = @($types | Where-Object { $_ -notin 'password', 'email' }).Count -gt 0
        $methods = $types -join ', '
    }
    catch {
        $hasMfa = $null
        $methods = 'ERROR reading methods'
        $notes += 'Could not read authentication methods'
    }

    # Sign-in activity
    $lastSignIn = $null
    if ($canSeeSignIns) {
        $lastSignIn = $u.SignInActivity.LastSignInDateTime
        $stale = if (-not $lastSignIn) { 'Never signed in' }
                 elseif ($lastSignIn -lt $cutoff) { "Yes (over $StaleDays days)" }
                 else { 'No' }
    }
    else {
        $stale = 'Unknown'
    }

    # Risk rating
    if (-not $u.AccountEnabled) {
        $risk = 'LOW'
        $notes += 'Account disabled'
    }
    elseif ($isExternal -and -not $hasMfa) {
        $risk = 'REVIEW'
        $notes += 'External account: MFA is handled by its home identity provider - verify there'
    }
    elseif ($hasMfa -eq $false) {
        $risk = 'HIGH'
        $notes += 'Enabled account without MFA'
    }
    elseif ($stale -like 'Yes*' -or $stale -eq 'Never signed in') {
        $risk = 'MEDIUM'
        $notes += 'Enabled account with no recent sign-in'
    }
    else {
        $risk = 'OK'
    }

    [PSCustomObject]@{
        User       = $u.DisplayName
        UPN        = $u.UserPrincipalName
        Enabled    = $u.AccountEnabled
        Methods    = $methods
        HasMFA     = $hasMfa
        LastSignIn = $lastSignIn
        Stale      = $stale
        Risk       = $risk
        Notes      = $notes -join '; '
    }
}

$report = $report | Sort-Object { $riskOrder[$_.Risk] }, User
$report | Format-Table User, Enabled, HasMFA, Stale, Risk, Notes -AutoSize -Wrap
$report | Export-Csv -Path $OutFile
Write-Host "Saved $($report.Count) users to $OutFile"