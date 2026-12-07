"""Belge tutarlılık denetimi (KK-1 belge kapısının otomatik kısmı).

Bir belge klasöründeki Markdown dosyalarını denetler:

- Göreli bağlantının hedefi var mı? Bölüm çapası (#...) hedef belgede var mı?
- Değişiklik geçmişi dışında test senaryosu (TC-NN) atfı kaldı mı?
- Durum satırındaki sürüm, değişiklik geçmişinin son satırıyla aynı mı?
- README'deki belge tablosunda yazan sürüm, belgenin durum satırıyla aynı mı?
  Durum satırı olan her faz belgesi (`faz*/`) tabloda bağlantıyla geçiyor mu?
- Atıf yapılan karar tablosu (KT-N), değişmez (D1-D9) ve bulgu (B1-B99)
  kodları tanımlı mı?

Kullanım: python tools/check_docs.py docs/v2
Sorun yoksa çıkış kodu 0, varsa 1.
"""

import os
import re
import sys
from pathlib import Path

STATUS = re.compile(r"\*\*Durum:\*\* (v\d+\.\d+)")
HISTORY_ROW = re.compile(r"^\| (v\d+\.\d+) \|", re.MULTILINE)
LINK = re.compile(r"\]\(([^)\s]+)\)")
CODE_BLOCK = re.compile(r"```.*?```", re.DOTALL)
TC_REF = re.compile(r"\bTC-\d")
README_ROW = re.compile(r"\| \[[^\]]+\]\(([^)]+)\) \|[^\n]*\| (v\d+\.\d+)[^|]*\|")
CODE_REF = re.compile(r"\b(KT-\d|D[1-9]|B\d{1,2})\b")
CODE_DEF = re.compile(r"\*\*(KT-\d) ·|\| (D[1-9])\. |\| (B\d{1,2}) \|")


def slug(heading):
    """Başlığın GitHub'daki çapa adını döndürür."""
    text = re.sub(r"^#+\s*", "", heading).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def show(path):
    """Yolu çalışma klasörüne göre kısa yazar."""
    return os.path.relpath(path)


def load(root):
    """Klasördeki her Markdown belgesini {yol: metin} olarak okur."""
    return {
        path.resolve(): path.read_text(encoding="utf-8")
        for path in sorted(root.rglob("*.md"))
    }


def anchors_of(text):
    """Belgedeki başlıkların çapa adlarını döndürür."""
    body = CODE_BLOCK.sub("", text)
    return {slug(line) for line in body.splitlines() if line.startswith("#")}


def check_links(path, text, anchors):
    """Göreli bağlantıları ve bölüm çapalarını denetler."""
    errors = []
    for match in LINK.finditer(CODE_BLOCK.sub("", text)):
        target = match.group(1)
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        file_part, _, anchor = target.partition("#")
        full = (path.parent / file_part).resolve() if file_part else path
        if not full.exists():
            errors.append(f"Kırık bağlantı: {show(path)} -> {target}")
        elif anchor and full.suffix == ".md" and anchor not in anchors.get(full, ()):
            errors.append(f"Kırık bölüm çapası: {show(path)} -> {target}")
    return errors


def check_tc(path, text):
    """Değişiklik geçmişi dışında kalan TC atıflarını bulur."""
    errors = []
    for number, line in enumerate(text.splitlines(), 1):
        if TC_REF.search(line) and not HISTORY_ROW.match(line):
            errors.append(f"TC atfı kaldı: {show(path)}:{number}")
    return errors


def check_version(path, text):
    """Durum satırı ile değişiklik geçmişinin son sürümünü karşılaştırır."""
    status = STATUS.search(text)
    history = HISTORY_ROW.findall(text)
    if status and history and status.group(1) != history[-1]:
        return [
            f"Sürüm uyumsuz: {show(path)} durum {status.group(1)}, "
            f"geçmiş {history[-1]}"
        ]
    return []


def is_phase_doc(root, path, text):
    """`faz*/` klasöründe, durum satırı olan belge."""
    return (
        path.parent.parent == root.resolve()
        and path.parent.name.startswith("faz")
        and STATUS.search(text) is not None
    )


def check_readme(root, docs):
    """README'deki belge tablosunun sürümlerini belgelerle karşılaştırır.

    Bağlantısı silinen satır sürüm denetiminden kaçar; bu yüzden her faz
    belgesinin tabloda bağlantıyla geçtiği de denetlenir.
    """
    readme = (root / "README.md").resolve()
    rows = list(README_ROW.finditer(docs.get(readme, "")))
    listed = {(root / match.group(1)).resolve() for match in rows}
    errors = [
        f"README'de yok: {show(path)} faz belgesi tabloda bağlantıyla geçmiyor"
        for path, text in docs.items()
        if is_phase_doc(root, path, text) and path not in listed
    ]
    for match in rows:
        target = (root / match.group(1)).resolve()
        status = STATUS.search(docs.get(target, ""))
        if status and status.group(1) != match.group(2):
            errors.append(
                f"README sürümü: {match.group(1)} README'de {match.group(2)}, "
                f"belgede {status.group(1)}"
            )
    return errors


def check_codes(docs):
    """Atıf yapılan KT, D ve B kodlarının tanımlı olduğunu denetler."""
    text = "\n".join(docs.values())
    defined = {code for groups in CODE_DEF.findall(text) for code in groups if code}
    used = set(CODE_REF.findall(text))
    return [f"Tanımsız kod: {code}" for code in sorted(used - defined)]


def main(argv):
    root = Path(argv[1] if len(argv) > 1 else "docs/v2")
    if not root.is_dir():
        print(f"Klasör yok: {root}")
        return 1
    docs = load(root)
    anchors = {path: anchors_of(text) for path, text in docs.items()}
    errors = []
    for path, text in docs.items():
        errors += check_links(path, text, anchors)
        errors += check_tc(path, text)
        errors += check_version(path, text)
    errors += check_readme(root, docs)
    errors += check_codes(docs)
    print("\n".join(errors) if errors else "Sorun yok")
    print(f"{len(docs)} belge denetlendi")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
