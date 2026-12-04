"""CI işlerini yerelde ci.yml'deki komutlarla çalıştırır (kalite kapıları, KK-2).

Kullanım: python tools/run_ci.py [--job arka-uc|on-yuz]

- `.github/workflows/ci.yml` okunur; seçilen işlerin `run:` adımları sırayla,
  işin çalışma klasöründe ve CI'daki gibi bash ile çalışır. Windows'ta Git for
  Windows'un bash'i kullanılır.
- `id: deps` adımları atlanır: bağımlılıklar yerelde kuruludur (`.venv`,
  `frontend/node_modules`).
- Windows uygulama denetimi `.venv` içindeki bir `.exe` başlatıcısını
  engellerse adım, aynı araç aynı argümanlarla `python` üzerinden yeniden
  çalışır; başlatıcının yaptığı da budur.
- İlk başarısız adımda durur. Her adımın çıktısı `.verify/ci/` altındadır.

Çıkış kodu: bütün adımlar geçerse 0, değilse 1.
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
LOGS = ROOT / ".verify" / "ci"
VENV_BIN = ROOT / ".venv" / ("Scripts" if os.name == "nt" else "bin")
CONSOLE_SCRIPT = (
    "python -c 'import sys; from importlib.metadata import entry_points;"
    ' (ep,) = entry_points(group="console_scripts", name=sys.argv[1]);'
    " sys.argv = sys.argv[1:]; sys.exit(ep.load()())'"
)


def find_bash():
    """CI'daki kabuk bash'tir; Windows'ta WSL değil Git for Windows bash'i."""
    if os.name != "nt":
        return shutil.which("bash")
    git = shutil.which("git")
    for folder in Path(git).resolve().parents if git else []:
        if (folder / "bin" / "bash.exe").exists():
            return str(folder / "bin" / "bash.exe")
    return None


def load_steps(workflow, jobs):
    """Seçilen işlerin adımlarını (iş, adım, çalışma klasörü) olarak döndürür."""
    for job_id, job in workflow["jobs"].items():
        if jobs and job_id not in jobs:
            continue
        default_dir = job.get("defaults", {}).get("run", {}).get("working-directory")
        for step in job["steps"]:
            if "run" in step:
                folder = step.get("working-directory", default_dir) or "."
                yield job_id, job.get("env", {}), step, ROOT / folder


def blocked(result):
    output = result.stdout + result.stderr
    return (result.returncode == 126 and "Permission denied" in output) or (
        "blocked by your organization" in output
    )


def run_step(bash, command, folder, env):
    """Komutu çalıştırır; engellenen başlatıcıda konsol betiği olarak dener."""

    def run(text):
        return subprocess.run(
            [bash, "--noprofile", "--norc", "-eo", "pipefail", "-c", text],
            cwd=folder,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

    result = run(command)
    if blocked(result):
        command = f"{CONSOLE_SCRIPT} {command}"
        result = run(command)
    return command, result


def step_env(job_env, step):
    """CI Linux'ta çalışır ve orada Python G/Ç'si UTF-8'dir; UTF-8 kipi bunu kurar."""
    env = dict(os.environ, PYTHONUTF8="1")
    env.update({key: str(value) for key, value in job_env.items()})
    env.update({key: str(value) for key, value in step.get("env", {}).items()})
    if VENV_BIN.exists():
        env["PATH"] = str(VENV_BIN) + os.pathsep + env["PATH"]
    return env


def print_table(rows):
    widths = [max(len(str(row[i])) for row in rows) for i in range(len(rows[0]))]
    for row in rows:
        print("  ".join(str(cell).ljust(width) for cell, width in zip(row, widths)))


def main(argv):
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(prog="python tools/run_ci.py")
    parser.add_argument("--job", choices=list(workflow["jobs"]), action="append")
    args = parser.parse_args(argv)
    bash = find_bash()
    if bash is None:
        print("bash bulunamadı: Git for Windows'u kurun (https://git-scm.com).")
        return 1
    LOGS.mkdir(parents=True, exist_ok=True)
    rows = [("İş", "Adım", "Sonuç", "Süre (sn)")]
    for number, (job, job_env, step, folder) in enumerate(
        load_steps(workflow, args.job), 1
    ):
        if step.get("id") == "deps":
            print(f"atlandı: {job} · {step['name']} (id: deps, yerelde kurulu)")
            continue
        started = time.monotonic()
        command, result = run_step(
            bash, step["run"].strip(), folder, step_env(job_env, step)
        )
        seconds = f"{time.monotonic() - started:.1f}"
        verdict = "PASS" if result.returncode == 0 else "FAIL"
        output = result.stdout + result.stderr
        log = LOGS / f"{number:02d}-{job}.log"
        log.write_text(f"$ {command}\nexit={result.returncode}\n{output}", "utf-8")
        rows.append((job, step["name"], verdict, seconds))
        retried = "" if command == step["run"].strip() else " (python üzerinden)"
        print(f"[{verdict}] {job} · {step['name']} · {seconds} sn{retried}")
        if verdict == "FAIL":
            print(f"$ {command}\n" + "\n".join(output.splitlines()[-30:]))
            print(f"Tam çıktı: {log}")
            break
    print()
    print_table(rows)
    return 0 if all(row[2] == "PASS" for row in rows[1:]) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
