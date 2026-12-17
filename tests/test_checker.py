from __future__ import annotations

from app.checker import TemplateChecker
from app.models import CheckResult, TemplateInput


class TestTemplateChecker:
    def setup_method(self) -> None:
        self.checker = TemplateChecker.from_config_file()

    def test_whatsapp_utility_approves_clean_template(self) -> None:
        result = self.checker.check(
            TemplateInput(
                channel="whatsapp",
                template=(
                    "Hi {{1}}, your order {{2}} has shipped.\n"
                    "Track: https://brand.example/track/{{2}}"
                ),
                category="UTILITY",
                header="Order update",
                footer="Need help? Reply to this message.",
            )
        )
        assert result.verdict == CheckResult.APPROVE
        errors = [f for f in result.findings if f.severity == "error"]
        assert errors == []

    def test_whatsapp_marketing_rejects_without_opt_out(self) -> None:
        result = self.checker.check(
            TemplateInput(
                channel="whatsapp",
                template=(
                    "Save 20% this weekend on our new arrival promo. "
                    "Shop https://brand.example/sale"
                ),
                category="MARKETING",
            )
        )
        assert result.verdict == CheckResult.REJECT
        assert "opt_out" in [f.rule for f in result.findings]

    def test_rejects_unbalanced_placeholders(self) -> None:
        result = self.checker.check(
            TemplateInput(
                channel="whatsapp",
                template="Hello {{1, your code is ready.",
                category="UTILITY",
            )
        )
        assert result.verdict == CheckResult.REJECT

    def test_rejects_non_sequential_placeholders(self) -> None:
        result = self.checker.check(
            TemplateInput(
                channel="whatsapp",
                template="Hello {{2}}, order {{4}} is ready.",
                category="UTILITY",
            )
        )
        assert result.verdict == CheckResult.REJECT
        assert any("sequential" in f.message for f in result.findings)

    def test_spam_and_caps_produce_reject(self) -> None:
        result = self.checker.check(
            TemplateInput(
                channel="whatsapp",
                template=(
                    "BUY NOW!!! LIMITED TIME!!! CLICK HERE for FREE MONEY "
                    "and an EXCLUSIVE DEAL!!! Act now guaranteed winner!!!"
                ),
                category="MARKETING",
            )
        )
        assert result.verdict == CheckResult.REJECT

    def test_shortened_url_warns(self) -> None:
        result = self.checker.check(
            TemplateInput(
                channel="whatsapp",
                template=(
                    "Hi {{1}}, see details at https://bit.ly/abc123\n"
                    "Reply STOP to opt out."
                ),
                category="MARKETING",
            )
        )
        assert result.verdict in (CheckResult.REVISE, CheckResult.REJECT)
        assert "urls" in [f.rule for f in result.findings]

    def test_email_requires_subject(self) -> None:
        result = self.checker.check(
            TemplateInput(
                channel="email",
                template=(
                    "Hello, here is your invoice for order 123. "
                    "Unsubscribe: https://brand.example/unsub"
                ),
                category="UTILITY",
                subject=None,
            )
        )
        assert result.verdict == CheckResult.REJECT

    def test_email_good_marketing_approves(self) -> None:
        result = self.checker.check(
            TemplateInput(
                channel="email",
                template=(
                    "Hello {{name}},\n\n"
                    "Our spring collection just launched. As a subscriber you get 15% off.\n\n"
                    "Shop: https://brand.example/spring\n"
                    "Unsubscribe: https://brand.example/unsubscribe"
                ),
                category="MARKETING",
                subject="Spring collection is here",
            )
        )
        assert result.verdict == CheckResult.APPROVE

    def test_category_hint_suggests_marketing(self) -> None:
        result = self.checker.check(
            TemplateInput(
                channel="whatsapp",
                template="Flash sale discount promo deal — 30% off. Reply STOP to opt out.",
                category=None,
            )
        )
        assert result.category_hint is not None
        assert result.category_hint["suggested"] == "MARKETING"

    def test_api_payload_shape(self) -> None:
        result = self.checker.check_payload(
            {
                "channel": "whatsapp",
                "category": "UTILITY",
                "template": "Your appointment is confirmed for {{1}}.",
                "header": "Reminder",
            }
        )
        data = result.to_dict()
        assert "verdict" in data
        assert "findings" in data
        assert "summary" in data
        assert data["verdict"] == CheckResult.APPROVE

    def test_unsupported_channel_rejected(self) -> None:
        result = self.checker.check_payload(
            {"channel": "sms", "template": "Hello"}
        )
        assert result.verdict == CheckResult.REJECT

    def test_whatsapp_body_length_limit(self) -> None:
        result = self.checker.check(
            TemplateInput(
                channel="whatsapp",
                template="a" * 1100,
                category="UTILITY",
            )
        )
        assert result.verdict == CheckResult.REJECT
        assert "length" in [f.rule for f in result.findings]
