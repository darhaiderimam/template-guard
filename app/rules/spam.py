from __future__ import annotations

from typing import Any

from app.models import Finding, TemplateInput
from app.rules.base import Rule


class SpamPhraseRule(Rule):
    def name(self) -> str:
        return "spam_phrases"

    def evaluate(self, input: TemplateInput, config: dict[str, Any]) -> list[Finding]:
        phrases = config.get("spam_phrases") or []
        text = input.full_text().lower()
        hits: list[str] = []

        for phrase in phrases:
            needle = str(phrase).lower()
            if needle and needle in text:
                hits.append(str(phrase))

        if not hits:
            return []

        severity = "error" if len(hits) >= 3 else "warning"
        quoted = ", ".join(f'"{p}"' for p in hits)
        plural = "" if len(hits) == 1 else "s"
        return [
            Finding(
                rule=self.name(),
                severity=severity,
                message=f"Spam-risk phrase{plural} detected: {quoted}.",
                field="template",
            )
        ]
