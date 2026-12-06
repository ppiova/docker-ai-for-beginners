from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "HelpDesk Assistant"


def test_ask_known_question():
    response = client.get("/ask", params={"q": "I forgot my password, how do I reset it?"})
    assert response.status_code == 200
    assert response.json()["source"] == "reset-password"


def test_ask_unknown_question():
    response = client.get("/ask", params={"q": "zzzz qqqq"})
    assert response.status_code == 200
    assert response.json()["source"] is None


def test_ask_requires_question():
    response = client.get("/ask")
    assert response.status_code == 422
