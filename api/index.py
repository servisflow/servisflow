"""Vercel vitrin demosu: uygulamanın giriş noktası (geçici, sunum için).

Veritabanı ve link anahtarı geçici klasörde (/tmp) durur. Vercel sunucu
kopyasını kapatıp yenisini açınca veri sıfırlanır; her yeni kopya aynı
sentetik demo verisiyle ve iş emirleriyle açılır (seed.py). Ön yüzü Vercel
sunar (vercel.json); bu giriş /api isteklerini karşılar. Kalıcı yayın Faz 4
kararıdır.
"""

import os
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
DB_FILE = os.environ.setdefault("SERVISFLOW_DEMO_DB_FILE", "/tmp/servisflow-demo.db")
os.environ.setdefault("SERVISFLOW_DB_URL", f"sqlite:///{DB_FILE}")
os.environ.setdefault("SERVISFLOW_LINK_KEY_FILE", "/tmp/servisflow-link.key")

from seed import seed  # noqa: E402
from servisflow import demo_data  # noqa: E402
from servisflow.main import create_app  # noqa: E402

FRESH = not Path(DB_FILE).exists()
app = create_app()
demo_data.main()
if FRESH:
    try:
        seed(app)
    except Exception:  # Demo iş emirleri yüklenemezse uygulama yine açılır.
        traceback.print_exc()
