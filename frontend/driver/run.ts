import { execFileSync, spawn } from "node:child_process";
import {
  closeSync,
  existsSync,
  mkdirSync,
  openSync,
  readFileSync,
  writeFileSync,
} from "node:fs";
import { createServer } from "node:net";
import { isAbsolute, join, resolve } from "node:path";

/** Sürücünün bir çalıştırma için tuttuğu tek durum kaydı (instance.json). */
export type Instance = {
  runId: string;
  runDir: string;
  dbPath: string;
  baseUrl: string;
  port: number;
  serverPid: number;
  browserPid?: number;
  cdpPort?: number;
  profileDir: string;
  startedAt: string;
  stoppedAt?: string;
};

export const REPO_ROOT = resolve(import.meta.dirname, "..", "..");
export const VERIFY_DIR = join(REPO_ROOT, ".verify");
const CURRENT_FILE = join(VERIFY_DIR, "current.json");
const RUN_ID = /^[A-Za-z0-9._-]+$/;

export class DriverError extends Error {}

export function newRunId(): string {
  return new Date()
    .toISOString()
    .replace(/[-:]/g, "")
    .replace("T", "-")
    .replace(/\..*$/, "");
}

export function runDirOf(runId: string): string {
  if (!RUN_ID.test(runId)) {
    throw new DriverError(`Geçersiz çalıştırma adı: ${runId}`);
  }
  return join(VERIFY_DIR, runId);
}

export function saveInstance(instance: Instance): void {
  writeFileSync(
    join(instance.runDir, "instance.json"),
    JSON.stringify(instance, null, 2),
  );
  writeFileSync(CURRENT_FILE, JSON.stringify({ runId: instance.runId }));
}

/** `--run` verilmezse son `launch` çalıştırması kullanılır. */
export function loadInstance(runId?: string): Instance {
  const id =
    runId ??
    (existsSync(CURRENT_FILE)
      ? (JSON.parse(readFileSync(CURRENT_FILE, "utf8")) as { runId: string })
          .runId
      : undefined);
  if (!id) {
    throw new DriverError("Çalıştırma yok: önce `launch` çalıştır.");
  }
  const file = join(runDirOf(id), "instance.json");
  if (!existsSync(file)) {
    throw new DriverError(`Çalıştırma bulunamadı: ${id}`);
  }
  return JSON.parse(readFileSync(file, "utf8")) as Instance;
}

export function requireRunning(instance: Instance): void {
  if (instance.stoppedAt) {
    throw new DriverError(
      `Çalıştırma ${instance.stoppedAt} anında durduruldu: yeni bir \`launch\` çalıştır.`,
    );
  }
}

/** `--out` göreliyse çalıştırmanın artifacts/ klasörüne yazılır. */
export function artifactPath(instance: Instance, out: string): string {
  const path = isAbsolute(out) ? out : join(instance.runDir, "artifacts", out);
  mkdirSync(resolve(path, ".."), { recursive: true });
  return path;
}

export function pythonExecutable(): string {
  const venv =
    process.platform === "win32"
      ? join(REPO_ROOT, ".venv", "Scripts", "python.exe")
      : join(REPO_ROOT, ".venv", "bin", "python");
  return existsSync(venv) ? venv : "python";
}

export function freePort(): Promise<number> {
  return new Promise((done, fail) => {
    const server = createServer();
    server.once("error", fail);
    server.listen(0, "127.0.0.1", () => {
      const address = server.address();
      const port = typeof address === "object" && address ? address.port : 0;
      server.close(() => done(port));
    });
  });
}

/** Süreç CLI çağrısından sonra da yaşar; çıktısı günlük dosyasına gider. */
export function spawnDetached(
  command: string,
  args: string[],
  logFile: string,
  env: NodeJS.ProcessEnv = process.env,
): number {
  const log = openSync(logFile, "a");
  const child = spawn(command, args, {
    cwd: REPO_ROOT,
    env,
    detached: true,
    windowsHide: true,
    stdio: ["ignore", log, log],
  });
  child.once("error", () => undefined);
  child.unref();
  closeSync(log);
  if (child.pid === undefined) {
    throw new DriverError(`Süreç başlatılamadı: ${command}`);
  }
  return child.pid;
}

export function isAlive(pid: number): boolean {
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}

/** PID'lerin komut satırları; PID'nin bu çalıştırmaya ait olduğunu göstermek için. */
export function commandLines(pids: number[]): Map<number, string> {
  const alive = pids.filter(isAlive);
  const lines = new Map<number, string>();
  if (alive.length === 0) {
    return lines;
  }
  const output =
    process.platform === "win32"
      ? execFileSync(
          "powershell.exe",
          [
            "-NoProfile",
            "-Command",
            `Get-CimInstance Win32_Process -Filter "${alive.map((pid) => `ProcessId=${pid}`).join(" OR ")}" | ForEach-Object { "$($_.ProcessId)\`t$($_.CommandLine)" }`,
          ],
          { encoding: "utf8" },
        )
      : execFileSync("ps", ["-o", "pid=,args=", "-p", alive.join(",")], {
          encoding: "utf8",
        });
  for (const line of output.split(/\r?\n/)) {
    const match = /^\s*(\d+)\s+(.*)$/.exec(line);
    if (match?.[1] && match[2] !== undefined) {
      lines.set(Number(match[1]), match[2]);
    }
  }
  return lines;
}

/** Yalnız kaydedilen PID'yi ve alt süreçlerini durdurur; süreç adına bakmaz. */
export function killTree(pid: number): void {
  if (!isAlive(pid)) {
    return;
  }
  if (process.platform === "win32") {
    execFileSync("taskkill", ["/PID", String(pid), "/T", "/F"], {
      stdio: "ignore",
    });
  } else {
    process.kill(-pid, "SIGTERM");
  }
}

export async function waitUntil(
  what: string,
  check: () => Promise<boolean>,
  timeoutMs: number,
): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (await check()) {
      return;
    }
    await new Promise((done) => setTimeout(done, 250));
  }
  throw new DriverError(`${timeoutMs / 1000} sn içinde hazır olmadı: ${what}`);
}
