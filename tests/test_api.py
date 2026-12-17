from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_api_check_approve() -> None:
    response = client.post(
        "/api/check",
        json={
            "channel": "whatsapp",
            "category": "UTILITY",
            "header": "Order update",
            "template": (
                "Hi {{1}}, your order {{2}} has shipped.\n"
                "Track: https://brand.example/track/{{2}}"
            ),
            "footer": "Need help? Reply to this message.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] == "APPROVE"
    assert "summary" in data


def test_api_check_requires_fields() -> None:
    response = client.post("/api/check", json={"channel": "whatsapp"})
    assert response.status_code == 422


def test_ui_get() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert b"Template Guard" in response.content
