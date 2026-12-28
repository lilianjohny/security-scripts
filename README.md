# Security Scripts

Bash and Python tools for Linux security monitoring, built while training for infrastructure security roles.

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
- Secrets management: API keys kept in environment variables, never in code
- Log analysis with grep, awk, sort and uniq
- Regex for extracting IP addresses
- Scheduling with cron
