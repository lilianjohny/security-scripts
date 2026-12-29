import pytest

from auto_block import block_command, decide, next_priority, parse_alerts, rule_name


@pytest.mark.parametrize(
    "attempts, score, expected",
    [(50, 90, "BLOCK"), (20, 75, "BLOCK"), (50, 10, "MONITOR"), (5, 90, "MONITOR"), (5, 10, "IGNORE")],
)
def test_decide_needs_both_signals_to_block(attempts, score, expected):
    assert decide(attempts, score, min_attempts=20, min_score=75) == expected


def test_parse_alerts_reads_failed_ssh_output():
    lines = ["Top 10 attacking IPs in auth.log:", "     84 203.0.113.5", "Total failed attempts: 400"]
    assert parse_alerts(lines) == [("203.0.113.5", 84)]


def test_next_priority_skips_used_numbers():
    assert next_priority([{"priority": 200}, {"priority": 201}]) == 202
    assert next_priority([]) == 200


def test_block_command_denies_only_that_ip():
    cmd = block_command("rg", "nsg", "198.51.100.7", 200, "test")
    assert cmd[cmd.index("--access") + 1] == "Deny"
    assert cmd[cmd.index("--source-address-prefixes") + 1] == "198.51.100.7/32"
    assert cmd[cmd.index("--name") + 1] == rule_name("198.51.100.7") == "auto-block-198-51-100-7"
