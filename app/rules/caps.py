from __future__ import annotations

import re
from typing import Any

from app.models import Finding, TemplateInput
from app.rules.base import Rule

_PLACEHOLDER_RE = re.compile(r"\{\{[^}]*\}\}")


class CapsRatioRule(Rule):
    def name(self) -> str:
        return "caps_ratio"

    def evaluate(self, input: TemplateInput, config: dict[str, Any]) -> list[Finding]:
        caps_cfg = config.get("caps") or {}
        max_ratio = float(caps_cfg.get("max_ratio", 0.35))
        min_letters = int(caps_cfg.get("min_letters", 20))
        text = input.full_text()

        stripped = _PLACEHOLDER_RE.sub("", text)
        letters = re.sub(r"[^a-zA-Z]", "", stripped)
        total = len(letters)

        if total < min_letters:
            return []

        upper = re.sub(r"[^A-Z]", "", letters)
        ratio = len(upper) / total

        if ratio <= max_ratio:
            return []

        severity = "error" if ratio >= 0.6 else "warning"
        return [
            Finding(
                rule=self.name(),
                severity=severity,
                message=(
                    f"Excessive ALL CAPS ({ratio * 100:.0f}% of letters). "
                    f"Keep under {max_ratio * 100:.0f}% to reduce spam filters "
                    "and Meta rejection risk."
                ),
                field="template",
            )
        ]
