import json
from typing import Any

from fastapi.testclient import TestClient

from app.ai.client import OpenAIConfigurationError
from app.services import ticket_ai_service


class FakeUsage:
    total_tokens = 42


class FakeResponse:
    def __init__(self, output_text: str) -> None:
        self.output_text = output_text
        self.usage = FakeUsage()


class FakeResponsesResource:
    def create(self, **kwargs: Any) -> FakeResponse:
        text_format = kwargs.get("text", {}).get("format", {})
        if text_format.get("type") == "json_schema":
            return FakeResponse(
                json.dumps(
                    {
                        "category": "technical",
                        "priority": "high",
                        "sentiment": "frustrated",
                        "reasoning": "The customer reports a login failure and asks for help.",
                    }
                )
            )
        if "Summarize" in kwargs["input"]:
            return FakeResponse("Customer cannot log in after a password reset.")
        return FakeResponse("Thanks for reaching out. I can help investigate this login issue.")


class FakeOpenAIClient:
    responses = FakeResponsesResource()


class FailingResponsesResource:
    def create(self, **kwargs: Any) -> FakeResponse:
        raise RuntimeError("provider unavailable")


class FailingOpenAIClient:
    responses = FailingResponsesResource()


def create_ticket(client: TestClient) -> int:
    user_response = client.post(
        "/api/users",
        json={"name": "Demo Customer", "email": "demo@example.com", "role": "customer"},
    )
    user_id = user_response.json()["id"]

    ticket_response = client.post(
        "/api/tickets",
        json={
            "title": "Cannot login",
            "description": "Login fails after password reset.",
            "customer_id": user_id,
        },
    )
    ticket_id = ticket_response.json()["id"]

    client.post(
        f"/api/tickets/{ticket_id}/messages",
        json={"sender_id": user_id, "content": "Any update?"},
    )

    return ticket_id


def test_ai_reply_suggestion_logs_response(client: TestClient, monkeypatch: Any) -> None:
    monkeypatch.setattr(ticket_ai_service, "get_openai_client", lambda: FakeOpenAIClient())
    ticket_id = create_ticket(client)

    response = client.post("/api/ai/suggest-reply", json={"ticket_id": ticket_id})

    assert response.status_code == 200
    body = response.json()
    assert body["ticket_id"] == ticket_id
    assert body["ai_log_id"] > 0
    assert body["tokens_used"] == 42
    assert "login issue" in body["suggestion"]

    logs_response = client.get("/api/ai/logs", params={"ticket_id": ticket_id})
    assert logs_response.status_code == 200
    logs = logs_response.json()
    assert len(logs) == 1
    assert logs[0]["id"] == body["ai_log_id"]

    log_response = client.get(f"/api/ai/logs/{body['ai_log_id']}")
    assert log_response.status_code == 200
    assert "login issue" in log_response.json()["response"]


def test_ai_classification_updates_ticket(client: TestClient, monkeypatch: Any) -> None:
    monkeypatch.setattr(ticket_ai_service, "get_openai_client", lambda: FakeOpenAIClient())
    ticket_id = create_ticket(client)

    response = client.post("/api/ai/classify-ticket", json={"ticket_id": ticket_id})

    assert response.status_code == 200
    body = response.json()
    assert body["category"] == "technical"
    assert body["priority"] == "high"
    assert body["sentiment"] == "frustrated"

    ticket_response = client.get(f"/api/tickets/{ticket_id}")
    ticket = ticket_response.json()
    assert ticket["category"] == "technical"
    assert ticket["priority"] == "high"


def test_ai_summary_logs_response(client: TestClient, monkeypatch: Any) -> None:
    monkeypatch.setattr(ticket_ai_service, "get_openai_client", lambda: FakeOpenAIClient())
    ticket_id = create_ticket(client)

    response = client.post("/api/ai/summarize-ticket", json={"ticket_id": ticket_id})

    assert response.status_code == 200
    body = response.json()
    assert body["ai_log_id"] > 0
    assert "password reset" in body["summary"]


def test_ai_endpoint_reports_missing_openai_key(client: TestClient, monkeypatch: Any) -> None:
    def raise_missing_key() -> None:
        raise OpenAIConfigurationError("OPENAI_API_KEY is not configured.")

    monkeypatch.setattr(ticket_ai_service, "get_openai_client", raise_missing_key)
    ticket_id = create_ticket(client)

    response = client.post("/api/ai/suggest-reply", json={"ticket_id": ticket_id})

    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]


def test_ai_provider_failure_is_logged_safely(client: TestClient, monkeypatch: Any) -> None:
    monkeypatch.setattr(ticket_ai_service, "get_openai_client", lambda: FailingOpenAIClient())
    ticket_id = create_ticket(client)

    response = client.post("/api/ai/suggest-reply", json={"ticket_id": ticket_id})

    assert response.status_code == 502
    assert response.json()["detail"] == "AI provider request failed."

    logs_response = client.get("/api/ai/logs", params={"ticket_id": ticket_id})
    assert logs_response.status_code == 200
    logs = logs_response.json()
    assert len(logs) == 1
    assert logs[0]["response"] == "ERROR: RuntimeError"
    assert logs[0]["tokens_used"] is None
