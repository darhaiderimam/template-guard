from __future__ import annotations

from typing import Any

from app.models import Finding, TemplateInput
from app.rules.base import Rule


class CategoryHintRule(Rule):
    def name(self) -> str:
        return "category_hint"

    def evaluate(self, input: TemplateInput, config: dict[str, Any]) -> list[Finding]:
        hint = self.hint(input, config)
        findings: list[Finding] = []

        signals = hint["signals"]
        signal_text = "none" if not signals else ", ".join(signals)
        findings.append(
            Finding(
                rule=self.name(),
                severity="info",
                message=(
                    f"Category hint: {hint['suggested'] or 'UNKNOWN'} "
                    f"(confidence: {hint['confidence']}). Signals: {signal_text}."
                ),
                field="category",
            )
        )

        declared = input.category.upper() if input.category else None
        suggested = hint["suggested"]

        if (
            declared is not None
            and suggested is not None
            and declared != suggested
            and hint["confidence"] != "low"
        ):
            findings.append(
                Finding(
                    rule=self.name(),
                    severity="warning",
                    message=(
                        f"Declared category {declared} may not match content "
                        f"(heuristic suggests {suggested}). Mis-categorization is a "
                        "common Meta rejection reason."
                    ),
                    field="category",
                )
            )

        return findings

    def hint(self, input: TemplateInput, config: dict[str, Any]) -> dict[str, Any]:
        text = input.full_text().lower()
        hints = config.get("category_hints") or {}
        utility_signals = hints.get("utility_signals") or []
        marketing_signals = hints.get("marketing_signals") or []

        utility_hits = [
            str(s) for s in utility_signals if str(s).lower() in text
        ]
        marketing_hits = [
            str(s) for s in marketing_signals if str(s).lower() in text
        ]

        u = len(utility_hits)
        m = len(marketing_hits)

        if u == 0 and m == 0:
            return {"suggested": None, "confidence": "low", "signals": []}

        if m > u:
            confidence = "high" if m >= 3 or (m - u) >= 2 else "medium"
            return {
                "suggested": "MARKETING",
                "confidence": confidence,
                "signals": marketing_hits[:8],
            }

        if u > m:
            confidence = "high" if u >= 3 or (u - m) >= 2 else "medium"
            return {
                "suggested": "UTILITY",
                "confidence": confidence,
                "signals": utility_hits[:8],
            }

        merged = list(dict.fromkeys(utility_hits + marketing_hits))
        return {"suggested": None, "confidence": "low", "signals": merged}
