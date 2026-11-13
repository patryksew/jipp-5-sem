import os
import threading
from collections.abc import Iterator

from sqlalchemy.engine import Engine
from sqlalchemy.pool import NullPool
from sqlmodel import Session, SQLModel, create_engine

_engine_lock = threading.Lock()
_engine: Engine | None = None
_engine_url: str | None = None
_tables_initialized = False


def normalize_database_url(url: str) -> str:
    """Dostosowuje prefiks URL PostgreSQL z Neon/Vercel do sterownika psycopg3."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url


def get_engine() -> Engine:
    """Zwraca (leniwie tworzony) silnik SQLModel dla bieżącej zmiennej DATABASE_URL."""
    global _engine, _engine_url, _tables_initialized

    raw_url = os.getenv("DATABASE_URL", "").strip()
    if not raw_url:
        raise RuntimeError(
            "Brak zmiennej środowiskowej DATABASE_URL. "
            "Ustaw ją przed uruchomieniem zapytań do bazy danych."
        )

    normalized_url = normalize_database_url(raw_url)
    with _engine_lock:
        if _engine is None or _engine_url != normalized_url:
            if normalized_url.startswith("sqlite"):
                _engine = create_engine(
                    normalized_url,
                    connect_args={"check_same_thread": False},
                )
            else:
                # NullPool zapobiega przetrzymywaniu otwartych połączeń w funkcjach serverless (Vercel + Neon).
                _engine = create_engine(
                    normalized_url,
                    poolclass=NullPool,
                )
            _engine_url = normalized_url
            _tables_initialized = False
        return _engine


def ensure_tables_created(engine: Engine) -> None:
    """Jednorazowo tworzy brakujące tabele przy pierwszym połączeniu w procesie."""
    global _tables_initialized
    if _tables_initialized:
        return
    with _engine_lock:
        if not _tables_initialized:
            SQLModel.metadata.create_all(engine)
            _tables_initialized = True


def get_session() -> Iterator[Session]:
    """Dependency FastAPI dostarczające sesję SQLModel."""
    engine = get_engine()
    ensure_tables_created(engine)
    with Session(engine) as session:
        yield session
