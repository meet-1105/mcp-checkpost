"""Per-tenant policy and the decisions it produces."""

from enum import StrEnum


class Decision(StrEnum):
    """The outcome of evaluating policy for a tool call."""

    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"


class Policy:
    """One version of a tenant's policy document."""
