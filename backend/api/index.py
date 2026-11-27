from datetime import datetime, timezone
from pathlib import Path
import sys

from fastapi import Depends, FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from db import get_engine, get_session  # noqa: E402
from models import (  # noqa: E402
    LeaderboardEntry,
    Score,
    ScoreCreate,
    ScoreCreateResponse,
)

app = FastAPI(title="System Gry Zręcznościowej IoT API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@app.get("/api/health")
def health_check(response: Response) -> dict[str, str]:
    """Weryfikuje działanie backendu oraz połączenie z bazą danych."""
    try:
        engine = get_engine()
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except RuntimeError:
        response.status_code = 503
        return {"status": "error", "detail": "Database is not configured."}
    except (SQLAlchemyError, OSError):
        response.status_code = 503
        return {"status": "error", "detail": "Database connection failed."}
    return {"status": "ok"}


@app.post("/api/scores", status_code=201, response_model=ScoreCreateResponse)
def create_score(
    payload: ScoreCreate,
    session: Session = Depends(get_session),
) -> ScoreCreateResponse:
    """Zapisuje nowy wynik gry i nadaje aktualny timestamp po stronie backendu."""
    entry = Score(
        player_id=payload.id,
        score=payload.wynik,
        timestamp=datetime.now(timezone.utc),
    )
    session.add(entry)
    session.commit()
    session.refresh(entry)
    return ScoreCreateResponse(status="success", id=entry.id)  # type: ignore[arg-type]


@app.get("/api/leaderboard", response_model=list[LeaderboardEntry])
def get_leaderboard(
    limit: int = Query(default=10, ge=1, le=100),
    session: Session = Depends(get_session),
) -> list[LeaderboardEntry]:
    """Zwraca listę wyników posortowaną malejąco po liczbie punktów."""
    statement = (
        select(Score)
        .order_by(Score.score.desc(), Score.timestamp.asc(), Score.id.asc())  # type: ignore[arg-type]
        .limit(limit)
    )
    rows = session.exec(statement).all()
    return [
        LeaderboardEntry(
            rank=index,
            player_id=row.player_id,
            score=row.score,
            timestamp=_as_utc(row.timestamp),
        )
        for index, row in enumerate(rows, start=1)
    ]


PUBLIC_DIR = BASE_DIR / "public"
if PUBLIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=PUBLIC_DIR, html=True), name="public")
