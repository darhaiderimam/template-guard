from __future__ import annotations

from typing import Any

from app.models import Finding, TemplateInput
from app.rules.base import Rule


class OptOutRule(Rule):
    def name(self) -> str:
        return "opt_out"

    def evaluate(self, input: TemplateInput, config: dict[str, Any]) -> list[Finding]:
        opt = config.get("opt_out") or {}
        required_for = [str(c).upper() for c in (opt.get("required_for") or ["MARKETING"])]
        phrases = opt.get("phrases") or []

        category = input.category.upper() if input.category else None
        if category is None or category not in required_for:
            return []

        text = input.full_text().lower()
        for phrase in phrases:
            if str(phrase).lower() in text:
                return []

        field = "body" if input.channel == "email" else "footer"
        example = (
            '"Reply STOP to opt out"'
            if input.channel == "whatsapp"
            else '"Unsubscribe" / manage preferences'
        )
        return [
            Finding(
                rule=self.name(),
                severity="error",
                message=f"Marketing templates must include opt-out language (e.g. {example}).",
                field=field,
            )
        ]
