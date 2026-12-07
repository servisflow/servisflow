"""NFR-11: 10.000 araçlık sentetik veride genel arama ≤ 1 sn (yerel ortam).

Veritabanı yerel kurulumdaki gibi bir dosyadır. Süre yalnız `search` çağrısını
ölçer; her sorgunun beklenen aracı bulduğu da denetlenir, böylece ölçülen süre
boş bir sonucun süresi değildir.
"""

import time
from datetime import datetime

import pytest
from sqlalchemy import func, select
from synthetic import LAST_NAMES, add_fleet, phone_for, plate_for, vin_for

from servisflow.repository.db import make_engine, make_session_factory, prepare_database
from servisflow.repository.models import Vehicle
from servisflow.services.access import Actor, Role
from servisflow.services.clock import ISTANBUL, FixedClock
from servisflow.services.vehicles import MatchReason, search

pytestmark = pytest.mark.req("NFR-11")

FLEET = 10_000
LIMIT_SECONDS = 1.0
ADVISOR = Actor(staff_id=1, role=Role.ADVISOR)
TARGET = 7_351  # sentetik veride rastgele seçilmiş bir araç
OWNER = TARGET % (FLEET // 2)  # hedef aracın sahibinin sıra numarası


@pytest.fixture(scope="module")
def fleet(tmp_path_factory):
    engine = make_engine(f"sqlite:///{tmp_path_factory.mktemp('nfr11') / 'f.db'}")
    prepare_database(engine)
    factory = make_session_factory(engine)
    with factory.begin() as session:
        add_fleet(session, FixedClock(datetime(2026, 10, 22, tzinfo=ISTANBUL)), FLEET)
    yield factory
    engine.dispose()


def test_sentetik_veri_10_000_aractir(fleet):
    with fleet() as session:
        assert session.scalar(select(func.count()).select_from(Vehicle)) == FLEET


@pytest.mark.parametrize(
    "text, reason",
    [
        (plate_for(TARGET), MatchReason.PLATE),
        (plate_for(TARGET).lower()[:5], MatchReason.PLATE),
        (vin_for(TARGET)[-6:], MatchReason.VIN),
        (f"0{phone_for(OWNER)}", MatchReason.PHONE),
        (f"{LAST_NAMES[OWNER % 6].upper()} {OWNER}", MatchReason.NAME),
        ("yok böyle biri", None),
    ],
)
def test_genel_arama_1_saniyeden_kisa_surer(fleet, text, reason):
    with fleet() as session:
        started = time.perf_counter()
        result = search(session, ADVISOR, text)
        elapsed = time.perf_counter() - started
    assert elapsed <= LIMIT_SECONDS, f"{text!r}: {elapsed:.3f} sn"
    if reason is None:
        assert result.hits == []
    else:
        assert any(reason in hit.reasons for hit in result.hits)
