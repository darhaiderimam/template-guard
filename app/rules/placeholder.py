from __future__ import annotations

import re
from typing import Any

from app.models import Finding, TemplateInput
from app.rules.base import Rule

_PLACEHOLDER_RE = re.compile(r"\{\{\s*([^}]+?)\s*\}\}")
_NAMED_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


class PlaceholderRule(Rule):
    def name(self) -> str:
        return "placeholders"

    def evaluate(self, input: TemplateInput, config: dict[str, Any]) -> list[Finding]:
        findings: list[Finding] = []
        text = input.full_text()

        if text.count("{{") != text.count("}}"):
            findings.append(
                Finding(
                    rule=self.name(),
                    severity="error",
                    message="Unbalanced placeholder braces — every {{ must have a matching }}.",
                    field="template",
                )
            )

        tokens = [m.strip() for m in _PLACEHOLDER_RE.findall(text)]
        if not tokens:
            return findings

        numeric: list[int] = []
        named: list[str] = []
        invalid: list[str] = []

        for token in tokens:
            if token == "":
                invalid.append(token)
            elif token.isdigit():
                numeric.append(int(token))
            elif _NAMED_RE.match(token):
                named.append(token)
            else:
                invalid.append(token)

        for bad in invalid:
            findings.append(
                Finding(
                    rule=self.name(),
                    severity="error",
                    message=(
                        f'Invalid placeholder "{{{{{bad}}}}}" — '
                        "use {{1}} style numbers or {{name}} identifiers."
                    ),
                    field="template",
                )
            )

        if numeric and named:
            findings.append(
                Finding(
                    rule=self.name(),
                    severity="warning",
                    message=(
                        "Mixed numeric ({{1}}) and named ({{name}}) placeholders — "
                        "prefer one style for Meta/ESP compatibility."
                    ),
                    field="template",
                )
            )

        if numeric:
            unique = sorted(set(numeric))
            expected = list(range(1, len(unique) + 1))
            if unique != expected:
                found = ", ".join(f"{{{{{n}}}}}" for n in unique)
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="error",
                        message=(
                            "Numeric placeholders must be sequential starting at 1. "
                            f"Found: {found}."
                        ),
                        field="template",
                    )
                )

            seen_order: list[int] = []
            for n in numeric:
                if n not in seen_order:
                    seen_order.append(n)
            if seen_order != sorted(seen_order):
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="warning",
                        message=(
                            "Numeric placeholders appear out of order. "
                            "Introduce {{1}} before {{2}}, and so on."
                        ),
                        field="template",
                    )
                )

        seen_named: set[str] = set()
        dup_named: list[str] = []
        for name in named:
            if name in seen_named and name not in dup_named:
                dup_named.append(name)
            seen_named.add(name)
        if dup_named:
            findings.append(
                Finding(
                    rule=self.name(),
                    severity="info",
                    message="Repeated named placeholders: " + ", ".join(dup_named) + ".",
                    field="template",
                )
            )

        return findings
