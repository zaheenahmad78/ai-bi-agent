import json
import os
from pathlib import Path

# Tests asli Postgres par chalte hain. LLM hamesha fake hai.
os.environ.setdefault("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/bi_test")
os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("READONLY_DB_PASSWORD", "ro_test_pass")
os.environ["OPENAI_API_KEY"] = ""
os.environ["READONLY_DATABASE_URL"] = ""

import pytest

import setup_db
from app.services import ai_service

QUESTIONS = json.loads((Path(__file__).parent.parent / "eval" / "questions.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def database():
    setup_db.main()


@pytest.fixture
def fake_llm(monkeypatch):
    """fake_llm("SELECT ...", ...) -> LLM ye SQL baari baari se return karega."""
    calls = []

    def install(*replies):
        queue = list(replies)

        def generate(question, schema, previous_sql=None, error=None):
            calls.append({"schema": schema, "error": error})
            return queue.pop(0) if len(queue) > 1 else queue[0]

        monkeypatch.setattr(ai_service, "generate_sql", generate)
        monkeypatch.setattr(ai_service, "generate_insight", lambda q, d: "insight")
        return calls

    return install
