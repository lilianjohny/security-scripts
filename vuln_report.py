#!/usr/bin/env python3
"""vuln_report.py - summarize a vulnerability scan CSV by severity and host."""
import csv
import sys

SEVERITY_ORDER = ["Critical", "High", "Medium", "Low"]


def load_findings(path):
    try:
        with open(path) as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)


def cvss_score(row):
    """Return the CVSS score as a number, or 0.0 if it is blank or not a number."""
    try:
        return float(row["cvss"])
    except ValueError:
        return 0.0


def count_by(findings, column):
    counts = {}
    for row in findings:
        key = row[column]
        counts[key] = counts.get(key, 0) + 1
    return counts


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "scan.csv"
    findings = load_findings(path)
    print(f"Vulnerability report: {path} ({len(findings)} findings)")

    print("\nBy severity:")
    severity_counts = count_by(findings, "severity")
    for level in SEVERITY_ORDER:
        print(f"  {level:<9} {severity_counts.get(level, 0)}")

    print("\nBy host:")
    host_counts = count_by(findings, "host")
    for host, n in sorted(host_counts.items(), key=lambda pair: pair[1], reverse=True):
        print(f"  {host:<9} {n}")

    print("\nTop 5 by CVSS score:")
    ranked = sorted(findings, key=cvss_score, reverse=True)
    for row in ranked[:5]:
        print(f"  {row['cvss']:>5}  {row['host']:<6} {row['cve']:<15} {row['title']}")

    print("\nLabel check (CVSS 9.0+ but not labelled Critical):")
    flagged = [r for r in findings if cvss_score(r) >= 9.0 and r["severity"] != "Critical"]
    for row in flagged:
        print(f"  {row['host']}: {row['cve']} labelled {row['severity']}, CVSS {row['cvss']}")
    if not flagged:
        print("  none")


if __name__ == "__main__":
    main()
