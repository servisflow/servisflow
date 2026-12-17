"""Render tanıtım yayınının giriş noktası (tek süreç).

Veritabanı ve link anahtarı konteynerin geçici diskinde (/tmp) durur. Konteyner
ilk açıldığında şema kurulur, sentetik demo verisi ve demo iş emirleri yüklenir
(seed.py). Konteyner yeniden başlarsa veri demo verisine döner. Ön yüzün
derlenmiş dosyalarını FastAPI sunar (ADR-017).
"""

import os
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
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
