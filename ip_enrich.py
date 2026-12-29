#!/usr/bin/env python3
"""ip_enrich.py - look up IP reputation on AbuseIPDB.

Usage:
  python3 ip_enrich.py 8.8.8.8 1.2.3.4
  python3 failed_ssh.py auth.log | python3 ip_enrich.py
"""
import ipaddress
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API_URL = "https://api.abuseipdb.com/api/v2/check"
IP_PATTERN = re.compile(r"\d+\.\d+\.\d+\.\d+")


def get_ips():
    """IPs from the command line, or else from text piped in."""
    text = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else sys.stdin.read()
    ips = []
    for ip in IP_PATTERN.findall(text):
        if ip not in ips:
            ips.append(ip)
    return ips


def is_public(ip):
    try:
        return ipaddress.ip_address(ip).is_global
    except ValueError:
        return False


def check_ip(ip, key):
    query = urllib.parse.urlencode({"ipAddress": ip, "maxAgeInDays": 90})
    request = urllib.request.Request(
        f"{API_URL}?{query}",
        headers={"Key": key, "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=10) as resp:
        return json.load(resp)["data"]


def verdict(score):
    if score >= 75:
        return "BLOCK"
    if score >= 25:
        return "REVIEW"
    return "OK"


def main():
    key = os.environ.get("ABUSEIPDB_KEY")
    if not key:
        print("Error: ABUSEIPDB_KEY is not set. Run: source ~/.secrets/abuseipdb.env", file=sys.stderr)
        sys.exit(2)

    ips = get_ips()
    if not ips:
        print("Error: no IP addresses given", file=sys.stderr)
        sys.exit(1)

    print(f"{'SCORE':>5}  {'VERDICT':<7}  {'IP':<15}  {'CC':<2}  {'REPORTS':>7}  ISP")
    for ip in ips:
        if not is_public(ip):
            print(f"{'-':>5}  {'SKIP':<7}  {ip:<15}  reserved or private address, not looked up")
            continue
        try:
            data = check_ip(ip, key)
        except urllib.error.HTTPError as err:
            if err.code == 401:
                print("Error: AbuseIPDB rejected the API key (401)", file=sys.stderr)
                sys.exit(1)
            if err.code == 429:
                print("Error: daily rate limit reached (429). Try again later.", file=sys.stderr)
                sys.exit(1)
            print(f"{'-':>5}  {'ERROR':<7}  {ip:<15}  HTTP {err.code}")
            continue
        except urllib.error.URLError as err:
            print(f"Error: cannot reach AbuseIPDB: {err.reason}", file=sys.stderr)
            sys.exit(1)

        score = data["abuseConfidenceScore"]
        print(f"{score:>5}  {verdict(score):<7}  {ip:<15}  {data.get('countryCode') or '--':<2}  "
              f"{data['totalReports']:>7}  {data.get('isp') or ''}")
        time.sleep(1)


if __name__ == "__main__":
    main()
