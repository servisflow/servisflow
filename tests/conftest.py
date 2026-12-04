"""Ortak test hazırlıkları: her test sabit bir saatle başlar."""

from datetime import datetime

import pytest

from servisflow.services.clock import ISTANBUL, FixedClock


@pytest.fixture
def clock():
    return FixedClock(datetime(2026, 10, 22, 10, 0, tzinfo=ISTANBUL))
