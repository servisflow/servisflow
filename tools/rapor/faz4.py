"""Faz 4 raporunu üretir: Word (.docx) ve Word kuruluysa PDF.

Sayılar elle yazılmaz. Üretici `docs/v2/faz4/olcum/` altındaki kayıtları, KR
kaydını, CI tanımını ve belge dizinini okur. Metin `tools/rapor/faz4.md`
şablonundadır. Şablondaki `{ad}` yer tutucuları kayıtlardan doldurulur;
`{T:anahtar}`, `{F:anahtar}` ve `{K:anahtar}` atıfları tablo, şekil ve kod
numarasına çevrilir. Şablon komutları `::` ile başlar (kapak, tablo, şekil, kod,
not, liste, kaynaklar, sayfa).

Kullanım:
    python tools/rapor/faz4.py --cikti <klasör> [--kapak <kapak.json>] [--pdf]

Gereksinimler `tools/rapor/gereksinimler.txt` dosyasındadır. Kapak bilgisi
(öğrenci numaraları) kişisel veridir; `kapak.json` depoya girmez.
"""

import argparse
import ast
import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OLCUM = ROOT / "docs/v2/faz4/olcum"
TEMPLATE = Path(__file__).with_name("faz4.md")
FONT = "Times New Roman"
SEQUENCES = {"T": ("Tablo", "Tablo"), "F": ("Sekil", "Şekil"), "K": ("Kod", "Kod")}
REF = re.compile(r"\{([TFK]):([a-z0-9_]+)\}")
INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")


# --- Kayıtlar ---------------------------------------------------------------


def read_json(name: str) -> dict:
    return json.loads((OLCUM / name).read_text(encoding="utf-8"))


def read_csv(name: str) -> list[dict]:
    with (OLCUM / name).open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def num(value) -> str:
    """Türkçe sayı: binlik ayırıcı nokta, ondalık virgül."""
    if isinstance(value, int):
        return f"{value:,}".replace(",", ".")
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def kr_rows() -> list[dict]:
    text = (ROOT / "docs/v2/faz3/kod-inceleme-kayitlari.md").read_text(encoding="utf-8")
    rows = []
    for line in text.splitlines():
        if not line.startswith("| KR-"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        first = re.split(r"(?<=\.)\s", cells[3], maxsplit=1)[0]
        rows.append(
            {
                "kod": cells[0],
                "uc": cells[1].split(" ")[0],
                "bulgu": first,
                "tur": cells[4],
                "onem": cells[5],
                "durum": cells[6],
            }
        )
    return rows


def ci_steps() -> list[tuple[str, str]]:
    text = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    steps, job = [], ""
    for line in text.splitlines():
        found_job = re.match(r"^  ([a-z-]+):\s*$", line)
        if found_job:
            job = found_job.group(1)
        found = re.match(r"^\s+- name: (.+)$", line)
        if found and job:
            steps.append((job, found.group(1).strip()))
    return steps


def faz3_docs() -> list[list[str]]:
    text = (ROOT / "docs/v2/README.md").read_text(encoding="utf-8")
    rows = []
    for line in text.splitlines():
        if line.startswith("| Faz 3 |"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            name = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cells[1])
            rows.append([f"`{name}`", cells[2], cells[3]])
    return rows


def check_docs() -> tuple[str, str]:
    result = subprocess.run(  # nosec B603: sabit komut
        [sys.executable, "-I", "tools/check_docs.py", "docs/v2"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    count = re.search(r"(\d+) belge", lines[-1])
    return (count.group(1) if count else "?"), lines[0]


def load() -> dict:
    return {
        "test": read_json("testler.json"),
        "mc": read_json("mccabe-ozet.json"),
        "fn": read_csv("mccabe-fonksiyonlar.csv"),
        "mod": read_csv("mccabe-moduller.csv"),
        "yayin": read_json("yayin-testleri.json"),
        "kr": kr_rows(),
        "ci": ci_steps(),
        "faz3": faz3_docs(),
        "belge": check_docs(),
    }


# --- Yer tutucular -----------------------------------------------------------


def example_function(fn: list[dict]) -> dict:
    """5.1'deki örnek; metin 2 `if` ve 2 `and` der, ölçüm 5 olmalıdır."""
    found = [r for r in fn if r["fonksiyon"] == "_due_date"]
    if len(found) != 1 or found[0]["karmasiklik"] != "5":
        sys.exit("Örnek fonksiyon değişti: 5.1'deki örnek hesabı güncelle.")
    return found[0]


EXPECTED_UNTESTED = {
    "BR": [],
    "FR": ["FR-25", "FR-31"],
    "NFR": ["NFR-01", "NFR-02", "NFR-03", "NFR-09"],
}


def check_statements(test: dict) -> None:
    """3.2'deki açıklamalar sabit metindir; kayıt değişirse metin de değişmeli."""
    untested = {k: v["testsiz"] for k, v in test["izlenebilirlik"].items()}
    if untested != EXPECTED_UNTESTED:
        sys.exit(f"Testsiz kodlar değişti: {untested}. 3.2'deki açıklamayı güncelle.")
    if test["arka uç"]["atlandi"] != 1:
        sys.exit("Atlanan test sayısı değişti: 3.2'deki açıklamayı güncelle.")


def test_sources() -> list[Path]:
    return [
        p for p in (ROOT / "tests").rglob("test_*.py") if "__pycache__" not in p.parts
    ]


def workflow_table() -> tuple[int, int]:
    """`tests/test_workflow.py`: durum sayısı ve izinli geçiş (durum çifti) sayısı."""
    tree = ast.parse((ROOT / "tests/test_workflow.py").read_text(encoding="utf-8"))
    sizes = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            value = node.value
            if isinstance(value, (ast.Dict, ast.List)):
                items = value.keys if isinstance(value, ast.Dict) else value.elts
                sizes[node.targets[0].id] = len(items)
    if sizes.get("EXPECTED") != 14:
        sys.exit("İzinli geçiş sayısı değişti: 3.3.3'teki belge farkı notunu güncelle.")
    return sizes["STATUSES"], sizes["EXPECTED"]


def static_counts(test: dict) -> dict[str, str]:
    texts = [p.read_text(encoding="utf-8") for p in test_sources()]
    statuses, allowed = workflow_table()
    race = (ROOT / "tests/test_api_concurrency.py").read_text(encoding="utf-8")
    return {
        "durum_sayisi": num(statuses),
        "gecis_izinli": num(allowed),
        "gecis_hucre": num(statuses * (statuses - 1) * 4),
        "n_given": num(sum(t.count("@given(") for t in texts)),
        "n_parametrize": num(sum(t.count("@pytest.mark.parametrize") for t in texts)),
        "n_yaris": num(race.count("\ndef test_")),
        "n_mimari": num(test["arka uç"]["gruplar"]["mimari kurallar"]),
        "be_dal": num(test["arka uç"]["kapsama"]["dal"]),
    }


def context(data: dict) -> dict[str, str]:
    test, mc, yayin = data["test"], data["mc"], data["yayin"]
    check_statements(test)
    back, front, layers = mc["arka uç"], mc["ön yüz"], mc["katmanlar"]
    fn = data["fn"]
    load_ = yayin["yuk"]
    total = back["fonksiyon"] + front["fonksiyon"]
    grade_a = back["dereceler"]["A"] + front["dereceler"]["A"]
    trace = test["izlenebilirlik"]
    out = {
        "kod_commit": yayin["ortam"]["kod_commit"],
        "belge_sayisi": data["belge"][0],
        "belge_sonuc": data["belge"][1],
        "ci_adim": num(len(data["ci"])),
        "test_tarih": tr_date(test["tarih"]),
        "be_test": num(test["arka uç"]["test"]),
        "be_kaldi": num(test["arka uç"]["kaldi"]),
        "be_atlandi": num(test["arka uç"]["atlandi"]),
        "be_kapsama": num(test["arka uç"]["kapsama"]["toplam"]),
        "fe_dosya": num(test["ön yüz"]["dosya"]),
        "fe_test": num(test["ön yüz"]["test"]),
        "fe_kaldi": num(test["ön yüz"]["kaldi"]),
        "fe_satir": num(test["ön yüz"]["kapsama"]["lines"]),
        "fe_dal": num(test["ön yüz"]["kapsama"]["branches"]),
        "fe_fonk": num(test["ön yüz"]["kapsama"]["functions"]),
        "harita_dosya": num(
            len(list((ROOT / "docs/v2/ozellik-haritasi").glob("*.md"))) - 1
        ),
        "guv_denetim": num(len(yayin["guvenlik"])),
        "guv_gecti": num(sum(1 for g in yayin["guvenlik"] if g["gecti"])),
        "yuk_kullanici": num(load_["kullanici"]),
        "yuk_sure": num(load_["sure_sn"]),
        "yuk_bekleme": load_["bekleme_sn"],
        "yuk_istek": num(load_["istek"]),
        "yuk_p95_max": num(max(u["p95_ms"] for u in load_["uclar"])),
        "yuk_bellek": load_["bellek_mb"],
        "yuk_islemci": load_["islemci_yuzde"],
        "nfr_arac": num(yayin["nfr11"]["arac"]),
        "nfr_yukleme": num(yayin["nfr11"]["yukleme_sn"]),
        "nfr_en_uzun": num(yayin["nfr11"]["en_uzun_ms"]),
        "nfr_esik": num(yayin["nfr11"]["esik_ms"]),
        "e2e_adim": num(len(yayin["uctan_uca"])),
        "e2e_gecti": num(sum(1 for s in yayin["uctan_uca"] if s["sonuc"] == "Geçti")),
        "bulgu_sayisi": num(len(yayin["bulgular"])),
        "acik_bulgu": num(sum(1 for b in yayin["bulgular"] if b["durum"] == "Açık")),
        "kr_sayisi": num(len(data["kr"])),
        "kr_dusuk": num(sum(1 for k in data["kr"] if k["onem"] == "Düşük")),
        "kr_ertelendi": num(sum(1 for k in data["kr"] if k["durum"] == "ertelendi")),
        "mc_radon": mc["radon"],
        "mc_eslint": mc["eslint"].lstrip("v"),
        "mc_tarih": tr_date(mc["tarih"]),
        "mc_sinifli_ort": num(mc["sinif_dahil_ortalama"]),
        "mc_be_ort": num(back["ortalama"]),
        "mc_toplam": num(total),
        "mc_a_yuzde": num(round(100 * grade_a / total, 1)),
        "mc_be_dosya": num(back["dosya"]),
        "mc_fe_dosya": num(front["dosya"]),
        "mc_9_10": num(sum(1 for r in fn if int(r["karmasiklik"]) >= 9)),
        "mc_on": num(sum(1 for r in fn if r["karmasiklik"] == "10")),
        "mc_on_be": num(
            sum(1 for r in fn if r["karmasiklik"] == "10" and r["dosya"][:4] == "src/")
        ),
        "mc_fe_fonk": num(front["fonksiyon"]),
        "mc_adsiz": num(
            sum(1 for r in fn if r["fonksiyon"] == "(adsız ok fonksiyonu)")
        ),
        "mc_srv_ort": num(layers["arka uç/services"]["ortalama"]),
        "mc_api_ort": num(layers["arka uç/api"]["ortalama"]),
        "mc_api_max": num(layers["arka uç/api"]["en_yuksek"]),
        "ornek_cc": example_function(fn)["karmasiklik"],
        "platform_sayisi": num(len(yayin["platformlar"])),
        "yayin_tarih": tr_date(yayin["tarih"]),
        "adres": yayin["ortam"]["adres"],
        "kk5_kosul": num(len(yayin["kk5"])),
        "kk5_evet": num(sum(1 for k in yayin["kk5"] if k["durum"].startswith("Evet"))),
    }
    for kind in ("BR", "FR", "NFR"):
        out[f"{kind.lower()}_testte"] = num(trace[kind]["testte"])
    out.update(static_counts(test))
    return out


def tr_date(iso: str) -> str:
    year, month, day = iso.split("-")
    return f"{day}.{month}.{year}"


# --- Üretilen tablolar ------------------------------------------------------


def t_ci(d):
    names = {"arka-uc": "Arka uç", "on-yuz": "Ön yüz"}
    rows = [[names.get(job, job), step] for job, step in d["ci"]]
    return ["İş", "Adım"], [r for r in rows if not r[1].startswith("Bağımlılık")]


def t_gruplar(d):
    groups = d["test"]["arka uç"]["gruplar"]
    rows = [[name, num(count)] for name, count in sorted(groups.items())]
    rows.append(["Toplam", num(d["test"]["arka uç"]["test"])])
    return ["Grup", "Test"], rows


def t_kapsama(d):
    cov = d["test"]["arka uç"]["kapsama"]
    rows = [
        [f"`{name}`", num(v["satir"]), num(v["dal"])]
        for name, v in cov["katmanlar"].items()
    ]
    rows.append(["Toplam", num(cov["satir"]), num(cov["dal"])])
    return ["Katman", "Satır (%)", "Dal (%)"], rows


def t_izlenebilirlik(d):
    rows = []
    for kind, v in d["test"]["izlenebilirlik"].items():
        missing = ", ".join(v["testsiz"]) or "Yok"
        rows.append([kind, num(v["tanimli"]), num(v["testte"]), missing])
    return ["Tür", "Tanımlı", "Testte geçen", "Testte geçmeyen kodlar"], rows


def t_faz3(d):
    return ["Belge", "İçerik", "Sürüm"], d["faz3"]


def t_onuretim(d):
    back, front = d["test"]["arka uç"], d["test"]["ön yüz"]
    ci = (
        f"Geçti. Arka uçta {num(back['test'])} test, kapsama "
        f"%{num(back['kapsama']['toplam'])}. Ön yüzde {num(front['test'])} test."
    )
    rows = [["CI kalite kapıları (KK-3)", "GitHub Actions", ci]]
    for item in d["yayin"]["on_uretim"]:
        rows.append(
            [item["test"], item["ortam"], f"{item['sonuc']}. {item['ayrinti']}"]
        )
    return ["Test", "Ortam", "Sonuç"], rows


def t_duman(d):
    return ["Denetim", "Sonuç"], [
        [r["denetim"], r["sonuc"]] for r in d["yayin"]["duman"]
    ]


def t_guvenlik(d):
    rows = [[r["denetim"], r["beklenen"], r["sonuc"]] for r in d["yayin"]["guvenlik"]]
    return ["Denetim", "Beklenen", "Sonuç"], rows


def t_yuk(d):
    load_ = d["yayin"]["yuk"]
    rows = [
        [
            u["uc"],
            num(u["istek"]),
            num(u["ortanca_ms"]),
            num(u["p95_ms"]),
            num(u["en_uzun_ms"]),
            num(u["hata"]),
        ]
        for u in load_["uclar"]
    ]
    rows.append(["Toplam", num(load_["istek"]), "", "", "", num(load_["hata"])])
    return [
        "Uç nokta",
        "İstek",
        "Ortanca (ms)",
        "%95 (ms)",
        "En uzun (ms)",
        "Hata",
    ], rows


def t_nfr11(d):
    n = d["yayin"]["nfr11"]
    rows = [
        ["Araç sayısı", num(n["arac"])],
        ["Arama sayısı", num(n["arama"])],
        ["Ortanca", f"{num(n['ortanca_ms'])} ms"],
        ["%95", f"{num(n['p95_ms'])} ms"],
        ["En uzun", f"{num(n['en_uzun_ms'])} ms"],
        ["Eşik (NFR-11)", f"{num(n['esik_ms'])} ms"],
        ["Sonuç", "Geçti" if n["en_uzun_ms"] <= n["esik_ms"] else "Kaldı"],
    ]
    return ["Ölçü", "Değer"], rows


def t_eknfr(d):
    rows = [
        [f"`{q['sorgu']}`", num(q["ortanca_ms"]), num(q["en_uzun_ms"]), num(q["sonuc"])]
        for q in d["yayin"]["nfr11"]["sorgular"]
    ]
    return ["Sorgu", "Ortanca (ms)", "En uzun (ms)", "Sonuç sayısı"], rows


def t_uctanuca(d):
    rows = [
        [str(i), s["adim"], f"{s['sonuc']}. {s['ayrinti']}"]
        for i, s in enumerate(d["yayin"]["uctan_uca"], 1)
    ]
    return ["#", "Adım", "Sonuç"], rows


def t_operasyon(d):
    rows = [
        [r["test"], r["yontem"], f"{r['sonuc']}. {r['ayrinti']}"]
        for r in d["yayin"]["operasyon"]
    ]
    return ["Test", "Yöntem", "Sonuç"], rows


def t_bulgular(d):
    rows = [
        [b["kod"], b["bulgu"], b["onem"], b["durum"], b["oneri"]]
        for b in d["yayin"]["bulgular"]
    ]
    return ["Kod", "Bulgu", "Önem", "Durum", "Öneri"], rows


def t_kr(d):
    rows = [[k["kod"], k["uc"], k["bulgu"], k["onem"], k["durum"]] for k in d["kr"]]
    return ["Kod", "UC", "Bulgu (ilk cümle)", "Önem", "Durum"], rows


def t_katman(d):
    rows = []
    for name, v in d["mc"]["katmanlar"].items():
        rows.append(layer_row(name, v))
    rows.append(layer_row("Arka uç toplam", d["mc"]["arka uç"]))
    rows.append(layer_row("Ön yüz toplam", d["mc"]["ön yüz"]))
    header = [
        "Katman",
        "Dosya",
        "Fonksiyon",
        "Ortalama",
        "Ortanca",
        "En yüksek",
        "A",
        "B",
    ]
    return header, rows


def layer_row(name: str, v: dict) -> list[str]:
    return [
        name,
        num(v["dosya"]),
        num(v["fonksiyon"]),
        num(v["ortalama"]),
        num(v["ortanca"]),
        num(v["en_yuksek"]),
        num(v["dereceler"]["A"]),
        num(v["dereceler"]["B"]),
    ]


def module_row(m: dict) -> list[str]:
    return [
        f"`{m['dosya'].replace('frontend/src/', '').replace('src/', '')}`",
        num(int(m["fonksiyon_sayisi"])),
        num(float(m["ortalama"])),
        num(int(m["en_yuksek"])),
        num(int(m["sloc"])),
    ]


MODULE_HEADER = ["Dosya", "Fonksiyon", "Ortalama", "En yüksek", "SLOC"]


def t_modul(d):
    mods = [m for m in d["mod"] if int(m["fonksiyon_sayisi"]) >= 5]
    mods.sort(key=lambda m: -float(m["ortalama"]))
    return MODULE_HEADER, [module_row(m) for m in mods[:10]]


def t_ekmodul(d):
    mods = sorted(d["mod"], key=lambda m: (m["katman"], m["dosya"]))
    return MODULE_HEADER, [module_row(m) for m in mods]


def t_en(d):
    top = [r for r in d["fn"] if int(r["karmasiklik"]) >= 9]
    top.sort(key=lambda r: (-int(r["karmasiklik"]), r["dosya"]))
    rows = [
        [
            r["karmasiklik"],
            f"`{r['fonksiyon']}`",
            f"`{r['dosya'].replace('frontend/src/', '').replace('src/', '')}`",
            num(int(r["satir"])),
        ]
        for r in top
    ]
    return ["Karmaşıklık", "Fonksiyon", "Dosya", "Satır"], rows


def t_platformlar(d):
    rows = [
        [p["platform"], p["tarih"], p["sonuc"], p["gerekce"]]
        for p in d["yayin"]["platformlar"]
    ]
    return ["Ortam", "Tarih", "Sonuç", "Gerekçe"], rows


def t_ortam(d):
    o = d["yayin"]["ortam"]
    rows = [
        ["Adres", o["adres"]],
        ["Sağlayıcı", f"{o['saglayici']}, {o['bolge']}"],
        [
            "Makine",
            f"{o['makine']}: {o['ocpu']} OCPU, {o['bellek_gb']} GB bellek, "
            f"{o['disk_gb']} GB disk, {o['takas_gb']} GB takas alanı",
        ],
        ["İşletim sistemi", o["isletim_sistemi"]],
        ["Kod", f"`v2` dalı, commit {o['kod_commit']} (PR {o['kod_pr']})"],
        [
            "Paketleme",
            f"`{o['dockerfile']}` ile Docker imajı ({o['imaj_mb']} MB); "
            f"Docker {o['docker']}; tek uvicorn süreci",
        ],
        ["Veritabanı", o["veritabani"]],
        ["HTTPS", f"Caddy {o['caddy']}; sertifika {o['sertifika']}"],
        ["ARM denemesi", o["arm_denemesi"]],
    ]
    return ["Öğe", "Değer"], rows


def t_kk5(d):
    return ["Koşul", "Durum"], [[k["kosul"], k["durum"]] for k in d["yayin"]["kk5"]]


DECISION_TABLES = {
    "KT-1": "Müşteri kararı",
    "KT-2": "Bulgu kaydı",
    "KT-3": "Kapanış kontrolü",
    "KT-4": "Ödeme durumu",
    "KT-5": "Çevrimdışı öğe",
}


def t_kararlar(d):
    rows = []
    for code, topic in DECISION_TABLES.items():
        files = sorted(
            p.name
            for p in test_sources()
            if re.search(rf"\b{code}\b", p.read_text(encoding="utf-8"))
        )
        if not files:
            sys.exit(f"{code} için test bulunamadı: 3.3.4'ü güncelle.")
        rows.append([code, topic, ", ".join(f"`{f}`" for f in files)])
    return ["Tablo", "Konu", "Test dosyaları"], rows


def t_teknikler(d):
    c = static_counts(d["test"])
    front = num(d["test"]["ön yüz"]["test"])
    rows = [
        [
            "Sınır değer analizi",
            "Kara kutu",
            "Evet",
            "Km, tutar, miktar, uzunluklar",
            f"{c['n_parametrize']} parametreli test (denklik ile ortak)",
            "{K:km}",
        ],
        [
            "Denklik sınıfları",
            "Kara kutu",
            "Evet",
            "Plaka, şasi, telefon, dosya türü",
            "Parametreli testlerle",
            "{K:plaka}",
        ],
        [
            "Durum geçiş testi",
            "Kara kutu",
            "Evet",
            "İş emri durumları",
            f"{c['gecis_hucre']} test, {c['gecis_izinli']} izinli geçiş",
            "{K:gecis}",
        ],
        [
            "Karar tablosu",
            "Kara kutu",
            "Evet",
            "KT-1 – KT-5",
            "5 tablonun 5'i",
            "{K:kt4}",
        ],
        [
            "Özellik tabanlı test",
            "Kara kutu",
            "Evet",
            "Plaka, telefon, tutar",
            f"{c['n_given']} Hypothesis testi",
            "{K:hypothesis}",
        ],
        [
            "Hata tahmini",
            "Kara kutu",
            "Evet",
            "Çift gönderim, yarış, başkasının kaydı",
            f"{c['n_yaris']} yarış testi",
            "{K:cift}",
        ],
        ["Keşif", "Kara kutu", "Evet", "Plansız kullanım", "Yapılmadı (3.4)", "—"],
        [
            "Dal kapsaması",
            "Beyaz kutu",
            "Evet",
            "api, services, repository",
            f"Dal kapsaması %{c['be_dal']}",
            "{T:kapsama}",
        ],
        [
            "Yapısal kural testi",
            "Beyaz kutu",
            "Hayır",
            "Kaynak kod",
            f"{c['n_mimari']} test",
            "{K:yapisal}",
        ],
        [
            "Ön yüz kullanıcı testi",
            "Kara kutu",
            "Hayır",
            "Ekranlar",
            f"{front} test",
            "{K:onyuz}",
        ],
    ]
    return ["Teknik", "Tür", "Planda", "Uygulandığı yer", "Ölçü", "Örnek"], rows


TABLES = {name[2:]: fn for name, fn in globals().items() if name.startswith("t_")}
LISTS = {
    "canlida": lambda d: d["yayin"]["canlida_kalan"],
    "kisitlar": lambda d: d["yayin"]["kisitlar"],
}


# --- Şekiller ---------------------------------------------------------------


def f_yuk(d, path: Path) -> None:
    ends = d["yayin"]["yuk"]["uclar"]
    names = [u["uc"] for u in ends]
    x = range(len(names))
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    ax.bar(
        [i - 0.2 for i in x],
        [u["ortanca_ms"] for u in ends],
        0.4,
        label="Ortanca",
        color="#4C72B0",
    )
    ax.bar(
        [i + 0.2 for i in x],
        [u["p95_ms"] for u in ends],
        0.4,
        label="%95",
        color="#DD8452",
    )
    ax.set_xticks(list(x), names)
    ax.set_ylabel("ms")
    ax.legend(frameon=False)
    finish(fig, ax, path)


def f_dagilim(d, path: Path) -> None:
    values = range(1, 11)
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    for offset, side, color in (
        (-0.2, "arka uç", "#4C72B0"),
        (0.2, "ön yüz", "#DD8452"),
    ):
        rows = [int(r["karmasiklik"]) for r in d["fn"] if r["katman"].startswith(side)]
        share = [100 * rows.count(v) / len(rows) for v in values]
        ax.bar(
            [v + offset for v in values],
            share,
            0.4,
            label=side.capitalize(),
            color=color,
        )
    ax.set_xticks(list(values))
    ax.set_xlabel("Karmaşıklık")
    ax.set_ylabel("Fonksiyonların yüzdesi")
    ax.legend(frameon=False)
    finish(fig, ax, path)


def finish(fig, ax, path: Path) -> None:
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


FIGURES = {"yuk": f_yuk, "dagilim": f_dagilim}


CODE = {
    "ornek": ("src/servisflow/services/payments.py", ["_due_date"]),
    "km": (
        "tests/test_intake.py",
        [
            "test_ilk_kabulde_km_araligi_kabul_edilir",
            "test_aralik_disindaki_km_reddedilir",
        ],
    ),
    "plaka": (
        "tests/test_plate_phone.py",
        ["test_turk_plakasi_il_kodu_harf_ve_rakam_sinirlari"],
    ),
    "gecis": ("tests/test_workflow.py", ["EXPECTED"]),
    "kt4": ("tests/test_payments.py", ["test_kt4_sutunlari"]),
    "hypothesis": (
        "tests/test_plate_phone.py",
        ["test_gecerli_her_turk_plakasi_yazimdan_bagimsiz_ayni_normalize_hali_verir"],
    ),
    "cift": (
        "tests/test_approvals.py",
        ["test_ikinci_gonderim_hicbir_seyi_degistirmez"],
    ),
    "yapisal": (
        "tests/architecture/test_status_writes.py",
        ["test_durumu_yalniz_workflow_yazar"],
    ),
    "onyuz": (
        "frontend/src/pages/staff/IntakePage.test.tsx",
        ["zorunlu açı eksikse istek gitmez"],
    ),
}


def python_block(lines: list[str], tree: ast.Module, name: str) -> list[str]:
    """Adı verilen fonksiyonun (süsleyicileriyle) ya da atamanın satırları."""
    for node in tree.body:
        names = (
            [node.name]
            if hasattr(node, "name")
            else [t.id for t in getattr(node, "targets", []) if isinstance(t, ast.Name)]
        )
        if name in names:
            first = min(
                [node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])]
            )
            return lines[first - 1 : node.end_lineno]
    sys.exit(f"Rapordaki kod örneği bulunamadı: {name}. Şablonu güncelle.")


def test_block(lines: list[str], title: str) -> list[str]:
    """Vitest'te başlığı verilen `it(...)` bloğu."""
    for i, line in enumerate(lines):
        if "it(" in line and title in line:
            indent = line[: len(line) - len(line.lstrip())]
            for j in range(i + 1, len(lines)):
                if lines[j] == f"{indent}}});":
                    return lines[i : j + 1]
    sys.exit(f"Rapordaki test örneği bulunamadı: {title}. Şablonu güncelle.")


def code_block(d, key: str) -> list[str]:
    if key == "ornek":
        example_function(d["fn"])
    path, names = CODE[key]
    text = (ROOT / path).read_text(encoding="utf-8")
    lines = text.splitlines()
    out: list[str] = []
    for name in names:
        if out:
            out.append("")
        if path.endswith(".py"):
            out += python_block(lines, ast.parse(text), name)
        else:
            out += test_block(lines, name)
    return out


# --- Şablon -----------------------------------------------------------------


def parse(text: str) -> list[tuple]:
    """Şablonu bloklara böler: başlık, paragraf, liste, tablo, komut."""
    blocks, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            blocks.append(("h", level, line.lstrip("#").strip()))
            i += 1
        elif line.startswith("::kaynaklar"):
            i, items = take(lines, i + 1, lambda x: x.startswith("["))
            blocks.append(("kaynaklar", items))
        elif line.startswith("::"):
            i = directive(blocks, lines, i)
        elif line.startswith("- ") or re.match(r"^\d+\. ", line):
            ordered = not line.startswith("- ")
            i, items = take(
                lines, i, lambda x: x.startswith("- ") or bool(re.match(r"^\d+\. ", x))
            )
            items = [re.sub(r"^(- |\d+\. )", "", item) for item in items]
            blocks.append(("liste", ordered, items))
        else:
            i, items = take(
                lines,
                i,
                lambda x: bool(x.strip()) and not x.startswith(("::", "#", "|")),
            )
            blocks.append(("p", " ".join(items)))
    return blocks


def take(lines, i, keep) -> tuple[int, list[str]]:
    items = []
    while i < len(lines) and keep(lines[i]):
        items.append(lines[i])
        i += 1
    return i, items


def directive(blocks, lines, i) -> int:
    name, _, rest = lines[i][2:].partition(" ")
    key, _, caption = rest.partition("|")
    key, caption = key.strip(), caption.strip()
    i += 1
    if name == "tablo":
        i, rows = take(lines, i, lambda x: x.startswith("|"))
        table = None
        if rows:
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            table = (cells[0], [c for c in cells[1:] if not set(c[0]) <= set("-:")])
        blocks.append(("tablo", key, caption, table))
    elif name in ("sekil", "kod"):
        blocks.append((name, key, caption))
    elif name == "not":
        blocks.append(("not", rest.strip()))
    elif name == "liste":
        blocks.append(("veri_liste", key))
    else:
        blocks.append((name,))
    return i


def numbering(blocks) -> dict[tuple[str, str], int]:
    kinds = {"tablo": "T", "sekil": "F", "kod": "K"}
    counters, numbers = {"T": 0, "F": 0, "K": 0}, {}
    for block in blocks:
        kind = kinds.get(block[0])
        if kind:
            counters[kind] += 1
            numbers[(kind, block[1])] = counters[kind]
    return numbers


def fill(text: str, ctx: dict, numbers: dict) -> str:
    def ref(match):
        kind, key = match.group(1), match.group(2)
        if (kind, key) not in numbers:
            sys.exit(f"Tanımsız atıf: {match.group(0)}")
        return f"{SEQUENCES[kind][1]} {numbers[(kind, key)]}"

    text = REF.sub(ref, text)
    try:
        return text.format_map(ctx)
    except KeyError as missing:
        sys.exit(f"Tanımsız yer tutucu: {missing}")


# --- Word -------------------------------------------------------------------


def set_font(style, size: float, bold: bool = False, italic: bool = False) -> None:
    style.font.name = FONT
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = RGBColor(0, 0, 0)
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        fonts.attrib.pop(qn(attr), None)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(attr), FONT)
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "tr-TR")
    style.element.get_or_add_rPr().append(lang)


def setup(doc) -> None:
    section = doc.sections[0]
    section.page_height, section.page_width = Cm(29.7), Cm(21.0)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, side, Cm(2.5))
    normal = doc.styles["Normal"]
    set_font(normal, 11)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)
    for level, size in ((1, 14), (2, 12), (3, 11)):
        style = doc.styles[f"Heading {level}"]
        set_font(style, size, bold=True)
        style.paragraph_format.space_before = Pt(14 if level == 1 else 10)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
    set_font(doc.styles["Caption"], 10, bold=False)
    section.different_first_page_header_footer = True
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(footer, "PAGE", "1")


def add_field(paragraph, instr: str, shown: str) -> None:
    run = paragraph.add_run()
    for kind, text in (
        ("begin", None),
        ("instr", instr),
        ("separate", None),
        ("text", shown),
        ("end", None),
    ):
        if kind == "instr":
            node = OxmlElement("w:instrText")
            node.set(qn("xml:space"), "preserve")
            node.text = f" {text} "
        elif kind == "text":
            node = OxmlElement("w:t")
            node.text = text
        else:
            node = OxmlElement("w:fldChar")
            node.set(qn("w:fldCharType"), kind)
        run._r.append(node)


def inline(paragraph, text: str, size: float | None = None) -> None:
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt((size or 11) - 1.5)
        else:
            run = paragraph.add_run(part)
        if size and not part.startswith("`"):
            run.font.size = Pt(size)


def caption(doc, kind: str, number: int, text: str) -> None:
    seq, label = SEQUENCES[kind]
    paragraph = doc.add_paragraph(style="Caption")
    paragraph.paragraph_format.keep_with_next = kind == "T"
    run = paragraph.add_run(f"{label} ")
    run.bold = True
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), f" SEQ {seq} \\* ARABIC ")
    inner = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rpr.append(OxmlElement("w:b"))
    inner.append(rpr)
    shown = OxmlElement("w:t")
    shown.text = str(number)
    inner.append(shown)
    field.append(inner)
    paragraph._p.append(field)
    paragraph.add_run(f"{':' if kind == 'T' else '.'} ").bold = True
    inline(paragraph, text, 10)


def shade(cell, color: str) -> None:
    props = cell._tc.get_or_add_tcPr()
    fill_ = OxmlElement("w:shd")
    fill_.set(qn("w:val"), "clear")
    fill_.set(qn("w:fill"), color)
    props.append(fill_)


def add_table(doc, header: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    size = 8.5 if len(header) >= 5 else 9.5
    for cell, text in zip(table.rows[0].cells, header):
        cell.paragraphs[0].text = ""
        inline(cell.paragraphs[0], f"**{text}**", size)
        shade(cell, "D9D9D9")
    repeat = OxmlElement("w:tblHeader")
    table.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in rows:
        cells = table.add_row().cells
        for cell, text in zip(cells, row):
            inline(cell.paragraphs[0], str(text), size)
    widths = column_widths(header, rows)
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = width
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.line_spacing = 1.0
    doc.add_paragraph()


def column_widths(header: list[str], rows: list[list[str]]) -> list:
    """Genişlik içeriğin uzunluğuyla orantılıdır, en uzun kelime bölünmez.

    Toplam genişlik 16 cm'dir. Kod yazı tipi daha geniş olduğu için ters tırnaklı
    metin 1,2 kat sayılır.
    """
    floors, weights = [], []
    for i, title in enumerate(header):
        cells = [title] + [str(r[i]) for r in rows if i < len(r)]
        words = [w for cell in cells for w in cell.replace("`", " ` ").split()]
        longest_word = max(
            len(w) * (1.2 if "`" in "".join(cells) else 1) for w in words
        )
        floors.append(longest_word + 2)
        weights.append(min(max(len(cell) for cell in cells), 60))
    unit = 16 / max(sum(weights), 1)
    widths = [max(w * unit, f * 0.24, 1.4) for w, f in zip(weights, floors)]
    scale = 16 / sum(widths)
    return [Cm(width * scale) for width in widths]


def add_note(doc, text: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    cell = table.rows[0].cells[0]
    shade(cell, "FFF2CC")
    inline(cell.paragraphs[0], f"**Yapılmadı.** {text}")
    doc.add_paragraph()


def add_code(doc, lines: list[str]) -> None:
    for line in lines:
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.left_indent = Cm(0.5)
        run = paragraph.add_run(line)
        run.font.name = "Consolas"
        run.font.size = Pt(9)


def add_cover(doc, cover: dict) -> None:
    for _ in range(5):
        doc.add_paragraph()
    for text, size, bold in (
        (cover.get("universite", ""), 13, False),
        (cover.get("ders", "YAZ401 Yazılım Kalite Standartları"), 13, False),
        ("ServisFlow v2", 22, True),
        ("Faz 4 Raporu: Test, Ölçüm ve Devreye Alma", 15, True),
    ):
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(text)
        run.font.size, run.bold = Pt(size), bold
    doc.add_paragraph()
    for member in cover.get("ekip", []):
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.add_run(
            " · ".join(x for x in (member.get("ad"), member.get("no")) if x)
        )
    doc.add_paragraph()
    for key in ("danisman", "tarih"):
        if cover.get(key):
            paragraph = doc.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.add_run(cover[key])
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def add_list_heading(doc, text: str) -> None:
    paragraph = doc.add_paragraph()
    run = paragraph.add_run(text)
    run.bold, run.font.size = True, Pt(14)


def render(blocks, data, ctx, numbers, cover, out: Path, tmp: Path) -> None:
    doc = Document()
    setup(doc)
    for block in blocks:
        kind = block[0]
        if kind == "kapak":
            add_cover(doc, cover)
        elif kind == "icindekiler":
            add_list_heading(doc, "İçindekiler")
            add_field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u', "Güncelleyin.")
        elif kind == "tablolistesi":
            add_list_heading(doc, "Tablolar")
            add_field(doc.add_paragraph(), 'TOC \\h \\z \\c "Tablo"', "Güncelleyin.")
        elif kind == "sekillistesi":
            add_list_heading(doc, "Şekiller")
            add_field(doc.add_paragraph(), 'TOC \\h \\z \\c "Sekil"', "Güncelleyin.")
        elif kind == "sayfa":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        elif kind == "h":
            doc.add_heading(fill(block[2], ctx, numbers), level=min(block[1], 3))
        elif kind == "p":
            paragraph = doc.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            inline(paragraph, fill(block[1], ctx, numbers))
        elif kind == "liste":
            style = "List Number" if block[1] else "List Bullet"
            for item in block[2]:
                inline(doc.add_paragraph(style=style), fill(item, ctx, numbers))
        elif kind == "veri_liste":
            for item in LISTS[block[1]](data):
                inline(doc.add_paragraph(style="List Bullet"), item)
        elif kind == "not":
            add_note(doc, fill(block[1], ctx, numbers))
        elif kind == "tablo":
            _, key, text, table = block
            header, rows = table if table else TABLES[key](data)
            rows = [[fill(c, ctx, numbers) for c in r] for r in rows]
            caption(doc, "T", numbers[("T", key)], fill(text, ctx, numbers))
            add_table(doc, header, rows)
        elif kind == "sekil":
            path = tmp / f"{block[1]}.png"
            FIGURES[block[1]](data, path)
            doc.add_picture(str(path), width=Cm(15))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            caption(doc, "F", numbers[("F", block[1])], fill(block[2], ctx, numbers))
        elif kind == "kod":
            add_code(doc, code_block(data, block[1]))
            caption(doc, "K", numbers[("K", block[1])], fill(block[2], ctx, numbers))
        elif kind == "kaynaklar":
            for item in block[1]:
                paragraph = doc.add_paragraph()
                paragraph.paragraph_format.left_indent = Cm(0.8)
                paragraph.paragraph_format.first_line_indent = Cm(-0.8)
                inline(paragraph, item)
    doc.save(out)


WORD_SCRIPT = """param($docx, $pdf)
$w = New-Object -ComObject Word.Application
$w.Visible = $false
try {
    $d = $w.Documents.Open($docx)
    $d.Fields.Update() | Out-Null
    foreach ($t in $d.TablesOfContents) { $t.Update() }
    foreach ($t in $d.TablesOfFigures) { $t.Update() }
    $d.Save()
    $d.ExportAsFixedFormat($pdf, 17)
    $d.Close()
} finally { $w.Quit() }
"""


def to_pdf(docx: Path, pdf: Path, tmp: Path) -> None:
    """Word ile alanları (içindekiler, numaralar) günceller ve PDF yazar."""
    script = tmp / "pdf.ps1"
    script.write_text(WORD_SCRIPT, encoding="utf-8-sig")
    command = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        str(docx.resolve()),
        str(pdf.resolve()),
    ]
    subprocess.run(command, check=True)  # nosec B603, B607: sabit betik


def main() -> int:
    global OLCUM
    parser = argparse.ArgumentParser(description="Faz 4 raporunu üretir.")
    parser.add_argument("--cikti", type=Path, required=True)
    parser.add_argument("--kapak", type=Path)
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--olcum", type=Path, default=OLCUM)
    args = parser.parse_args()
    OLCUM = args.olcum
    cover = {}
    if args.kapak and args.kapak.exists():
        cover = json.loads(args.kapak.read_text(encoding="utf-8"))
    data = load()
    blocks = parse(TEMPLATE.read_text(encoding="utf-8"))
    numbers = numbering(blocks)
    ctx = context(data)
    args.cikti.mkdir(parents=True, exist_ok=True)
    docx = args.cikti / "Faz4_Raporu.docx"
    with tempfile.TemporaryDirectory() as tmp:
        render(blocks, data, ctx, numbers, cover, docx, Path(tmp))
        print(f"Yazıldı: {docx}")
        if args.pdf:
            pdf = docx.with_suffix(".pdf")
            to_pdf(docx, pdf, Path(tmp))
            print(f"Yazıldı: {pdf}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
