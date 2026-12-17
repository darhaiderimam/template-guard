from __future__ import annotations

from typing import Any

from app.models import Finding, TemplateInput
from app.rules.base import Rule


class ExclamationRule(Rule):
    def name(self) -> str:
        return "exclamation"

    def evaluate(self, input: TemplateInput, config: dict[str, Any]) -> list[Finding]:
        excl = config.get("exclamation") or {}
        max_count = int(excl.get("max_count", 2))
        reject_at = int(excl.get("reject_at", 5))
        count = input.full_text().count("!")

        if count <= max_count:
            return []

        severity = "error" if count >= reject_at else "warning"
        return [
            Finding(
                rule=self.name(),
                severity=severity,
                message=(
                    f"Excessive exclamation marks ({count}). "
                    f"Recommended maximum is {max_count} for compliant marketing copy."
                ),
                field="template",
            )
        ]
