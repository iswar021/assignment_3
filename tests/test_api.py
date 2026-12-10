from sk_assistant.models import REFUSAL_PHRASE


def test_missing_key_401(client):
    r = client.post("/ask", json={"question": "office hours"})
    assert r.status_code == 401


def test_revoked_key_401(client):
    r = client.post(
        "/ask",
        json={"question": "office hours"},
        headers={"X-API-Key": "revoked_key"},
    )
    assert r.status_code == 401


def test_ask_general(client):
    r = client.post(
        "/ask",
        json={"question": "What are the office hours?"},
        headers={"X-API-Key": "general_key"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "9:30" in data["answer"] or REFUSAL_PHRASE in data["answer"]


def test_cross_team_refusal(client):
    r = client.post(
        "/ask",
        json={"question": "What is the salary range for Band C?"},
        headers={"X-API-Key": "finance_key"},
    )
    assert r.status_code == 200
    assert r.json()["answer"] == REFUSAL_PHRASE