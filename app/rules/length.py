from __future__ import annotations

from typing import Any

from app.models import Finding, TemplateInput
from app.rules.base import Rule


class LengthRule(Rule):
    def name(self) -> str:
        return "length"

    def evaluate(self, input: TemplateInput, config: dict[str, Any]) -> list[Finding]:
        lengths = config.get("lengths") or {}
        limits = lengths.get(input.channel) or {}
        findings: list[Finding] = []

        if input.channel == "whatsapp":
            body_limit = int(limits.get("body", 1024))
            header_limit = int(limits.get("header", 60))
            footer_limit = int(limits.get("footer", 60))

            body_len = len(input.template)
            if body_len > body_limit:
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="error",
                        message=f"WhatsApp body is {body_len} characters (limit {body_limit}).",
                        field="template",
                    )
                )

            if input.header:
                h = len(input.header)
                if h > header_limit:
                    findings.append(
                        Finding(
                            rule=self.name(),
                            severity="error",
                            message=f"WhatsApp header is {h} characters (limit {header_limit}).",
                            field="header",
                        )
                    )

            if input.footer:
                f = len(input.footer)
                if f > footer_limit:
                    findings.append(
                        Finding(
                            rule=self.name(),
                            severity="error",
                            message=f"WhatsApp footer is {f} characters (limit {footer_limit}).",
                            field="footer",
                        )
                    )

            if body_limit * 0.9 < body_len <= body_limit:
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="warning",
                        message=(
                            f"WhatsApp body is near the limit "
                            f"({body_len} / {body_limit} characters)."
                        ),
                        field="template",
                    )
                )

            if not input.template.strip():
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="error",
                        message="Template body is empty.",
                        field="template",
                    )
                )

        if input.channel == "email":
            subject_limit = int(limits.get("subject", 78))
            body_limit = int(limits.get("body", 100000))

            if input.subject is None or not input.subject.strip():
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="error",
                        message="Email channel requires a subject line.",
                        field="subject",
                    )
                )
            else:
                s = len(input.subject)
                if s > subject_limit:
                    findings.append(
                        Finding(
                            rule=self.name(),
                            severity="warning",
                            message=(
                                f"Subject is {s} characters — many clients "
                                f"truncate after ~{subject_limit}."
                            ),
                            field="subject",
                        )
                    )

            body_len = len(input.template)
            if body_len > body_limit:
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="error",
                        message=(
                            f"Email body exceeds configured limit "
                            f"({body_len} / {body_limit})."
                        ),
                        field="template",
                    )
                )

            if body_len == 0:
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="error",
                        message="Email body is empty.",
                        field="template",
                    )
                )

        return findings
