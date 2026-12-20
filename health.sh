#!/bin/bash
# failed_ssh.sh - top 10 IPs with failed SSH logins
log="${1:-auth.log}"

if [[ ! -f "$log" ]]; then
  echo "Error: file not found: $log"
  exit 1
fi

echo "Top 10 attacking IPs in $log:"
grep "Failed" "$log" | grep -oE "[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+" | sort | uniq -c | sort -nr | head -10
echo "Total failed attempts: $(grep -c "Failed" "$log")"

