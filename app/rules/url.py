from __future__ import annotations

import re
from typing import Any, Optional
from urllib.parse import urlparse

from app.models import Finding, TemplateInput
from app.rules.base import Rule

_HTTP_URL_RE = re.compile(r'https?://[^\s<>"\']+', re.IGNORECASE)
_WWW_RE = re.compile(r'\bwww\.[^\s<>"\']+', re.IGNORECASE)


class UrlRule(Rule):
    def name(self) -> str:
        return "urls"

    def evaluate(self, input: TemplateInput, config: dict[str, Any]) -> list[Finding]:
        findings: list[Finding] = []
        text = input.full_text()
        urls_cfg = config.get("urls") or {}
        shorteners = urls_cfg.get("warn_shorteners") or []
        max_map = urls_cfg.get("max_urls") or {}
        max_urls = int(max_map.get(input.channel, 5))

        urls = list(_HTTP_URL_RE.findall(text))
        for w in _WWW_RE.findall(text):
            if not re.search(r"https?://", w, re.IGNORECASE):
                urls.append(w)

        urls = list(dict.fromkeys(urls))
        count = len(urls)

        if count == 0:
            return []

        plural = "" if count == 1 else "s"
        findings.append(
            Finding(
                rule=self.name(),
                severity="info",
                message=f"{count} URL{plural} detected in template.",
                field="template",
            )
        )

        if count > max_urls:
            findings.append(
                Finding(
                    rule=self.name(),
                    severity="warning",
                    message=(
                        f"Too many URLs ({count}) for {input.channel} channel — "
                        f"recommended maximum is {max_urls}."
                    ),
                    field="template",
                )
            )

        for url in urls:
            host = self._host_from_url(url)
            if host is None:
                continue
            for shortener in shorteners:
                s = str(shortener).lower()
                if host == s or host.endswith(s):
                    findings.append(
                        Finding(
                            rule=self.name(),
                            severity="warning",
                            message=(
                                f"Shortened link detected ({url}). Meta and many ESPs "
                                "prefer full branded URLs over link shorteners."
                            ),
                            field="template",
                        )
                    )
                    break

        return findings

    @staticmethod
    def _host_from_url(url: str) -> Optional[str]:
        normalized = url if re.match(r"^https?://", url, re.IGNORECASE) else f"https://{url}"
        host = urlparse(normalized).hostname
        return host.lower() if host else None
