"""Vercel vitrin demosu: uygulamanın giriş noktası (geçici, sunum için).

Veritabanı ve link anahtarı geçici klasörde (/tmp) durur. Sunucu kopyası her
açıldığında şema kurulur ve sentetik demo verisi yüklenir; veri kalıcı
değildir. Ön yüzü Vercel sunar (vercel.json); bu giriş /api isteklerini
karşılar. Kalıcı yayın Faz 4 kararıdır.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ.setdefault("SERVISFLOW_DB_URL", "sqlite:////tmp/servisflow-demo.db")
os.environ.setdefault("SERVISFLOW_LINK_KEY_FILE", "/tmp/servisflow-link.key")

from servisflow import demo_data  # noqa: E402
from servisflow.main import create_app  # noqa: E402

app = create_app()
demo_data.main()
