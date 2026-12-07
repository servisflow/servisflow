"""Kural tablosunun her sert kuralının bozuk örnekte kaldığını gösterir.

Doğrulama çerçevesi Bölüm 3.2 (kural tablosu) ve 3.4 ("Her yeni kuralın,
bilerek bozulmuş bir örnekte kaldığını göster"). Katmanı 1 ya da 2 olan her
satır ve sürücüyle denetlenen 2 satır (kontrast, 360 px) en az 1 durumla
kapsanır.

Kullanım: python tools/prove_rules.py [--case <kimlik>] [--skip-app]

Her durum için: bozan değişikliği uygula, zorlayan komutu CI'daki biçimiyle
çalıştır, komutun 0 dışında bir kodla çıktığını ve çıktının beklenen metni
(kullanılacak yolu söyleyen mesaj ya da kalan testin adı) içerdiğini denetle,
sonra dosyaları `git checkout --` ile geri al ve yeni dosyaları sil. Geri alma
hata ve Ctrl-C durumunda da yapılır. Çalışma ağacı temiz değilse çalışmaz.

Sonuç: KALDI (beklenen) ya da GEÇTİ, BEKLENMEYEN, HATA (kötü). Kötü sonuç
varsa çıkış kodu 1'dir. Çıktılar `.verify/prove-rules/` altındadır.
"""

import argparse
import subprocess
import sys
import time
from dataclasses import dataclass

from run_ci import ROOT, find_bash, print_table, run_step, step_env

LOGS = ROOT / ".verify" / "prove-rules"
NEW_SERVICE = "src/servisflow/services/kural_kaniti.py"
NEW_DOC = "docs/v2/ozellik-haritasi/kural-kaniti.md"
DRIVER = "node driver/cli.ts"


@dataclass(frozen=True)
class Edit:
    """`old` dosyada tam 1 kez geçer ve `new` ile değişir; `old` None ise
    dosya yoktur ve `new` içeriğiyle açılır."""

    path: str
    old: str | None
    new: str


@dataclass(frozen=True)
class Case:
    id: str
    rule: str
    edits: tuple[Edit, ...]
    command: str
    expect: str
    folder: str = "."
    needs_app: bool = False


def new_file(path, text):
    return Edit(path, None, text)


def replace(path, old, new):
    return Edit(path, old, new)


CLOCK = "Servis saati `Clock`'tan alır (ADR · BR-15)"
MONEY = "Para tamsayı kuruştur (BR-01 · NFR-08)"
STATUS = "Durum yalnız `transition()` ile değişir (BR-12)"
PERMISSION = "Her servis fonksiyonu yetki denetler (NFR-04)"
LAYERS = "`api` yalnız `services`'i, `services` yalnız `repository`'yi içe aktarır"
SQL = "Yalnız ORM ya da parametreli sorgu (ADR)"
SECRETS = "Link anahtarı `secrets` ile üretilir (BR-11 · NFR-05)"
HTML = "Kullanıcı metni HTML olarak basılmaz (NFR-14)"
STORAGE = "Oturum ve link anahtarı tarayıcı deposuna yazılmaz (NFR-14)"
TOKENS = "Ön yüz renk ve boşluğu token'dan alır (tasarım sistemi)"
CONTRAST = "Kontrast ≥ 4,5:1 ve 3:1 (NFR-10)"
WIDTH = "Teknisyen ve müşteri ekranları 360 px'te yatay kaydırmasız (NFR-10)"
ERROR_BODY = "Hata yanıtında yığın izi ve iç bilgi yok (NFR-06)"
EXIF = "Fotoğrafta konum bilgisi ve başka meta veri yok (NFR-12 · ADR-012)"
OPEN_ORDER = "Bir aracın en fazla 1 açık iş emri olur (BR-08 · FR-05)"
CSRF = "Durumu değiştiren her API yolu CSRF denetiminden geçer (NFR-14)"
LINK = "Geçersiz, kapanmış ve hiç var olmamış link anahtarı aynı yanıtı alır (NFR-05)"
DECISION = "Müşteri kararı kesindir; iki kanaldan yalnız 1 karar yazılır (D3, D4)"
PHOTO = "Fotoğraf türü içerikten denetlenir; boyut sınırı vardır (ADR-012)"
TCKN = "TCKN ve VKN yalnız fatura bilgisinde durur (BR-07 · BR-20)"
HISTORY = "Durum geçişinin zamanı ve yapanı kaydedilir (FR-07)"
LINT_MESSAGE = "Lint mesajı doğru yolu söyler"
DOCS = "Belgelerde bağlantılar, bölüm çapaları, sürümler ve kodlar tutarlıdır (KK-1)"
ENTRY = "Komut satırı betiği Türkçe çıktıyı Windows borusuna da okunur yazar (NFR-13)"
WRITE_LOCK = "Durumu değiştiren her istek yazma kilidini işlemin başında alır (NFR-07)"
BODY_LIMIT = "İstek gövdesinin üst sınırı vardır; aşan gövde okunmaz (ADR-012 · YN-05)"
CONTROL = "Metin alanında denetim karakteri yoktur (FR-02 · FR-05 · FR-10)"
OFFER = "Karar gördüğü teklif içindir; Onay bekliyor'da kalem değişmez (BR-10 · D6)"

FORBIDDEN_API = "python tools/check_forbidden_api.py src"
BANDIT = "bandit -r src -t B311,B608"
MONEY_PY = "src/servisflow/services/money.py"
PHOTOS_PY = "src/servisflow/services/photos.py"
APPROVALS_PY = "src/servisflow/services/approvals.py"
APP_PY = "src/servisflow/api/app.py"
LOGIN = "frontend/src/pages/staff/LoginPage.tsx"
BUTTON_CSS = "frontend/src/components/Button/Button.module.css"
PRIMARY = (
    "  background-color: var(--sf-color-bg-brand-default);\n"
    "  color: var(--sf-color-text-on-color);\n"
)
CHECK_DOCS = "python tools/check_docs.py docs/v2"
DOC_HEAD = "# Kural kanıtı\n\n> **Durum:** v0.1\n\n"
DOC_HISTORY = (
    "\n## Değişiklik geçmişi\n\n| Sürüm | Tarih | Değişiklik |\n|---|---|---|\n"
)

CASES = (
    Case(
        "saat",
        CLOCK,
        (
            new_file(
                NEW_SERVICE,
                "from datetime import datetime\n\n\n"
                "def now():\n    return datetime.now()\n",
            ),
        ),
        FORBIDDEN_API,
        "services.clock.Clock",
    ),
    Case(
        "para-float",
        MONEY,
        (
            replace(
                MONEY_PY,
                "    return _scaled(try_amount, 0, MAX_PRICE_TRY, PRICE_INVALID)",
                "    return int(float(try_amount))",
            ),
        ),
        FORBIDDEN_API,
        "services.money.to_kurus",
    ),
    Case(
        "para-bolme",
        MONEY,
        (
            replace(
                MONEY_PY,
                "(quantity_x100 * unit_price_kurus + 50) // 100",
                "round(quantity_x100 * unit_price_kurus / 100)",
            ),
        ),
        FORBIDDEN_API,
        "services.money.line_net_kurus",
    ),
    Case(
        "durum-atama",
        STATUS,
        (
            new_file(
                NEW_SERVICE, 'def ready(work_order):\n    work_order.status = "ready"\n'
            ),
        ),
        "pytest -q tests/architecture/test_status_writes.py",
        "services.workflow.transition()",
    ),
    Case(
        "durum-update",
        STATUS,
        (
            new_file(
                NEW_SERVICE,
                "from sqlalchemy import update\n\n"
                "from servisflow.repository.models import WorkOrder\n\n\n"
                "def ready(session):\n"
                '    session.execute(update(WorkOrder).values(status="ready"))\n',
            ),
        ),
        "pytest -q tests/architecture/test_status_writes.py",
        "services.workflow.transition()",
    ),
    Case(
        "durum-sozluk",
        STATUS,
        (
            new_file(
                NEW_SERVICE,
                "from sqlalchemy import update\n\n"
                "from servisflow.repository.models import WorkOrder\n\n\n"
                "def ready(session, payload):\n"
                "    session.execute(update(WorkOrder).values(payload))\n",
            ),
        ),
        "pytest -q tests/architecture/test_status_writes.py",
        "services.workflow.transition()",
    ),
    Case(
        "durum-ham-sql",
        STATUS,
        (
            new_file(
                NEW_SERVICE,
                "from sqlalchemy import text\n\n\n"
                "def ready(session):\n"
                "    sql = \"UPDATE work_order SET status = 'ready'\"\n"
                "    session.execute(text(sql))\n",
            ),
        ),
        "pytest -q tests/architecture/test_status_writes.py",
        "services.workflow.transition()",
    ),
    Case(
        "yetki-require",
        PERMISSION,
        (new_file(NEW_SERVICE, "def photo_count(session, actor):\n    return 0\n"),),
        "pytest -q tests/architecture/test_require_first.py",
        "access.require(actor, Action.X)",
    ),
    Case(
        "yetki-matris",
        PERMISSION,
        (
            replace(
                "src/servisflow/services/access.py",
                "    Action.MANAGE_WORK_ORDER: _DESK,\n",
                "    Action.MANAGE_WORK_ORDER: _ALL,\n",
            ),
        ),
        "pytest -q tests/architecture/test_permissions.py",
        "test_yetki_matrisi_gereksinimlerle_ayni",
    ),
    Case(
        "katman-api-repository",
        LAYERS,
        (
            new_file(
                "src/servisflow/api/kural_kaniti.py",
                "from servisflow.repository import models  # noqa: F401\n",
            ),
        ),
        "lint-imports",
        "servisflow.services fonksiyonunu çağırın (ADR-001) BROKEN",
    ),
    Case(
        "katman-services-fastapi",
        LAYERS,
        (new_file(NEW_SERVICE, "import fastapi  # noqa: F401\n"),),
        "lint-imports",
        "HTTP işini servisflow.api'de yapın (ADR-001) BROKEN",
    ),
    Case(
        "katman-repository-services",
        LAYERS,
        (
            new_file(
                "src/servisflow/repository/kural_kaniti.py",
                "import servisflow.services.errors  # noqa: F401\n",
            ),
        ),
        "lint-imports",
        "alt katman üst katmanı içe aktarmaz (ADR-001) BROKEN",
    ),
    Case(
        "sql-b608",
        SQL,
        (
            new_file(
                NEW_SERVICE,
                "from sqlalchemy import text\n\n\n"
                "def find(session, name):\n"
                "    query = \"SELECT * FROM staff WHERE username = '%s'\" % name\n"
                "    return session.execute(text(query))\n",
            ),
        ),
        BANDIT,
        "B608:hardcoded_sql_expressions",
    ),
    Case(
        "rastgele-b311",
        SECRETS,
        (
            new_file(
                NEW_SERVICE,
                "import random\n\n\n"
                "def token():\n"
                '    return "".join(random.choice("abc") for _ in range(43))\n',
            ),
        ),
        BANDIT,
        "B311:blacklist",
    ),
    Case(
        "html-basma",
        HTML,
        (
            replace(
                "frontend/src/components/StatusBadge/StatusBadge.tsx",
                "      {STATUS_LABELS[status]}\n",
                "      <span dangerouslySetInnerHTML="
                "{{ __html: STATUS_LABELS[status] }} />\n",
            ),
        ),
        "npm run lint",
        "Metni JSX içinde {değer} olarak yaz",
        folder="frontend",
    ),
    Case(
        "html-innerhtml",
        HTML,
        (
            replace(
                LOGIN,
                "    setError(undefined);\n",
                '    setError(undefined);\n    document.body.innerHTML = "x";\n',
            ),
        ),
        "npm run lint",
        "Metni JSX içinde {değer} olarak yaz",
        folder="frontend",
    ),
    Case(
        "html-createelement",
        HTML,
        (
            replace(
                "frontend/src/components/StatusBadge/StatusBadge.tsx",
                "      {STATUS_LABELS[status]}\n",
                '      {createElement("span", {\n'
                "        dangerouslySetInnerHTML: { __html: STATUS_LABELS[status] },\n"
                "      })}\n",
            ),
            replace(
                "frontend/src/components/StatusBadge/StatusBadge.tsx",
                'import { STATUS_LABELS, type Status } from "../../labels";\n',
                'import { createElement } from "react";\n'
                'import { STATUS_LABELS, type Status } from "../../labels";\n',
            ),
        ),
        "npm run lint",
        "Metni JSX içinde {değer} olarak yaz",
        folder="frontend",
    ),
    Case(
        "depo-local",
        STORAGE,
        (
            replace(
                LOGIN,
                "    setError(undefined);\n",
                '    setError(undefined);\n    localStorage.setItem("oturum", "x");\n',
            ),
        ),
        "npm run lint",
        "ekran durumunu React state'te (useState) tut",
        folder="frontend",
    ),
    Case(
        "depo-window-session",
        STORAGE,
        (
            replace(
                LOGIN,
                "    setError(undefined);\n",
                "    setError(undefined);\n"
                '    window.sessionStorage.setItem("oturum", "x");\n',
            ),
        ),
        "npm run lint",
        "ekran durumunu React state'te (useState) tut",
        folder="frontend",
    ),
    Case(
        "token-hex",
        TOKENS,
        (
            replace(
                BUTTON_CSS,
                PRIMARY,
                PRIMARY.replace("var(--sf-color-text-on-color)", "#ffffff"),
            ),
        ),
        "npm run lint:css",
        "var(--sf-...); tanımlar src/styles/tokens.css dosyasında",
        folder="frontend",
    ),
    Case(
        "token-ad",
        TOKENS,
        (
            replace(
                BUTTON_CSS,
                PRIMARY,
                PRIMARY.replace("var(--sf-color-text-on-color)", "white"),
            ),
        ),
        "npm run lint:css",
        "var(--sf-...); tanımlar src/styles/tokens.css dosyasında",
        folder="frontend",
    ),
    Case(
        "token-rgb",
        TOKENS,
        (
            replace(
                BUTTON_CSS,
                PRIMARY,
                PRIMARY.replace("var(--sf-color-text-on-color)", "rgb(255 255 255)"),
            ),
        ),
        "npm run lint:css",
        "var(--sf-...); tanımlar src/styles/tokens.css dosyasında",
        folder="frontend",
    ),
    Case(
        "token-bosluk",
        TOKENS,
        (
            replace(
                BUTTON_CSS, "  padding: 0 var(--sf-space-4);\n", "  padding: 0 16px;\n"
            ),
        ),
        "npm run lint:css",
        "yalnız 0, auto ya da var(--sf-space-N) alır",
        folder="frontend",
    ),
    Case(
        "token-satir-ici",
        TOKENS,
        (
            replace(
                "frontend/src/components/StatusBadge/StatusBadge.tsx",
                "    <span className={styles.badge} data-status={status}>\n",
                "    <span\n"
                "      className={styles.badge}\n"
                "      data-status={status}\n"
                '      style={{ color: "#ff0000", padding: "16px" }}\n'
                "    >\n",
            ),
        ),
        "npm run lint",
        "Satır içi stil yok (ADR-015)",
        folder="frontend",
    ),
    Case(
        "kontrast",
        CONTRAST,
        (
            replace(
                "frontend/src/styles/tokens.css",
                "  --sf-color-text-primary: var(--sf-color-gray-900);\n",
                "  --sf-color-text-primary: var(--sf-color-gray-300);\n",
            ),
        ),
        "audit --width 1280",
        "axe ihlali: color-contrast",
        folder="frontend",
        needs_app=True,
    ),
    Case(
        "genislik-360",
        WIDTH,
        (
            replace(
                "frontend/src/pages/staff/AuthLayout.module.css",
                "  width: 100%;\n",
                "  width: 100%;\n  min-width: 480px;\n",
            ),
        ),
        "audit --width 360",
        "yatay kaydırma: scrollWidth",
        folder="frontend",
        needs_app=True,
    ),
    Case(
        "hata-govdesi",
        ERROR_BODY,
        (
            replace(
                APP_PY,
                "_message(500, UNEXPECTED)",
                '_message(500, __import__("traceback").format_exc())',
            ),
        ),
        "pytest -q tests/test_api.py -k hata_govdesi",
        "FAILED tests/test_api.py::test_hata_govdesi_yalniz_mesajdir[unexpected-500]",
    ),
    Case(
        "konum-exif",
        EXIF,
        (
            replace(
                PHOTOS_PY,
                'upright.save(out, format="JPEG", quality=JPEG_QUALITY)',
                'upright.save(out, format="JPEG", quality=JPEG_QUALITY,'
                ' exif=Image.open(io.BytesIO(data)).info.get("exif", b""))',
            ),
        ),
        "pytest -q tests/test_photos.py -k konum",
        "FAILED tests/test_photos.py::test_konum_bilgisi_silinir",
    ),
    Case(
        "meta-veri-yorum",
        EXIF,
        (replace(PHOTOS_PY, "    upright.info = {}\n", ""),),
        "pytest -q tests/test_photos.py -k meta_veri",
        "FAILED tests/test_photos.py::test_ciktida_hicbir_meta_veri_bolumu_kalmaz",
    ),
    Case(
        "tek-acik-is-emri",
        OPEN_ORDER,
        (
            replace(
                "src/servisflow/repository/models.py",
                '            "vehicle_id",\n            unique=True,\n',
                '            "vehicle_id",\n',
            ),
        ),
        "pytest -q tests/test_models.py -k ikinci_acik_is_emri",
        "FAILED tests/test_models.py::test_aracin_ikinci_acik_is_emri_reddedilir",
    ),
    Case(
        "csrf",
        CSRF,
        (replace(APP_PY, "        dependencies=[Depends(csrf_protect)],\n", ""),),
        "pytest -q tests/test_api.py -k csrf",
        "FAILED tests/test_api.py::test_durumu_degistiren_her_yol_csrf_denetler",
    ),
    Case(
        "yazma-kilidi",
        WRITE_LOCK,
        (
            replace(
                "src/servisflow/api/deps.py",
                "        if request.method in UNSAFE_METHODS"
                " and route not in LOCK_IN_ROUTE:\n"
                "            begin_write(session)\n",
                "",
            ),
        ),
        "pytest -q tests/test_api.py -k yazma_kilidi",
        "FAILED tests/test_api.py::test_durumu_degistiren_her_istek_yazma_kilidi",
    ),
    Case(
        "link-ayni-yanit",
        LINK,
        (
            replace(
                APPROVALS_PY,
                "    if work_order is None or work_order.status in CLOSED_STATUSES:\n"
                "        raise NotFoundError(LINK_INVALID)\n",
                "    if work_order is None:\n"
                "        raise NotFoundError(LINK_INVALID)\n"
                "    if work_order.status in CLOSED_STATUSES:\n"
                '        raise NotFoundError("Bu iş emri kapandı.")\n',
            ),
        ),
        "pytest -q tests/test_approvals.py -k ayni_yaniti",
        "test_gecersiz_iptal_ve_teslim_edilmis_link_ayni_yaniti_alir",
    ),
    Case(
        "karar-once-oku-sonra-yaz",
        DECISION,
        (
            # Biçimsel modelin saf yöntemi (Atomic = FALSE): kalemin kararı ve
            # iş emrinin durumu yazmadan önce denetlenmez.
            replace(
                APPROVALS_PY,
                "    proposed = {\n"
                "        line.id for line in lines"
                " if line.approval_status == ApprovalStatus.PROPOSED\n"
                "    }\n",
                "    proposed = {line.id for line in lines}\n",
            ),
            replace(
                APPROVALS_PY,
                "    if not (proposed and work_order.status =="
                " Status.AWAITING_APPROVAL):\n",
                "    if not proposed:\n",
            ),
            replace(
                APPROVALS_PY,
                "                LineItem.approval_status == ApprovalStatus.PROPOSED,\n"
                "                LineItem.work_order_id.in_(awaiting),\n",
                "",
            ),
        ),
        "pytest -q tests/test_approvals.py -k 'kaydedilmez or degistirmez'",
        "FAILED tests/test_approvals.py::test_telefon_kararindan_sonra_link_karari",
    ),
    Case(
        "fiyat-dondurma",
        OFFER,
        (
            replace(
                "src/servisflow/services/workorders.py",
                "LINE_STATUSES = (Status.OPEN, Status.DIAGNOSIS, Status.IN_PROGRESS)",
                "LINE_STATUSES = (Status.OPEN, Status.DIAGNOSIS, Status.IN_PROGRESS,"
                " Status.AWAITING_APPROVAL)",
            ),
        ),
        "pytest -q tests/test_workorders.py -k yalniz_acik_teshis",
        "FAILED tests/test_workorders.py::test_kalem_yalniz_acik_teshis_ve_islemde",
    ),
    Case(
        "karar-turu",
        OFFER,
        (
            replace(
                APPROVALS_PY,
                "    if seen_round != offer_round(session, work_order.id):\n"
                "        raise ConflictError(STALE)\n",
                "",
            ),
        ),
        "pytest -q tests/test_api_approvals.py -k d6",
        "FAILED tests/test_api_approvals.py::test_eski_sayfanin_karari_yeni_fiyata",
    ),
    Case(
        "foto-tur",
        PHOTO,
        (
            replace(
                PHOTOS_PY,
                'formats=["JPEG", "PNG"]',
                'formats=["JPEG", "PNG", "GIF", "BMP"]',
            ),
        ),
        "pytest -q tests/test_photos.py -k turu_icerikten",
        "FAILED tests/test_photos.py::test_turu_icerikten_denetlenir",
    ),
    Case(
        "foto-boyut",
        PHOTO,
        (
            replace(
                PHOTOS_PY,
                "    if len(data) > MAX_UPLOAD_BYTES:\n",
                "    if len(data) > MAX_UPLOAD_BYTES + 1:\n",
            ),
        ),
        "pytest -q tests/test_photos.py -k sinirdan",
        "FAILED tests/test_photos.py::test_sinirdan_1_bayt_buyuk_dosya_reddedilir",
    ),
    Case(
        "tckn",
        TCKN,
        (
            replace(
                "src/servisflow/repository/models.py",
                "    contact_consent: Mapped[bool]\n",
                "    contact_consent: Mapped[bool]\n"
                "    tckn: Mapped[str | None] = mapped_column(String(11))\n",
            ),
        ),
        "pytest -q tests/architecture/test_schema.py",
        "TCKN ve VKN tutulmaz (BR-07)",
    ),
    Case(
        "gecis-kaydi",
        HISTORY,
        (
            replace(
                "src/servisflow/services/workflow.py",
                "staff_id=actor.staff_id if isinstance(actor, Actor) else None,",
                "staff_id=None,",
            ),
        ),
        "pytest -q tests/test_workflow.py -k zamani_ve_yapani",
        "FAILED tests/test_workflow.py::test_gecisin_zamani_ve_yapani_kaydedilir",
    ),
    Case(
        "lint-mesaji",
        LINT_MESSAGE,
        (
            replace(
                "tools/check_forbidden_api.py",
                "`services.clock.Clock` parametresi alın",
                "saat parametresi alın",
            ),
        ),
        "pytest -q tests/test_check_forbidden_api.py",
        "FAILED tests/test_check_forbidden_api.py::test_serviste_saat_okumak_yasak",
    ),
    Case(
        "belge-baglanti",
        DOCS,
        (
            new_file(
                NEW_DOC, DOC_HEAD + "[Kırık](yok.md)\n" + DOC_HISTORY + "| v0.1 | | |\n"
            ),
        ),
        CHECK_DOCS,
        "Kırık bağlantı:",
    ),
    Case(
        "belge-capa",
        DOCS,
        (
            new_file(
                NEW_DOC,
                DOC_HEAD + "[Kırık](README.md#yok)\n" + DOC_HISTORY + "| v0.1 | | |\n",
            ),
        ),
        CHECK_DOCS,
        "Kırık bölüm çapası:",
    ),
    Case(
        "belge-surum",
        DOCS,
        (new_file(NEW_DOC, DOC_HEAD + DOC_HISTORY + "| v0.1 | | |\n| v0.2 | | |\n"),),
        CHECK_DOCS,
        "Sürüm uyumsuz:",
    ),
    Case(
        "belge-kod",
        DOCS,
        (
            new_file(
                NEW_DOC,
                DOC_HEAD + "Tanımsız bulgu: B98.\n" + DOC_HISTORY + "| v0.1 | | |\n",
            ),
        ),
        CHECK_DOCS,
        "Tanımsız kod: B98",
    ),
    Case(
        "belge-readme-eksik",
        DOCS,
        (
            replace(
                "docs/v2/README.md",
                "| [kod-inceleme-kayitlari.md](faz3/kod-inceleme-kayitlari.md) |",
                "| kod-inceleme-kayitlari.md |",
            ),
        ),
        CHECK_DOCS,
        "README'de yok:",
    ),
    Case(
        "govde-siniri",
        BODY_LIMIT,
        (replace(APP_PY, "    app.add_middleware(BodyLimitMiddleware)\n", ""),),
        "pytest -q tests/test_api_body_limit.py",
        "FAILED tests/test_api_body_limit.py::test_her_yolun_govdesi_sinirlidir",
    ),
    Case(
        "denetim-karakteri",
        CONTROL,
        (
            replace(
                "src/servisflow/services/text.py",
                '    text = value or ""',
                '    text = (value or "").strip()',
            ),
        ),
        "pytest -q tests/test_text.py",
        "FAILED tests/test_text.py::test_tek_satirli_alan_her_denetim_karakterini",
    ),
    Case(
        "bicim-karakteri",
        CONTROL,
        (
            replace(
                "src/servisflow/services/text.py",
                'HIDDEN = ("Cc", "Cf")',
                'HIDDEN = ("Cc",)',
            ),
        ),
        "pytest -q tests/test_text.py",
        "FAILED tests/test_text.py::test_her_alan_gorunmeyen_bicim_karakterini",
    ),
    Case(
        "metni-once-degistirme",
        CONTROL,
        (
            replace(
                "src/servisflow/services/workorders.py",
                "    labor = kind == LineKind.LABOR",
                "    labor = kind == LineKind.LABOR"
                '\n    description = " ".join((description or "").split())',
            ),
        ),
        "pytest -q tests/architecture/test_text_inputs.py",
        "clean_text(..., collapse=True) kullanın",
    ),
    Case(
        "giris-noktasi",
        ENTRY,
        (
            replace(
                "src/servisflow/demo_data.py",
                'if __name__ == "__main__":\n    run(main)',
                'if __name__ == "__main__":\n    sys.exit(main())',
            ),
        ),
        "pytest -q tests/architecture/test_entry_points.py",
        "yalnız `run(main)` çağırır",
    ),
    Case(
        "giris-noktasi-arac",
        ENTRY,
        (
            replace(
                "tools/check_docs.py",
                '    sys.stdout.reconfigure(encoding="utf-8")\n'
                "    sys.exit(main(sys.argv))",
                "    sys.exit(main(sys.argv))",
            ),
        ),
        "pytest -q tests/architecture/test_entry_points.py",
        'bloğu `sys.stdout.reconfigure(encoding="utf-8")` ile başlar',
    ),
)


def flat(text):
    """Araçlar uzun satırı böler; karşılaştırma boşluktan bağımsızdır."""
    return " ".join(text.split())


def git(*args):
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def apply(edits, changed, created):
    """Değişiklikleri uygular; her dosya değişmeden önce geri alma listesine girer."""
    for edit in edits:
        path = ROOT / edit.path
        if edit.old is None:
            if path.exists():
                raise CaseError(f"Dosya zaten var: {edit.path}")
            created.append(path)
            path.write_text(edit.new, encoding="utf-8", newline="\n")
            continue
        text = path.read_text(encoding="utf-8")
        if text.count(edit.old) != 1:
            raise CaseError(f"Bozulacak metin {edit.path} içinde 1 kez geçmiyor")
        changed.append(edit.path)
        path.write_text(text.replace(edit.old, edit.new), "utf-8", newline="\n")


def restore(changed, created):
    for path in created:
        path.unlink(missing_ok=True)
    if changed:
        git("checkout", "--", *changed)


def app_commands(case):
    """Bozuk ön yüzü ayrı klasöre derler; sürücüyle açar, denetler, durdurur."""
    run_id = f"prove-{case.id}-{time.strftime('%Y%m%d-%H%M%S')}"
    dist = f"../.verify/prove-rules/{case.id}/dist"
    on_run = f"--run {run_id}"
    setup = (
        f"npm run build -- --outDir {dist} --emptyOutDir",
        f"{DRIVER} launch {on_run} --dist {dist}",
        f"{DRIVER} open /giris {on_run}",
    )
    command = f"{DRIVER} {case.command} {on_run} --out {case.id}.json"
    return setup, command, f"{DRIVER} stop {on_run}"


class CaseError(Exception):
    """Durum kurulamadı: bozulacak metin yok ya da hazırlık komutu kaldı."""


def run_logged(bash, command, folder, env, log):
    text, result = run_step(bash, command, folder, env)
    log.append(f"$ {text}\nexit={result.returncode}\n{result.stdout}{result.stderr}")
    return result


def execute(case, bash, env, log):
    """Bozar ve zorlayan komutu çalıştırır; sonra her durumda geri alır."""
    folder = ROOT / case.folder
    setup, command, teardown = ((), case.command, None)
    if case.needs_app:
        setup, command, teardown = app_commands(case)
    changed, created = [], []
    try:
        apply(case.edits, changed, created)
        for step in setup:
            if run_logged(bash, step, folder, env, log).returncode != 0:
                raise CaseError(f"hazırlık kaldı: {step}")
        return run_logged(bash, command, folder, env, log)
    finally:
        if teardown:
            run_logged(bash, teardown, folder, env, log)
        restore(changed, created)


def judge(case, result):
    """Komut 0 dışında bir kodla çıkmalı ve çıktı beklenen metni içermeli."""
    output = result.stdout + result.stderr
    if result.returncode == 0:
        return "GEÇTİ", "komut 0 ile çıktı"
    if flat(case.expect) not in flat(output):
        return "BEKLENMEYEN", f"çıktıda yok: {case.expect}"
    lines = [ln for ln in output.splitlines() if flat(case.expect) in flat(ln)]
    return "KALDI", flat((lines or [case.expect])[0])[:200]


def run_case(case, bash, env):
    """Durumu çalıştırır; (sonuç, kanıt satırı, tam çıktı) döndürür."""
    log = []
    try:
        verdict, evidence = judge(case, execute(case, bash, env, log))
    except (CaseError, OSError) as exc:
        verdict, evidence = "HATA", str(exc)
    return verdict, evidence, "\n".join(log)


def selected(args):
    return [
        case
        for case in CASES
        if args.case in (None, case.id) and not (args.skip_app and case.needs_app)
    ]


def main(argv):
    parser = argparse.ArgumentParser(prog="python tools/prove_rules.py")
    parser.add_argument("--case", choices=[case.id for case in CASES])
    parser.add_argument(
        "--skip-app", action="store_true", help="needs_app durumlarını atla"
    )
    args = parser.parse_args(argv)
    if git("status", "--porcelain").strip():
        print("Çalışma ağacı temiz değil: önce commit et ya da değişiklikleri sakla.")
        return 1
    bash = find_bash()
    env = step_env({"PYTHONPATH": "src"}, {"env": {"MSYS_NO_PATHCONV": "1"}})
    LOGS.mkdir(parents=True, exist_ok=True)
    rows = [("Kural", "Örnek", "Komut", "Sonuç")]
    for case in selected(args):
        verdict, evidence, log = run_case(case, bash, env)
        (LOGS / f"{case.id}.log").write_text(log, encoding="utf-8")
        command = f"driver {case.command}" if case.needs_app else case.command
        rows.append((case.rule, case.id, command, verdict))
        print(f"[{verdict}] {case.id}: {evidence}")
    print()
    print_table(rows)
    status = git("status", "--porcelain").strip()
    print(f"\ngit status --porcelain: {status or '(temiz)'}")
    return 0 if all(row[3] == "KALDI" for row in rows[1:]) and not status else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
