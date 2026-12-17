"""McCabe ölçümü (Faz 4): fonksiyon başına çevrimsel karmaşıklık.

Arka uç `src/servisflow` radon ile, ön yüz `frontend/src` ESLint'in `complexity`
kuralıyla ölçülür. CI'daki eşikler aynı araçlarla zorlanır (xenon ve ESLint, ≤ 10).
Test dosyaları, test yardımcıları ve üretilmiş tür dosyası ölçülmez.

Kullanım: python tools/mccabe.py [çıktı klasörü]
Varsayılan klasör `docs/v2/faz4/olcum/`. Yazılan dosyalar:
- `mccabe-fonksiyonlar.csv`: her fonksiyonun karmaşıklığı ve radon derecesi
- `mccabe-moduller.csv`: dosya başına sayı, ortalama, en yüksek ve satır (SLOC)
- `mccabe-ozet.json`: katman başına özet, commit ve araç sürümleri
"""

import csv
import json
import re
import shutil
import statistics
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from radon.complexity import cc_rank, cc_visit
from radon.raw import analyze

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "src" / "servisflow"
FRONTEND = ROOT / "frontend"
RANKS = "ABCDEF"
ESLINT_MESSAGE = re.compile(r"^(.*?) has a complexity of (\d+)")
SKIPPED_FRONTEND = re.compile(r"(\.test\.tsx?$|^src/test/|\.d\.ts$)")


def backend_layer(path: Path) -> str:
    parts = path.relative_to(BACKEND).parts
    return f"arka uç/{parts[0]}" if len(parts) > 1 else "arka uç/diğer"


def frontend_layer(rel: str) -> str:
    parts = rel.split("/")
    return f"ön yüz/{parts[1]}" if len(parts) > 2 else "ön yüz/diğer"


def class_inclusive_average() -> float:
    """CI raporundaki `radon cc -a` ortalaması: sınıflar da blok sayılır."""
    values = []
    for path in sorted(BACKEND.rglob("*.py")):
        for block in cc_visit(path.read_text(encoding="utf-8")):
            values.append(block.complexity)
            values += [method.complexity for method in getattr(block, "methods", [])]
    return round(statistics.mean(values), 2)


def backend_rows() -> tuple[list[dict], dict[str, int]]:
    """Fonksiyon ve metotlar; sınıf derecesi bir toplam olduğu için alınmaz."""
    rows, sloc = [], {}
    for path in sorted(BACKEND.rglob("*.py")):
        code = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT).as_posix()
        sloc[rel] = analyze(code).sloc
        for block in cc_visit(code):
            items = getattr(block, "methods", None)
            for item in items if items is not None else [block]:
                name = f"{block.name}.{item.name}" if items is not None else item.name
                rows.append(
                    row(backend_layer(path), rel, name, item.lineno, item.complexity)
                )
    return rows, sloc


def row(layer: str, rel: str, name: str, line: int, complexity: int) -> dict:
    return {
        "katman": layer,
        "dosya": rel,
        "fonksiyon": name,
        "satir": line,
        "karmasiklik": complexity,
        "derece": cc_rank(complexity),
    }


def eslint_results() -> list[dict]:
    npx = shutil.which("npx")
    if npx is None:
        sys.exit("npx bulunamadı; ön yüz ölçümü için Node.js gerekir.")
    command = [npx, "eslint", "-f", "json", "--rule", "complexity: [warn, 0]", "src"]
    result = subprocess.run(  # nosec B603: sabit komut, kullanıcı girdisi yok
        command, cwd=FRONTEND, capture_output=True, text=True, encoding="utf-8"
    )
    return json.loads(result.stdout)


def eslint_name(label: str) -> str:
    """ "Async function 'request'" iletisinden fonksiyon adını alır."""
    quoted = re.search(r"'([^']+)'", label)
    return quoted.group(1) if quoted else "(adsız ok fonksiyonu)"


def frontend_rows() -> tuple[list[dict], dict[str, int]]:
    rows, sloc = [], {}
    for result in eslint_results():
        rel = Path(result["filePath"]).relative_to(FRONTEND).as_posix()
        if SKIPPED_FRONTEND.search(rel):
            continue
        source = (FRONTEND / rel).read_text(encoding="utf-8").splitlines()
        sloc[f"frontend/{rel}"] = sum(1 for line in source if line.strip())
        for message in result["messages"]:
            found = ESLINT_MESSAGE.match(message.get("message", ""))
            if message.get("ruleId") != "complexity" or not found:
                continue
            layer, name = frontend_layer(rel), eslint_name(found.group(1))
            line = message["line"]
            rows.append(row(layer, f"frontend/{rel}", name, line, int(found.group(2))))
    return rows, sloc


def module_rows(rows: list[dict], sloc: dict[str, int]) -> list[dict]:
    by_file: dict[str, list[dict]] = {}
    for item in rows:
        by_file.setdefault(item["dosya"], []).append(item)
    out = []
    for rel, items in sorted(by_file.items()):
        values = [item["karmasiklik"] for item in items]
        ranks = Counter(item["derece"] for item in items)
        out.append(
            {
                "katman": items[0]["katman"],
                "dosya": rel,
                "fonksiyon_sayisi": len(values),
                "ortalama": round(statistics.mean(values), 2),
                "en_yuksek": max(values),
                "sloc": sloc.get(rel, 0),
                **{rank: ranks.get(rank, 0) for rank in RANKS},
            }
        )
    return out


def summary(rows: list[dict]) -> dict:
    values = sorted(item["karmasiklik"] for item in rows)
    ranks = Counter(item["derece"] for item in rows)
    return {
        "fonksiyon": len(values),
        "dosya": len({item["dosya"] for item in rows}),
        "ortalama": round(statistics.mean(values), 2),
        "ortanca": statistics.median(values),
        "en_yuksek": values[-1],
        "esik_ustu": sum(1 for value in values if value > 10),
        "dereceler": {rank: ranks.get(rank, 0) for rank in RANKS},
    }


def tool_versions() -> dict:
    import radon

    npx = shutil.which("npx") or "npx"
    eslint = subprocess.run(  # nosec B603: sabit komut
        [npx, "eslint", "--version"], cwd=FRONTEND, capture_output=True, text=True
    ).stdout.strip()
    commit = subprocess.run(  # nosec B603, B607: sabit git komutu
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    ).stdout.strip()
    return {"radon": radon.__version__, "eslint": eslint, "commit": commit}


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/v2/faz4/olcum"
    out.mkdir(parents=True, exist_ok=True)
    back, back_sloc = backend_rows()
    front, front_sloc = frontend_rows()
    rows = back + front
    layers = sorted({item["katman"] for item in rows})
    report = {
        "tarih": date.today().isoformat(),
        **tool_versions(),
        "arka uç": summary(back),
        "sinif_dahil_ortalama": class_inclusive_average(),
        "ön yüz": summary(front),
        "katmanlar": {
            layer: summary([i for i in rows if i["katman"] == layer])
            for layer in layers
        },
    }
    write_csv(out / "mccabe-fonksiyonlar.csv", rows)
    write_csv(out / "mccabe-moduller.csv", module_rows(rows, back_sloc | front_sloc))
    (out / "mccabe-ozet.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({k: report[k] for k in ("arka uç", "ön yüz")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
