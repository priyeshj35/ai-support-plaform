from fastapi.testclient import TestClient


def test_user_ticket_message_flow(client: TestClient) -> None:
    user_response = client.post(
        "/api/users",
        json={"name": "Demo Customer", "email": "demo@example.com", "role": "customer"},
    )
    assert user_response.status_code == 201
    user_id = user_response.json()["id"]

    ticket_response = client.post(
        "/api/tickets",
        json={
            "title": "Cannot login",
            "description": "Login fails after password reset.",
            "customer_id": user_id,
        },
    )
    assert ticket_response.status_code == 201
    ticket_id = ticket_response.json()["id"]

    message_response = client.post(
        f"/api/tickets/{ticket_id}/messages",
        json={"sender_id": user_id, "content": "Any update?"},
    )
    assert message_response.status_code == 201

    detail_response = client.get(f"/api/tickets/{ticket_id}")
    assert detail_response.status_code == 200
    assert len(detail_response.json()["messages"]) == 1
