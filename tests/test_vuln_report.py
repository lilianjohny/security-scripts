from vuln_report import count_by, cvss_score


def test_cvss_score_reads_number():
    assert cvss_score({"cvss": "9.8"}) == 9.8


def test_cvss_score_bad_value_becomes_zero():
    assert cvss_score({"cvss": "N/A"}) == 0.0
    assert cvss_score({"cvss": ""}) == 0.0


def test_count_by_counts_each_value():
    rows = [{"severity": "High"}, {"severity": "Low"}, {"severity": "High"}]
    assert count_by(rows, "severity") == {"High": 2, "Low": 1}
