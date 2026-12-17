from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

Severity = Literal["info", "warning", "error"]
Verdict = Literal["APPROVE", "REVISE", "REJECT"]


class TemplateInput(BaseModel):
    channel: str
    template: str
    category: Optional[str] = None
    subject: Optional[str] = None
    header: Optional[str] = None
    footer: Optional[str] = None

    def full_text(self) -> str:
        parts = [
            p
            for p in (self.subject, self.header, self.template, self.footer)
            if p is not None and p != ""
        ]
        return "\n".join(parts)


class Finding(BaseModel):
    rule: str
    severity: Severity
    message: str
    field: Optional[str] = None


class CategoryHint(BaseModel):
    suggested: Optional[str] = None
    confidence: str = "low"
    signals: list[str] = Field(default_factory=list)


class CheckRequest(BaseModel):
    channel: str
    template: str
    category: Optional[str] = None
    subject: Optional[str] = None
    header: Optional[str] = None
    footer: Optional[str] = None


class FindingSummary(BaseModel):
    errors: int
    warnings: int
    info: int


class CheckResponse(BaseModel):
    verdict: Verdict
    channel: str
    category: Optional[str] = None
    category_hint: Optional[CategoryHint] = None
    findings: list[Finding] = Field(default_factory=list)
    summary: FindingSummary
    meta: dict[str, Any] = Field(default_factory=dict)


class CheckResult:
    APPROVE: Verdict = "APPROVE"
    REVISE: Verdict = "REVISE"
    REJECT: Verdict = "REJECT"

    def __init__(
        self,
        verdict: Verdict,
        findings: list[Finding],
        channel: str,
        category: Optional[str] = None,
        category_hint: Optional[dict[str, Any]] = None,
        meta: Optional[dict[str, Any]] = None,
    ) -> None:
        self.verdict = verdict
        self.findings = findings
        self.channel = channel
        self.category = category
        self.category_hint = category_hint
        self.meta = meta or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "channel": self.channel,
            "category": self.category,
            "category_hint": self.category_hint,
            "findings": [f.model_dump() for f in self.findings],
            "summary": {
                "errors": sum(1 for f in self.findings if f.severity == "error"),
                "warnings": sum(1 for f in self.findings if f.severity == "warning"),
                "info": sum(1 for f in self.findings if f.severity == "info"),
            },
            "meta": self.meta,
        }
