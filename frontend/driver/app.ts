import { spawnSync } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import {
  DriverError,
  REPO_ROOT,
  commandLines,
  freePort,
  isAlive,
  killTree,
  pythonExecutable,
  runDirOf,
  saveInstance,
  spawnDetached,
  waitUntil,
  type Instance,
} from "./run.ts";

const SERVER_MODULE = "servisflow.main:create_app";
const SELECT_ONLY = /^\s*select\b[^;]*;?\s*$/is;

function appEnv(dbPath: string, dist?: string): NodeJS.ProcessEnv {
  return {
    ...process.env,
    SERVISFLOW_DB_URL: `sqlite:///${dbPath.replace(/\\/g, "/")}`,
    ...(dist ? { SERVISFLOW_FRONTEND_DIST: dist } : {}),
    PYTHONPATH: join(REPO_ROOT, "src"),
    PYTHONIOENCODING: "utf-8",
  };
}

async function probe(url: string): Promise<Response | undefined> {
  try {
    return await fetch(url, { redirect: "manual" });
  } catch {
    return undefined;
  }
}

/** Hazır: ön yüz kökü gelir ve oturumsuz `me` 401 ile `{message}` döner. */
async function appReady(baseUrl: string): Promise<boolean> {
  const home = await probe(`${baseUrl}/`);
  if (!home?.ok || !(await home.text()).includes('<div id="root">')) {
    return false;
  }
  const me = await probe(`${baseUrl}/api/auth/me`);
  if (me?.status !== 401) {
    return false;
  }
  const body = (await me.json()) as { message?: unknown };
  return typeof body.message === "string";
}

function logTail(file: string): string {
  return existsSync(file)
    ? readFileSync(file, "utf8").trim().split(/\r?\n/).slice(-5).join(" | ")
    : "";
}

/** Boş SQLite dosyasıyla sunucuyu başlatır; veritabanını uygulama kurar (ADR-014). */
export async function startServer(
  runId: string,
  dist: string,
  requestedPort?: number,
): Promise<Instance> {
  if (!existsSync(join(dist, "index.html"))) {
    throw new DriverError(
      `${join(dist, "index.html")} yok: önce frontend/ içinde \`npm run build\` çalıştır.`,
    );
  }
  const runDir = runDirOf(runId);
  if (existsSync(runDir)) {
    throw new DriverError(`Çalıştırma klasörü zaten var: ${runDir}`);
  }
  for (const dir of ["artifacts", "logs"]) {
    mkdirSync(join(runDir, dir), { recursive: true });
  }
  const dbPath = join(runDir, "servisflow.db");
  writeFileSync(dbPath, "", { flag: "wx" });
  const port = requestedPort ?? (await freePort());
  const baseUrl = `http://127.0.0.1:${port}`;
  const logFile = join(runDir, "logs", "server.log");
  const serverPid = spawnDetached(
    pythonExecutable(),
    [
      "-m",
      "uvicorn",
      SERVER_MODULE,
      "--factory",
      "--host",
      "127.0.0.1",
      "--port",
      String(port),
    ],
    logFile,
    appEnv(dbPath, dist),
  );
  const instance: Instance = {
    runId,
    runDir,
    dbPath,
    baseUrl,
    port,
    serverPid,
    profileDir: join(runDir, "profile"),
    startedAt: new Date().toISOString(),
  };
  saveInstance(instance);
  try {
    await waitUntil(
      `${baseUrl} (günlük: ${logFile})`,
      async () => {
        if (!isAlive(serverPid)) {
          throw new DriverError(`Sunucu kapandı: ${logTail(logFile)}`);
        }
        return appReady(baseUrl);
      },
      30_000,
    );
  } catch (error) {
    killTree(serverPid);
    saveInstance({ ...instance, stoppedAt: new Date().toISOString() });
    throw error;
  }
  return instance;
}

export function createManager(
  instance: Instance,
  username: string,
  fullName: string,
  password: string,
): string {
  const result = spawnSync(
    pythonExecutable(),
    [
      "-m",
      "servisflow.create_manager",
      "--full-name",
      fullName,
      "--username",
      username,
    ],
    {
      cwd: REPO_ROOT,
      env: appEnv(instance.dbPath),
      input: `${password}\n${password}\n`,
      encoding: "utf8",
    },
  );
  const output = `${result.stdout}${result.stderr}`.trim();
  if (result.status !== 0) {
    throw new DriverError(
      output || `create_manager çıkış kodu ${result.status}`,
    );
  }
  return output;
}

/** Çalıştırmanın veritabanını salt okunur açar; yalnız tek bir SELECT kabul edilir. */
export function querySelect(
  instance: Instance,
  sql: string,
): Record<string, unknown>[] {
  if (!SELECT_ONLY.test(sql)) {
    throw new DriverError("Yalnız tek bir SELECT sorgusu çalıştırılır.");
  }
  const db = new DatabaseSync(instance.dbPath, { readOnly: true });
  try {
    return db.prepare(sql).all() as Record<string, unknown>[];
  } finally {
    db.close();
  }
}

/** Bu çalıştırmanın süreçlerini durdurur, profili siler; artifacts/ kalır. */
export async function stopRun(instance: Instance) {
  const owned = ownedPids(instance);
  const pids = [owned.browser, owned.server].filter(
    (pid): pid is number => pid !== undefined,
  );
  pids.forEach(killTree);
  await waitUntil(
    `PID ${pids.join(", ")} durması`,
    async () => !pids.some(isAlive),
    10_000,
  );
  rmSync(instance.profileDir, {
    recursive: true,
    force: true,
    maxRetries: 5,
    retryDelay: 200,
  });
  saveInstance({ ...instance, stoppedAt: new Date().toISOString() });
  const artifacts = join(instance.runDir, "artifacts");
  return { stopped: pids, artifacts, files: readdirSync(artifacts) };
}

type Check = { name: string; ok: boolean; detail: string };

async function headerCheck(baseUrl: string): Promise<Check> {
  const response = await probe(`${baseUrl}/`);
  const csp = response?.headers.get("content-security-policy") ?? "";
  const nosniff = response?.headers.get("x-content-type-options") ?? "";
  return {
    name: "headers",
    ok: csp.includes("default-src 'self'") && nosniff === "nosniff",
    detail: `CSP: ${csp ? "var" : "yok"}, X-Content-Type-Options: ${nosniff || "yok"}`,
  };
}

function schemaCheck(instance: Instance): Check {
  try {
    const rows = querySelect(instance, "SELECT version FROM schema_version");
    return {
      name: "schema-version",
      ok: rows.length === 1,
      detail: `schema_version: ${JSON.stringify(rows)}`,
    };
  } catch (error) {
    return { name: "schema-version", ok: false, detail: String(error) };
  }
}

/**
 * Kayıtlı PID'lerden hâlâ bu çalıştırmaya ait olanlar. PID yeniden kullanılmış
 * olabilir; komut satırı bu çalıştırmanın portunu ya da profilini taşımalıdır.
 */
export function ownedPids(instance: Instance): {
  server?: number;
  browser?: number;
} {
  const browserPid = instance.browserPid ?? 0;
  const lines = commandLines([instance.serverPid, browserPid].filter(Boolean));
  const server = lines.get(instance.serverPid) ?? "";
  const browser = lines.get(browserPid) ?? "";
  return {
    ...(server.includes(SERVER_MODULE) &&
    server.includes(`--port ${instance.port}`)
      ? { server: instance.serverPid }
      : {}),
    ...(browser.includes(instance.profileDir) ? { browser: browserPid } : {}),
  };
}

/** Salt okunur sağlık denetimi: bu çalıştırmanın süreçleri, başlıklar, şema, CDP. */
export async function doctorChecks(instance: Instance): Promise<Check[]> {
  const owned = ownedPids(instance);
  const home = await probe(`${instance.baseUrl}/`);
  const cdp = await probe(`http://127.0.0.1:${instance.cdpPort}/json/version`);
  return [
    {
      name: "server-pid",
      ok: owned.server !== undefined,
      detail: `PID ${instance.serverPid} ${owned.server ? "bu çalıştırmanın sunucusu" : "çalışmıyor ya da başka bir süreç"}`,
    },
    {
      name: "port",
      ok: home?.status === 200,
      detail: `GET ${instance.baseUrl}/ -> ${home?.status ?? "yanıt yok"}`,
    },
    await headerCheck(instance.baseUrl),
    schemaCheck(instance),
    {
      name: "browser-pid",
      ok: owned.browser !== undefined,
      detail: `PID ${instance.browserPid} ${owned.browser ? "bu çalıştırmanın tarayıcısı" : "çalışmıyor ya da başka bir süreç"}`,
    },
    {
      name: "cdp",
      ok: cdp?.ok === true,
      detail: `CDP ${instance.cdpPort} -> ${cdp?.status ?? "yanıt yok"}`,
    },
  ];
}
