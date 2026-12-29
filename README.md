# Security Scripts

Bash, Python and PowerShell tools for security monitoring, built while training for infrastructure security roles.

## Scripts

### failed_ssh.sh: SSH brute-force analyzer
Finds the top 10 IP addresses with failed SSH logins in an auth log.

```bash
./failed_ssh.sh /var/log/auth.log
```

Sample output:
```
Top 10 attacking IPs in auth.log:
     84 203.0.113.5
     68 198.51.100.7
Total failed attempts: 400
```

### failed_ssh.py: Python version
Same analysis as `failed_ssh.sh`, written in Python.

```bash
python3 failed_ssh.py /var/log/auth.log
```

### ip_enrich.py: IP reputation lookup
Checks IP addresses against the AbuseIPDB threat-intelligence API and gives each a verdict (BLOCK / REVIEW / OK). Skips private and reserved addresses, handles bad keys (401) and rate limits (429).

```bash
source ~/.secrets/abuseipdb.env
python3 ip_enrich.py 8.8.8.8
python3 failed_ssh.py /var/log/auth.log | python3 ip_enrich.py
```

The API key is read from the `ABUSEIPDB_KEY` environment variable and is never stored in code or committed.

### vuln_report.py: vulnerability scan report
Summarizes a vulnerability scan CSV by severity and host, ranks the top findings by CVSS score, and flags findings scored 9.0+ that are not labelled Critical.

```bash
python3 vuln_report.py samples/scan.csv
```

### local_audit.ps1: Windows local account audit
Lists local accounts and Administrators group members, marks each account OK or REVIEW (enabled administrators, old passwords, enabled Guest, no recorded logon), and exports the results to CSV as audit evidence. Requires PowerShell 7 on Windows.

```powershell
.\local_audit.ps1
.\local_audit.ps1 -OutFile audit.csv
```

Audit output contains real account names, so `local_audit_*.csv` is excluded from the repository.

### entra_mfa_report.ps1: Entra ID MFA and stale-account report
Uses Microsoft Graph PowerShell with read-only scopes to list every Entra ID user's registered authentication methods, flag enabled accounts without MFA, check for stale accounts (when sign-in data is available), rank each user by risk and export the results to CSV.

```powershell
Connect-MgGraph -TenantId <tenant-id> -Scopes User.Read.All, UserAuthenticationMethod.Read.All
.\entra_mfa_report.ps1 -StaleDays 90
```

Report output contains real user names, so `entra_mfa_report_*.csv` is excluded from the repository.

### terraform/azure-vm: hardened Azure Linux VM (Terraform)
Infrastructure as code for a small Linux VM: resource group, virtual network and subnet, a network security group that allows SSH only from one IP address (`/32`), and an Ubuntu 24.04 VM with SSH-key-only login (password authentication disabled). All resources are tagged.

```bash
cd terraform/azure-vm
terraform init
terraform plan -var "my_ip=YOUR_PUBLIC_IP" -out tfplan
terraform apply tfplan
terraform plan -destroy -var "my_ip=YOUR_PUBLIC_IP" -out destroy.tfplan
terraform apply destroy.tfplan
```

VM size availability and vCPU quota vary by subscription and region. If the default size fails, check with `az vm list-skus` and `az vm list-usage` and pass another size with `-var "vm_size=..."`. State files, saved plans and `.tfvars` files are excluded from the repository.

### ansible/harden.yml: Ubuntu server hardening (Ansible)
Idempotent playbook that disables root and password SSH login, limits authentication attempts, turns on the UFW firewall (deny inbound, rate-limited SSH), runs auditd and enables automatic security updates. SSH settings are validated with `sshd -t` before the service restarts.

```bash
cd ansible
cp inventory.example.ini inventory.ini   # then set your server address
ansible-playbook harden.yml --check --diff
ansible-playbook harden.yml
```

Tested against an Azure VM built with `terraform/azure-vm`: the first run changed 5 items, the second run changed 0. The real `inventory.ini` is excluded from the repository.

### auto_block.py: automated response (enrich and block)
A small SOAR-style playbook: reads suspicious IPs (for example `failed_ssh.py` output), enriches each one with AbuseIPDB, and blocks it with a narrow Azure NSG deny rule only when both signals agree (failed attempts and threat score). Every decision is written to a JSON audit log.

```bash
source ~/.secrets/abuseipdb.env
python3 failed_ssh.py /var/log/auth.log | python3 auto_block.py --rg RG --nsg NSG          # dry run
python3 auto_block.py --ip 198.51.100.7 --attempts 40 --rg RG --nsg NSG --apply           # make changes
```

Guardrails: dry run by default, allowlist (`--allow`), never blocks private or reserved addresses, skips IPs that are already blocked, `/32` rules with a reason in the description, and no shell string building. Tested live: the first run created the deny rule, the second reported `ALREADY-BLOCKED`. The audit log (`*.jsonl`) is excluded from the repository.

### health.sh: server health check
Checks disk and memory usage against limits, logs OK/WARNING with timestamps, and runs every 15 minutes with cron.

```bash
*/15 * * * * /path/to/security-scripts/health.sh
```

## Skills shown
- Bash scripting with `set -euo pipefail`, functions and argument handling
- Python: file handling, regex, dictionaries and command-line arguments
- Python: CSV parsing, error handling and data validation
- Python: REST APIs, JSON, HTTP error handling and rate limiting
- PowerShell 7: object pipeline, custom objects, parameters and CSV export
- Microsoft Graph PowerShell: Entra ID identity reporting with least-privilege scopes
- Windows security auditing: local accounts and administrator membership
- Secrets management: API keys kept in environment variables, never in code
- Terraform: Azure networking, NSG rules, Linux VMs, variables, saved plans and state handling
- Ansible: idempotent Linux hardening (SSH, UFW, auditd, automatic updates)
- Security automation: enrichment, guarded decisions, cloud response actions and audit logging
- Log analysis with grep, awk, sort and uniq
- Regex for extracting IP addresses
- Scheduling with cron
