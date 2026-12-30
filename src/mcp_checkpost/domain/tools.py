"""Tool definitions, their fingerprints, and their pin status."""

from enum import StrEnum


class ToolDefinition:
    """A tool exactly as the upstream sent it, held as raw JSON."""


class Fingerprint:
    """SHA-256 over the RFC 8785 canonical JSON of the full raw tool object."""


class PinStatus(StrEnum):
    """Where a pinned tool is in the approval lifecycle."""

    QUARANTINED = "quarantined"
    APPROVED = "approved"
    REJECTED = "rejected"
