from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from growthscore_ops.db.base import Base
from growthscore_ops.db.models import Prospect
from growthscore_ops.domain.enums import SourcePlatform
from growthscore_ops.domain.schemas import ProspectCreate
from growthscore_ops.services.prospects import create_prospect


@pytest.fixture()
def engine():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def session_factory(engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def session(session_factory) -> Session:
    session = session_factory()
    yield session
    session.close()


@pytest.fixture()
def now() -> datetime:
    return datetime(2026, 8, 16, 12, 0, 0, tzinfo=UTC)


def make_prospect(session: Session, *, handle: str = "https://etsy.com/shop/test") -> Prospect:
    return create_prospect(
        session,
        ProspectCreate(source_platform=SourcePlatform.ETSY, handle_or_shop_url=handle),
    )
