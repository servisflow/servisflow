"""Ortak test hazırlıkları: sabit saat ve bellekte temiz bir SQLite."""

from datetime import datetime

import pytest

from servisflow.repository.db import make_engine, make_session_factory, prepare_database
from servisflow.services.clock import ISTANBUL, FixedClock


@pytest.fixture
def clock():
    return FixedClock(datetime(2026, 10, 22, 10, 0, tzinfo=ISTANBUL))


@pytest.fixture
def engine():
    engine = make_engine("sqlite://")
    prepare_database(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    with make_session_factory(engine)() as s:
        yield s
