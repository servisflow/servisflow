"""Yasak API kuralı aracının kendi testleri (doğrulama çerçevesi 3.2, B14).

Her kural bozuk örnekte kalır, doğru örnekte geçer; mesaj kullanılacak
fonksiyonu ya da türü söyler ("Lint mesajı doğru yolu söyler").
"""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "check_forbidden_api", ROOT / "tools" / "check_forbidden_api.py"
)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


def run(tmp_path, relative, source):
    path = tmp_path / "servisflow" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return tool.check(tmp_path)


CLOCK_BAD = [
    "from datetime import datetime\nx = datetime.now()\n",
    "import datetime\nx = datetime.datetime.utcnow()\n",
    "import datetime as dt\nx = dt.datetime.today()\n",
    "from datetime import date\nx = date.today()\n",
    "import time\nx = time.time()\n",
    "from time import time\nx = time()\n",
    "from datetime import datetime\nnow = datetime.now\n",
]


@pytest.mark.req("BR-15")
@pytest.mark.parametrize("source", CLOCK_BAD)
def test_serviste_saat_okumak_yasak(tmp_path, source):
    (finding,) = run(tmp_path, "services/ornek.py", source)
    assert ":2: KURAL-SAAT" in finding
    assert "services.clock.Clock" in finding and "clock.now()" in finding


@pytest.mark.req("BR-15")
def test_fonksiyon_icindeki_import_modul_adini_golgelemez(tmp_path):
    """Yerel `import datetime` yalnız kendi fonksiyonunda geçerlidir."""
    source = (
        "from datetime import datetime\n"
        "def a():\n    return datetime.now()\n"
        "def b():\n    import datetime\n    return datetime.timezone.utc\n"
    )
    (finding,) = run(tmp_path, "services/ornek.py", source)
    assert ":3: KURAL-SAAT" in finding


@pytest.mark.req("BR-15")
def test_yerel_import_kendi_fonksiyonunda_yakalanir(tmp_path):
    source = (
        "from datetime import date\n"
        "def a():\n    from time import time as now\n    return now()\n"
        "def b():\n    now = date.min\n    return now\n"
    )
    (finding,) = run(tmp_path, "services/ornek.py", source)
    assert ":4: KURAL-SAAT" in finding


@pytest.mark.req("BR-15")
def test_clock_parametresi_kullanan_servis_gecer(tmp_path):
    source = "def f(clock):\n    return clock.now()\n"
    assert run(tmp_path, "services/ornek.py", source) == []


@pytest.mark.req("BR-15")
def test_saatin_tek_kaynagi_clock_py_muaf(tmp_path):
    assert run(tmp_path, "services/clock.py", CLOCK_BAD[0]) == []


@pytest.mark.req("BR-15")
def test_saat_kurali_services_disinda_uygulanmaz(tmp_path):
    assert run(tmp_path, "api/ornek.py", CLOCK_BAD[0]) == []


FLOAT_BAD = ["x = float(price)\n", "x = 0.5\n", "def f(x: float):\n    pass\n"]


@pytest.mark.req("BR-01")
@pytest.mark.parametrize("folder", ["services", "repository"])
@pytest.mark.parametrize("source", FLOAT_BAD)
def test_floatsiz_para(tmp_path, folder, source):
    (finding,) = run(tmp_path, f"{folder}/ornek.py", source)
    assert "KURAL-FLOAT" in finding
    assert "services.money.to_kurus" in finding and "kuruş int" in finding


@pytest.mark.req("BR-01")
def test_tamsayi_kurus_gecer(tmp_path):
    source = "x = int(price) * 100\ny = 1_000\n"
    assert run(tmp_path, "services/ornek.py", source) == []


@pytest.mark.req("BR-01")
@pytest.mark.parametrize("source", ["x = a / 100\n", "a /= 100\n"])
def test_para_modulunde_bolme_yasak(tmp_path, source):
    (finding,) = run(tmp_path, "services/money.py", source)
    assert "KURAL-BOLME" in finding
    assert "`//`" in finding and "line_net_kurus" in finding


@pytest.mark.req("BR-01")
def test_tamsayi_bolme_gecer_ve_kural_yalniz_money_py_icin(tmp_path):
    assert run(tmp_path, "services/money.py", "x = (a + 50) // 100\n") == []
    assert run(tmp_path, "services/rapor.py", "x = a / 100\n") == []


def test_cikis_kodu_ve_satir_bicimi(tmp_path, capsys):
    run(tmp_path, "services/ornek.py", "x = 1.5\n")
    assert tool.main([str(tmp_path)]) == 1
    line = capsys.readouterr().out.strip()
    assert line.startswith(
        f"{(tmp_path / 'servisflow/services/ornek.py').as_posix()}:1:"
    )


@pytest.mark.req("NFR-13")
def test_bulgu_ansi_kod_sayfali_boruya_okunur_yazilir(tmp_path):
    """Windows'ta boru cp1252 ile açılır; Türkçe mesaj araç çökmeden yazılmalı."""
    run(tmp_path, "services/ornek.py", CLOCK_BAD[0])
    env = dict(os.environ, PYTHONIOENCODING="cp1252")
    env.pop("PYTHONUTF8", None)
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "check_forbidden_api.py"), str(tmp_path)],
        capture_output=True,
        env=env,
        timeout=60,
    )
    assert result.returncode == 1, result.stderr.decode("utf-8", "replace")
    assert "Servis saati doğrudan okumaz" in result.stdout.decode("utf-8")


def test_depodaki_kod_kurallara_uyar():
    assert tool.check(ROOT / "src") == []
