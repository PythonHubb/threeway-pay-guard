"""Runs every rule and combines the results: the most serious decision wins."""
from __future__ import annotations

from dataclasses import dataclass, replace

from app.models import Decision
from app.rules.checks import CheckResult, MatchCheck, MatchContext


@dataclass(frozen=True)
class MatchResult:
    decision: Decision
    results: tuple[CheckResult, ...]
    approved_by: str | None = None   # set when a valid manager approval turned ASK_MANAGER into PAY

    @property
    def problems(self) -> list[CheckResult]:
        return [r for r in self.results if r.decision is not Decision.PAY]

    @property
    def raw_decision(self) -> Decision:
        """The rules' decision before any manager approval."""
        return max((r.decision for r in self.results), key=lambda d: d.severity, default=Decision.PAY)

    @property
    def main_reason(self) -> str:
        if self.approved_by:
            return f"Approved by manager {self.approved_by}: " + "; ".join(r.reason for r in self.problems)
        worst = [r for r in self.results if r.decision is self.decision]
        return worst[0].reason if worst and self.decision is not Decision.PAY else "All checks passed."

    @property
    def next_step(self) -> str:
        if self.decision is Decision.PAY:
            return "Invoice is ready to pay."
        worst = [r for r in self.results if r.decision is self.decision]
        return worst[0].next_step

    def with_manager_approval(self, manager_name: str) -> "MatchResult":
        """Only an ASK_MANAGER result can be turned into PAY by an approval. HOLD can never be bypassed."""
        if self.raw_decision is not Decision.ASK_MANAGER:
            return self
        return replace(self, decision=Decision.PAY, approved_by=manager_name)


class MatchEngine:
    """Composition: the engine HAS a list of rules. Adding a rule needs no change here."""

    def __init__(self, checks: list[MatchCheck]):
        self._checks = list(checks)

    def evaluate(self, ctx: MatchContext) -> MatchResult:
        results = tuple(check.run(ctx) for check in self._checks)  # polymorphic call
        decision = max((r.decision for r in results), key=lambda d: d.severity, default=Decision.PAY)
        return MatchResult(decision, results)
