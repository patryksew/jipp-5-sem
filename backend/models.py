from datetime import datetime, timezone

from pydantic import field_validator
from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel


class Score(SQLModel, table=True):
    """Model tabeli `scores` przechowującej wyniki gier."""

    __tablename__ = "scores"

    id: int | None = Field(default=None, primary_key=True)
    player_id: str = Field(max_length=64, index=True)
    score: int = Field(index=True)
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_type=DateTime(timezone=True),
    )


class ScoreCreate(SQLModel):
    """Schemat wejściowy dla endpointa POST /api/scores."""

    id: str = Field(min_length=1, max_length=64)
    wynik: int = Field(ge=0)

    @field_validator("id")
    @classmethod
    def strip_and_validate_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Pole 'id' nie może być puste.")
        return cleaned


class ScoreCreateResponse(SQLModel):
    """Schemat odpowiedzi po poprawnym zapisie wyniku."""

    status: str = "success"
    id: int


class LeaderboardEntry(SQLModel):
    """Pojedynczy wpis w odpowiedzi GET /api/leaderboard."""

    rank: int
    player_id: str
    score: int
    timestamp: datetime
