from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class EvidencePack:
    """A size-controlled bundle of evidence for one check."""
    rule_id: str
    inputs: List[str]
    extracts: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, Any] = field(default_factory=dict)
    anomalies: List[Dict[str, Any]] = field(default_factory=list)

    def truncate(self, max_chars: int) -> None:
        """Hard truncate long string fields to protect context budgets."""
        def _truncate_obj(obj: Any) -> Any:
            if isinstance(obj, str):
                return obj if len(obj) <= max_chars else (obj[:max_chars] + "…[truncated]")
            if isinstance(obj, list):
                return [_truncate_obj(x) for x in obj]
            if isinstance(obj, dict):
                return {k: _truncate_obj(v) for k, v in obj.items()}
            return obj

        self.extracts = _truncate_obj(self.extracts)
        self.metrics = _truncate_obj(self.metrics)
        self.anomalies = _truncate_obj(self.anomalies)


@dataclass
class RuleResult:
    id: str
    name: str
    ruleset: str
    status: str  # PASS/WARN/FAIL/TODO
    severity: str  # P0/P1/P2
    score: float
    rationale: str
    fixspec: str
    evidence: EvidencePack
    patch_plan: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class AuditResult:
    run_id: str
    base_url: str
    targets: List[str]
    rulesets: List[str]
    rules: List[RuleResult] = field(default_factory=list)
    backlog: List[Dict[str, Any]] = field(default_factory=list)
    artifacts: Dict[str, Any] = field(default_factory=dict)
