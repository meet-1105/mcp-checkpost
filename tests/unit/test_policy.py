from operator import ge, gt, le, lt

import pytest

from mcp_checkpost.domain.policy import Decision, strictest

ALLOW, ASK, DENY = Decision.ALLOW, Decision.ASK, Decision.DENY


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        (ALLOW, ALLOW, ALLOW),
        (ALLOW, ASK, ASK),
        (ASK, ALLOW, ASK),
        (ALLOW, DENY, DENY),
        (DENY, ALLOW, DENY),
        (ASK, ASK, ASK),
        (ASK, DENY, DENY),
        (DENY, ASK, DENY),
        (DENY, DENY, DENY),
    ],
)
def test_the_stricter_decision_wins_in_both_orders(
    first: Decision, second: Decision, expected: Decision
) -> None:
    assert strictest(first, second) is expected


def test_one_deny_wins_among_many() -> None:
    assert strictest(ALLOW, ASK, DENY, ASK, ALLOW) is DENY


def test_a_single_decision_is_returned_unchanged() -> None:
    assert [strictest(decision) for decision in Decision] == list(Decision)


def test_no_decisions_is_an_error_not_an_allow() -> None:
    with pytest.raises(TypeError):
        strictest()  # type: ignore[call-arg]


@pytest.mark.parametrize("compare", [lt, le, gt, ge])
def test_decisions_cannot_be_compared_as_text(compare: object) -> None:
    assert callable(compare)
    with pytest.raises(TypeError):
        compare(DENY, ASK)
