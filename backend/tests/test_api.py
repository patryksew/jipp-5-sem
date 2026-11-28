from datetime import datetime
from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from api.index import app  # noqa: E402
from db import normalize_database_url  # noqa: E402


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_file = tmp_path / "test_scores.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    return TestClient(app)


def test_normalize_database_url() -> None:
    assert (
        normalize_database_url("postgres://u:p@host/db?sslmode=require")
        == "postgresql+psycopg://u:p@host/db?sslmode=require"
    )
    assert (
        normalize_database_url("postgresql://u:p@host/db")
        == "postgresql+psycopg://u:p@host/db"
    )
    assert normalize_database_url("sqlite:///test.db") == "sqlite:///test.db"


def test_health_check(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_check_missing_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    response = TestClient(app).get("/api/health")
    assert response.status_code == 503
    assert response.json() == {
        "status": "error",
        "detail": "Database is not configured.",
    }


def test_health_check_unreachable_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://user:pass@127.0.0.1:1/nonexistent?connect_timeout=1",
    )
    response = TestClient(app).get("/api/health")
    assert response.status_code == 503
    assert response.json() == {
        "status": "error",
        "detail": "Database connection failed.",
    }


def test_create_score_and_leaderboard_ordering(client: TestClient) -> None:
    r1 = client.post("/api/scores", json={"id": "mb-002c", "wynik": 120})
    assert r1.status_code == 201
    assert r1.json() == {"status": "success", "id": 1}

    r2 = client.post("/api/scores", json={"id": "mb-a8f1", "wynik": 150})
    assert r2.status_code == 201
    assert r2.json() == {"status": "success", "id": 2}

    # Ten sam gracz z innym wynikiem (wszystkie próby w rankingu)
    r3 = client.post("/api/scores", json={"id": "mb-a8f1", "wynik": 90})
    assert r3.status_code == 201
    assert r3.json() == {"status": "success", "id": 3}

    # Wynik 0 jest dopuszczalny (wynik >= 0)
    r4 = client.post("/api/scores", json={"id": "mb-zero", "wynik": 0})
    assert r4.status_code == 201

    leaderboard = client.get("/api/leaderboard?limit=3")
    assert leaderboard.status_code == 200
    data = leaderboard.json()
    assert len(data) == 3

    assert [item["rank"] for item in data] == [1, 2, 3]
    assert [item["player_id"] for item in data] == ["mb-a8f1", "mb-002c", "mb-a8f1"]
    assert [item["score"] for item in data] == [150, 120, 90]
    for item in data:
        parsed_ts = datetime.fromisoformat(item["timestamp"])
        assert parsed_ts.tzinfo is not None


@pytest.mark.parametrize(
    "payload",
    [
        {"id": "mb-a8f1", "wynik": -1},
        {"id": "", "wynik": 100},
        {"id": "   ", "wynik": 100},
        {"id": "mb-a8f1"},
        {"wynik": 100},
        {"id": "mb-a8f1", "wynik": "sto"},
    ],
)
def test_create_score_validation_errors(
    client: TestClient, payload: dict[str, object]
) -> None:
    response = client.post("/api/scores", json=payload)
    assert response.status_code == 422


def test_frontend_static_files_and_docs_accessible(client: TestClient) -> None:
    index_response = client.get("/")
    assert index_response.status_code == 200
    assert "text/html" in index_response.headers["content-type"]
    assert "/app.js" in index_response.text
    assert 'id="score-form"' in index_response.text
    assert "status-dot" not in index_response.text

    js_response = client.get("/app.js")
    assert js_response.status_code == 200
    assert "/api/leaderboard" in js_response.text
    assert "/api/scores" in js_response.text
    assert "Zaktualizowano" not in js_response.text

    docs_response = client.get("/docs")
    assert docs_response.status_code == 200
