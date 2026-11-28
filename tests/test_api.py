import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app
from ml.predict import classify

VALID = {"customer_name": "Asha K", "email": "asha@example.com",
         "title": "Charged twice this month",
         "description": "I was charged twice for my subscription, please refund immediately. Urgent."}


@pytest.fixture()
def client(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})
    return app.test_client()


def test_model_predictions():
    r = classify("Cannot login", "I forgot my password and the reset email never arrives")
    assert r["category"] == "Account Access"
    r = classify("Server down", "The whole system is down, critical outage affecting all users. Urgent")
    assert r["priority"] == "High"


def test_create_ticket_classifies(client):
    res = client.post("/api/tickets", json=VALID)
    assert res.status_code == 201
    body = res.get_json()
    assert body["category"] == "Billing"
    assert body["priority"] in ("Low", "Medium", "High")
    assert body["status"] == "Open"


def test_validation_errors(client):
    res = client.post("/api/tickets", json={"title": "x"})
    assert res.status_code == 400
    assert {"customer_name", "email", "title", "description"} <= set(res.get_json()["details"])


def test_bad_json(client):
    res = client.post("/api/tickets", data="not json", content_type="application/json")
    assert res.status_code == 400


def test_get_update_delete(client):
    tid = client.post("/api/tickets", json=VALID).get_json()["id"]
    assert client.get(f"/api/tickets/{tid}").status_code == 200

    res = client.put(f"/api/tickets/{tid}", json={"status": "Resolved", "priority": "Low"})
    assert res.status_code == 200 and res.get_json()["status"] == "Resolved"

    assert client.put(f"/api/tickets/{tid}", json={"status": "Bogus"}).status_code == 400
    assert client.put("/api/tickets/9999", json={"status": "Open"}).status_code == 404

    assert client.delete(f"/api/tickets/{tid}").status_code == 200
    assert client.get(f"/api/tickets/{tid}").status_code == 404
    assert client.delete(f"/api/tickets/{tid}").status_code == 404


def test_filters_and_stats(client):
    client.post("/api/tickets", json=VALID)
    client.post("/api/tickets", json={**VALID, "title": "Add dark mode please",
                "description": "It would be great if the dashboard supported dark mode. No rush."})
    billing = client.get("/api/tickets?category=Billing").get_json()
    assert len(billing) == 1 and billing[0]["category"] == "Billing"
    assert client.get("/api/tickets?priority=Nope").status_code == 400

    stats = client.get("/api/stats").get_json()
    assert stats["total"] == 2 and stats["open"] == 2 and stats["resolved"] == 0
    assert sum(stats["by_category"].values()) == 2
