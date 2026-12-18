"""Faz 4 test özeti: arka uç ve ön yüz testlerini çalıştırır, sonucu kayda yazar.

Kullanım: python tools/test_ozeti.py [--cikti K] [--calisma K] [--yeniden-kullan]
Varsayılan çıktı klasörü `docs/v2/faz4/olcum/`. `--calisma` ara dosyaları (JUnit,
kapsama) kalıcı bir klasöre yazar; `--yeniden-kullan` oradaki arka uç sonucunu
yeniden çalıştırmadan okur. Ön yüz testleri başka iş yokken çalıştırılmalıdır;
yük altında 5 saniyelik test süreleri aşılır. Yazılan dosya `testler.json`:
- arka uç: pytest sonucu (dosya grubuna göre), satır ve dal kapsaması (katmana göre)
- ön yüz: Vitest sonucu ve kapsama
- gereksinim izlenebilirliği: gereksinimler belgesindeki BR, FR ve NFR kodlarından
  kaçının en az bir testte etiket olarak geçtiği
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET  # nosec B405: kendi ürettiğimiz JUnit dosyası
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
REQUIREMENTS = ROOT / "docs/v2/faz1/gereksinimler.md"
DEFINED = re.compile(r"^\| \*\*((?:BR|FR|NFR)-\d+)\*\*", re.MULTILINE)
TAGGED = re.compile(r"\b((?:BR|FR|NFR)-\d+)\b")


def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(  # nosec B603: sabit komutlar, kullanıcı girdisi yok
        command, cwd=cwd, capture_output=True, text=True, encoding="utf-8"
    )


def test_group(classname: str) -> str:
    if classname.startswith("tests.architecture"):
        return "mimari kurallar"
    module = classname.split(".")[1] if "." in classname else classname
    return "API" if module.startswith("test_api") else "servis ve birim"


def backend(tmp: Path, reuse: bool) -> dict:
    junit, cov = tmp / "junit.xml", tmp / "cov.json"
    if reuse and junit.exists() and cov.exists():
        return backend_result(junit, cov)
    run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "--cov",
            f"--junitxml={junit}",
            f"--cov-report=json:{cov}",
        ],
        ROOT,
    )
    return backend_result(junit, cov)


def backend_result(junit: Path, cov: Path) -> dict:
    cases = ET.parse(junit).getroot().iter("testcase")  # nosec B314
    groups: Counter = Counter()
    failed = skipped = 0
    for case in cases:
        groups[test_group(case.get("classname", ""))] += 1
        failed += any(child.tag in ("failure", "error") for child in case)
        skipped += any(child.tag == "skipped" for child in case)
    data = json.loads(cov.read_text(encoding="utf-8"))
    return {
        "test": sum(groups.values()),
        "kaldi": failed,
        "atlandi": skipped,
        "gruplar": dict(groups),
        "kapsama": coverage(data),
    }


def coverage(data: dict) -> dict:
    layers: dict[str, list[int]] = {}
    for name, item in data["files"].items():
        layer = Path(name).parts[-2]
        totals = item["summary"]
        sums = layers.setdefault(layer, [0, 0, 0, 0])
        sums[0] += totals["covered_lines"]
        sums[1] += totals["num_statements"]
        sums[2] += totals.get("covered_branches", 0)
        sums[3] += totals.get("num_branches", 0)
    total = data["totals"]
    return {
        "toplam": round(total["percent_covered"], 2),
        "satir": percent(total["covered_lines"], total["num_statements"]),
        "dal": percent(total["covered_branches"], total["num_branches"]),
        "katmanlar": {
            layer: {"satir": percent(s[0], s[1]), "dal": percent(s[2], s[3])}
            for layer, s in sorted(layers.items())
        },
    }


def percent(part: int, whole: int) -> float:
    return round(100 * part / whole, 2) if whole else 0.0


def frontend(tmp: Path) -> dict:
    npx = shutil.which("npx")
    if npx is None:
        sys.exit("npx bulunamadı; ön yüz testleri için Node.js gerekir.")
    result = tmp / "vitest.json"
    run(
        [
            npx,
            "vitest",
            "run",
            "--coverage",
            "--coverage.reporter=json-summary",
            "--coverage.reportOnFailure=true",
            f"--coverage.reportsDirectory={tmp / 'kapsama-on-yuz'}",
            "--reporter=json",
            f"--outputFile={result}",
        ],
        FRONTEND,
    )
    data = json.loads(result.read_text(encoding="utf-8"))
    summary = json.loads((tmp / "kapsama-on-yuz/coverage-summary.json").read_text())
    total = summary["total"]
    return {
        "dosya": data["numTotalTestSuites"] and len(data["testResults"]),
        "test": data["numTotalTests"],
        "kaldi": data["numFailedTests"],
        "kapsama": {
            key: total[key]["pct"] for key in ("lines", "branches", "functions")
        },
    }


def traceability() -> dict:
    defined = DEFINED.findall(REQUIREMENTS.read_text(encoding="utf-8"))
    sources = list((ROOT / "tests").rglob("test_*.py"))
    sources += [p for p in (FRONTEND / "src").rglob("*.test.ts*")]
    tagged = set()
    for path in sources:
        tagged.update(TAGGED.findall(path.read_text(encoding="utf-8")))
    out = {}
    for kind in ("BR", "FR", "NFR"):
        codes = [code for code in defined if code.startswith(kind + "-")]
        missing = [code for code in codes if code not in tagged]
        out[kind] = {
            "tanimli": len(codes),
            "testte": len(codes) - len(missing),
            "testsiz": missing,
        }
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Faz 4 test özeti")
    parser.add_argument("--cikti", type=Path, default=ROOT / "docs/v2/faz4/olcum")
    parser.add_argument("--calisma", type=Path)
    parser.add_argument("--yeniden-kullan", action="store_true")
    args = parser.parse_args()
    out = args.cikti
    out.mkdir(parents=True, exist_ok=True)
    commit = run(["git", "rev-parse", "--short", "HEAD"], ROOT).stdout.strip()
    with tempfile.TemporaryDirectory() as name:
        tmp = args.calisma or Path(name)
        tmp.mkdir(parents=True, exist_ok=True)
        report = {
            "tarih": date.today().isoformat(),
            "commit": commit,
            "arka uç": backend(tmp, args.yeniden_kullan),
            "ön yüz": frontend(tmp),
            "izlenebilirlik": traceability(),
        }
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    (out / "testler.json").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
