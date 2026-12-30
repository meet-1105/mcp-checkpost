"""Ports: the interfaces that use cases need and ``infrastructure`` implements.

Methods are added by the milestone that first needs them.
"""

from typing import Protocol


class PinRepository(Protocol):
    """Stores tool pins and their version history."""


class UpstreamClient(Protocol):
    """Sends requests to an upstream MCP server and returns its raw JSON."""


class Detector(Protocol):
    """Walks every string in a raw JSON object and reports findings."""


class Clock(Protocol):
    """Supplies the current time."""


class Signer(Protocol):
    """Signs and verifies the ``requestState`` envelope."""
