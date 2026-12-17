from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import yaml

from app.models import CheckResult, Finding, TemplateInput
from app.rules import (
    CapsRatioRule,
    CategoryHintRule,
    ExclamationRule,
    LengthRule,
    OptOutRule,
    PlaceholderRule,
    SpamPhraseRule,
    UrlRule,
)
from app.rules.base import Rule

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config" / "rules.yaml"


def load_config(path: Optional[Path | str] = None) -> dict[str, Any]:
    config_path = Path(path) if path else DEFAULT_CONFIG
    with config_path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid rules config at {config_path}")
    return data


class TemplateChecker:
    def __init__(
        self,
        config: dict[str, Any],
        rules: Optional[list[Rule]] = None,
    ) -> None:
        self.config = config
        self.category_hint_rule = CategoryHintRule()
        self.rules: list[Rule] = rules or [
            LengthRule(),
            PlaceholderRule(),
            SpamPhraseRule(),
            CapsRatioRule(),
            ExclamationRule(),
            OptOutRule(),
            self.category_hint_rule,
            UrlRule(),
        ]

    @classmethod
    def from_config_file(cls, path: Optional[Path | str] = None) -> TemplateChecker:
        return cls(load_config(path))

    def check(self, input: TemplateInput) -> CheckResult:
        channels = self.config.get("channels") or ["whatsapp", "email"]
        if input.channel not in channels:
            return CheckResult(
                CheckResult.REJECT,
                [
                    Finding(
                        rule="channel",
                        severity="error",
                        message=(
                            f'Unsupported channel "{input.channel}". '
                            f'Use: {", ".join(channels)}.'
                        ),
                        field="channel",
                    )
                ],
                input.channel,
                input.category,
            )

        category = input.category.upper() if input.category else None
        if category is not None:
            allowed = [str(c).upper() for c in (self.config.get("categories") or [])]
            if allowed and category not in allowed:
                return CheckResult(
                    CheckResult.REJECT,
                    [
                        Finding(
                            rule="category",
                            severity="error",
                            message=(
                                f'Unsupported category "{category}". '
                                f'Use: {", ".join(allowed)}.'
                            ),
                            field="category",
                        )
                    ],
                    input.channel,
                    category,
                )

        normalized = TemplateInput(
            channel=input.channel,
            template=input.template,
            category=category,
            subject=input.subject,
            header=input.header,
            footer=input.footer,
        )

        findings: list[Finding] = []
        for rule in self.rules:
            findings.extend(rule.evaluate(normalized, self.config))

        hint = self.category_hint_rule.hint(normalized, self.config)
        verdict = self._resolve_verdict(findings)

        return CheckResult(
            verdict,
            findings,
            normalized.channel,
            normalized.category,
            hint,
            {
                "body_length": len(normalized.template),
                "rules_run": len(self.rules),
            },
        )

    def check_payload(self, payload: dict[str, Any]) -> CheckResult:
        channel = str(payload.get("channel") or "").strip().lower()
        template = str(payload.get("template") or "")
        raw_category = payload.get("category")
        category = (
            str(raw_category)
            if raw_category is not None and str(raw_category) != ""
            else None
        )
        subject = (
            str(payload["subject"]) if payload.get("subject") is not None else None
        )
        header = str(payload["header"]) if payload.get("header") is not None else None
        footer = str(payload["footer"]) if payload.get("footer") is not None else None

        return self.check(
            TemplateInput(
                channel=channel,
                template=template,
                category=category,
                subject=subject,
                header=header,
                footer=footer,
            )
        )

    @staticmethod
    def _resolve_verdict(findings: list[Finding]) -> str:
        for finding in findings:
            if finding.severity == "error":
                return CheckResult.REJECT
        for finding in findings:
            if finding.severity == "warning":
                return CheckResult.REVISE
        return CheckResult.APPROVE
