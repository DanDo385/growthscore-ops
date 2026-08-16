"""Shared CLI plumbing: settings, engine, and session helpers."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.orm import Session

from growthscore_ops.config import Settings, get_settings
from growthscore_ops.db.session import get_engine, get_sessionmaker


def cli_settings() -> Settings:
    return get_settings()


@contextmanager
def cli_session() -> Iterator[Session]:
    settings = cli_settings()
    engine = get_engine(settings)
    factory = get_sessionmaker(engine)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
        engine.dispose()


def cli_session_factory():
    settings = cli_settings()
    engine = get_engine(settings)
    return get_sessionmaker(engine)
