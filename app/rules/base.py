from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.models import Finding, TemplateInput


class Rule(ABC):
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def evaluate(self, input: TemplateInput, config: dict[str, Any]) -> list[Finding]:
        ...
