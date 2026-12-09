import uuid

import pytest
from fastapi.testclient import TestClient

from app.core import rate_limit
from app.core.config import settings

pytestmark = pytest.mark.usefixtures("database")


@pytest.fixture
def client(monkeypatch):
    from app.main import app
    # Har test ka apna saaf in-memory limiter
    monkeypatch.setattr(rate_limit, "limiter", rate_limit.RateLimiter(""))
    return TestClient(app)


def login(client):
    email = f"{uuid.uuid4().hex[:10]}@example.com"
    assert client.post("/auth/register", json={"email": email, "password": "pass12345"}).status_code == 200
    token = client.post("/auth/login", data={"username": email, "password": "pass12345"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_query_and_history(client, fake_llm):
    fake_llm("SELECT city, COUNT(*) AS n FROM customers GROUP BY city")
    headers = login(client)
    body = client.post("/query/", json={"question": "customers by city"}, headers=headers).json()
    assert body["status"] == "success" and body["chart_data"]["data"]
    history = client.get("/query/history", headers=headers).json()
    assert history[0]["natural_language_query"] == "customers by city"


def test_query_needs_login(client):
    assert client.post("/query/", json={"question": "x"}).status_code == 401


def test_long_question_is_rejected(client):
    response = client.post("/query/", json={"question": "a" * 501}, headers=login(client))
    assert response.status_code == 422


def test_query_rate_limit(client, fake_llm, monkeypatch):
    monkeypatch.setattr(settings, "QUERY_LIMIT_PER_MINUTE", 2)
    monkeypatch.setattr(rate_limit.time, "time", lambda: 1_000_000.0)
    fake_llm("SELECT city, 1 FROM customers")
    headers = login(client)
    codes = [client.post("/query/", json={"question": "q"}, headers=headers).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_login_rate_limit(client, monkeypatch):
    monkeypatch.setattr(settings, "AUTH_LIMIT_PER_MINUTE", 3)
    monkeypatch.setattr(rate_limit.time, "time", lambda: 1_000_000.0)
    codes = [client.post("/auth/login", data={"username": "a@b.com", "password": "x"}).status_code
             for _ in range(4)]
    assert codes == [401, 401, 401, 429]


def test_redis_down_falls_back_to_memory():
    limiter = rate_limit.RateLimiter("redis://localhost:1/0")
    assert [limiter.hit("k", 3600), limiter.hit("k", 3600)] == [1, 2]
