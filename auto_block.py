#!/usr/bin/env python3
"""auto_block.py - automated response: enrich suspicious IPs and block them in an Azure NSG.

Playbook: detect -> enrich (AbuseIPDB) -> decide -> act (NSG deny rule) -> audit log.
Runs as a DRY RUN by default and only prints what it would do. Use --apply to change Azure.

Usage:
  python3 failed_ssh.py auth.log | python3 auto_block.py --rg RG --nsg NSG
  python3 auto_block.py --ip 203.0.113.5 --attempts 40 --rg RG --nsg NSG --apply
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime

from ip_enrich import check_ip, is_public

LINE_PATTERN = re.compile(r"^\s*(\d+)\s+(\d+\.\d+\.\d+\.\d+)\s*$")
AUDIT_LOG = "responder_audit.jsonl"


def parse_alerts(lines):
    """Read 'count ip' lines (failed_ssh.py output) into (ip, attempts) pairs."""
    alerts = []
    for line in lines:
        match = LINE_PATTERN.match(line)
        if match:
            alerts.append((match.group(2), int(match.group(1))))
    return alerts


def decide(attempts, score, min_attempts, min_score):
    """BLOCK only when both the local evidence and the threat intel agree."""
    if attempts >= min_attempts and score >= min_score:
        return "BLOCK"
    if attempts >= min_attempts or score >= min_score:
        return "MONITOR"
    return "IGNORE"


def rule_name(ip):
    return "auto-block-" + ip.replace(".", "-")


def block_command(rg, nsg, ip, priority, reason):
    return [
        "az", "network", "nsg", "rule", "create",
        "--resource-group", rg,
        "--nsg-name", nsg,
        "--name", rule_name(ip),
        "--priority", str(priority),
        "--direction", "Inbound",
        "--access", "Deny",
        "--protocol", "*",
        "--source-address-prefixes", f"{ip}/32",
        "--destination-port-ranges", "*",
        "--description", reason,
        "--output", "none",
    ]


def existing_rules(rg, nsg):
    result = subprocess.run(
        ["az", "network", "nsg", "rule", "list", "--resource-group", rg,
         "--nsg-name", nsg, "--output", "json"],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def next_priority(rules, start=200):
    used = {r["priority"] for r in rules}
    priority = start
    while priority in used:
        priority += 1
    return priority


def audit(entry):
    entry["time"] = datetime.now(UTC).isoformat()
    with open(AUDIT_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rg", required=True, help="resource group of the NSG")
    parser.add_argument("--nsg", required=True, help="network security group name")
    parser.add_argument("--ip", help="a single IP to evaluate (instead of stdin)")
    parser.add_argument("--attempts", type=int, default=0, help="failed attempts for --ip")
    parser.add_argument("--min-attempts", type=int, default=20)
    parser.add_argument("--min-score", type=int, default=75)
    parser.add_argument("--allow", action="append", default=[], help="never block this IP")
    parser.add_argument("--apply", action="store_true", help="really create NSG rules")
    args = parser.parse_args()

    key = os.environ.get("ABUSEIPDB_KEY")
    if not key:
        print("Error: ABUSEIPDB_KEY is not set. Run: source ~/.secrets/abuseipdb.env",
              file=sys.stderr)
        sys.exit(2)

    alerts = [(args.ip, args.attempts)] if args.ip else parse_alerts(sys.stdin)
    if not alerts:
        print("Error: no alerts to process", file=sys.stderr)
        sys.exit(1)

    mode = "APPLY" if args.apply else "DRY RUN"
    print(f"Mode: {mode}  (block when attempts >= {args.min_attempts} "
          f"and AbuseIPDB score >= {args.min_score})")

    rules = existing_rules(args.rg, args.nsg) if args.apply else []
    names = {r["name"] for r in rules}

    for ip, attempts in alerts:
        entry = {"ip": ip, "attempts": attempts, "mode": mode}
        if ip in args.allow:
            entry["action"] = "SKIP-ALLOWLIST"
        elif not is_public(ip):
            entry["action"] = "SKIP-PRIVATE"
        else:
            score = check_ip(ip, key)["abuseConfidenceScore"]
            entry["score"] = score
            entry["action"] = decide(attempts, score, args.min_attempts, args.min_score)

        if entry["action"] == "BLOCK":
            reason = f"Auto-blocked: AbuseIPDB score {entry['score']}, {attempts} failed SSH attempts"
            if rule_name(ip) in names:
                entry["action"] = "ALREADY-BLOCKED"
            elif args.apply:
                priority = next_priority(rules)
                subprocess.run(block_command(args.rg, args.nsg, ip, priority, reason), check=True)
                rules.append({"name": rule_name(ip), "priority": priority})
                names.add(rule_name(ip))
                entry["rule"] = rule_name(ip)
            else:
                cmd = block_command(args.rg, args.nsg, ip, "<next free>", reason)
                print("  would run: " + " ".join(cmd))

        print(f"  {entry['action']:<16} {ip:<15} attempts={attempts:<4} score={entry.get('score', '-')}")
        audit(entry)

    print(f"Audit log: {AUDIT_LOG}")


if __name__ == "__main__":
    main()
