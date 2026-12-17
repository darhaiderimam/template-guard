from __future__ import annotations

from app.checker import load_config
from app.models import TemplateInput
from app.rules.caps import CapsRatioRule
from app.rules.exclamation import ExclamationRule
from app.rules.placeholder import PlaceholderRule


class TestRules:
    def setup_method(self) -> None:
        self.config = load_config()

    def test_placeholder_order_warning(self) -> None:
        rule = PlaceholderRule()
        findings = rule.evaluate(
            TemplateInput(
                channel="whatsapp",
                template="See {{2}} then {{1}}",
                category="UTILITY",
            ),
            self.config,
        )
        assert findings
        assert any("order" in f.message.lower() for f in findings)

    def test_caps_ratio_ignores_short_text(self) -> None:
        rule = CapsRatioRule()
        findings = rule.evaluate(
            TemplateInput(channel="whatsapp", template="HI OK", category="UTILITY"),
            self.config,
        )
        assert findings == []

    def test_exclamation_reject_threshold(self) -> None:
        rule = ExclamationRule()
        findings = rule.evaluate(
            TemplateInput(
                channel="whatsapp",
                template="Wow!!!!! amazing",
                category="MARKETING",
            ),
            self.config,
        )
        assert len(findings) == 1
        assert findings[0].severity == "error"
