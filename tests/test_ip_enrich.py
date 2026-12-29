import pytest

from ip_enrich import is_public, verdict


@pytest.mark.parametrize(
    "score, expected",
    [(100, "BLOCK"), (75, "BLOCK"), (74, "REVIEW"), (25, "REVIEW"), (24, "OK"), (0, "OK")],
)
def test_verdict_thresholds(score, expected):
    assert verdict(score) == expected


def test_public_ip_is_public():
    assert is_public("8.8.8.8")


@pytest.mark.parametrize("ip", ["10.0.0.1", "192.168.1.1", "127.0.0.1", "203.0.113.5"])
def test_private_and_reserved_ips_are_not_public(ip):
    assert not is_public(ip)


def test_invalid_ip_is_not_public():
    assert not is_public("999.1.1.1")
