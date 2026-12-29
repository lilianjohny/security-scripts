#!/usr/bin/env python3
"""failed_ssh.py - top 10 IPs with failed SSH logins."""
import re
import sys
from pathlib import Path

IP_PATTERN = re.compile(r"\d+\.\d+\.\d+\.\d+")


def main():
    log_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("auth.log")
    if not log_path.is_file():
        print(f"Error: file not found: {log_path}", file=sys.stderr)
        sys.exit(1)

    counts = {}
    total = 0
    with open(log_path) as f:
        for line in f:
            if "Failed" in line:
                total += 1
                match = IP_PATTERN.search(line)
                if match:
                    ip = match.group()
                    counts[ip] = counts.get(ip, 0) + 1

    ranked = sorted(counts.items(), key=lambda pair: pair[1], reverse=True)
    print(f"Top 10 attacking IPs in {log_path}:")
    for ip, n in ranked[:10]:
        print(f"{n:7} {ip}")
    print(f"Total failed attempts: {total}")


if __name__ == "__main__":
    main()
