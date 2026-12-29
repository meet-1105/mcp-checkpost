"""Findings: the explainable output of every detector and guard."""


class RuleId:
    """Stable identifier of the rule that produced a finding, such as ``B-DESC-001``."""


class Severity:
    """How serious a finding is."""


class Finding:
    """One rule hit: rule ID, severity, field path, evidence span and detector tier."""
