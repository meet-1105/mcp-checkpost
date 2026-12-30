"""Policy and the decisions it produces."""

from enum import Enum


class Decision(Enum):
    """The outcome of one check on a tool call.

    A plain ``Enum`` on purpose: with text values, ``max(DENY, ASK)`` compares spelling.
    """

    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


_STRICTNESS = {Decision.ALLOW: 0, Decision.ASK: 1, Decision.DENY: 2}


def strictest(first: Decision, *rest: Decision) -> Decision:
    """Combine decisions: deny beats ask, and ask beats allow.

    It needs at least one decision, so that "no rule matched" can't become an allow.
    """
    return max((first, *rest), key=_STRICTNESS.__getitem__)


class Policy:
    """The rules loaded from the config file at startup."""
