#Requires -Version 7
<#
.SYNOPSIS
    Audit local Windows accounts and administrators, and export the results to CSV.
#>
param(
    [string]$OutFile = "local_audit_$(Get-Date -Format 'yyyyMMdd_HHmm').csv"
)

$ErrorActionPreference = 'Stop'

# Names of everyone in the local Administrators group, without the "COMPUTER\" prefix
$admins = Get-LocalGroupMember -Group Administrators |
    ForEach-Object { ($_.Name -split '\\')[-1] }

$results = foreach ($user in Get-LocalUser) {
    $isAdmin = $admins -contains $user.Name
    $notes = @()

    if ($user.Enabled -and $isAdmin) {
        $notes += 'Enabled administrator'
    }
    if ($user.Enabled -and -not $user.LastLogon) {
        $notes += 'No local logon recorded (normal for Microsoft accounts - verify)'
    }
    if ($user.Enabled -and $user.PasswordLastSet -and $user.PasswordLastSet -lt (Get-Date).AddDays(-365)) {
        $notes += 'Password older than 1 year'
    }
    if ($user.Name -eq 'Guest' -and $user.Enabled) {
        $notes += 'Guest account enabled'
    }

    [PSCustomObject]@{
        Name            = $user.Name
        Enabled         = $user.Enabled
        Administrator   = $isAdmin
        LastLogon       = $user.LastLogon
        PasswordLastSet = $user.PasswordLastSet
        Status          = if ($notes) { 'REVIEW' } else { 'OK' }
        Notes           = $notes -join '; '
    }
}

$results | Format-Table Name, Enabled, Administrator, Status, Notes -AutoSize -Wrap
$results | Export-Csv -Path $OutFile
Write-Host "Saved $($results.Count) accounts to $OutFile"