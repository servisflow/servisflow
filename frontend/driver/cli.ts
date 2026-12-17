/**
 * ServisFlow sürücüsü: uygulamayı başlatır, kullanıcı gibi sürer, kanıt toplar
 * (doğrulama çerçevesi 3.4, A1). Kullanım: frontend/ içinde
 * `npm run driver -- <komut> [seçenekler]`. Her komut tek satır JSON yazar;
 * başarısız komutun çıkış kodu 1'dir.
 */
import { join, resolve } from "node:path";
import { parseArgs } from "node:util";
import type { Page } from "playwright";
import {
  createManager,
  doctorChecks,
  querySelect,
  startServer,
  stopRun,
} from "./app.ts";
import * as browser from "./browser.ts";
import {
  DriverError,
  REPO_ROOT,
  loadInstance,
  newRunId,
  requireRunning,
  saveInstance,
  type Instance,
} from "./run.ts";

const OPTIONS = {
  run: { type: "string" },
  port: { type: "string" },
  dist: { type: "string" },
  username: { type: "string" },
  "full-name": { type: "string" },
  password: { type: "string" },
  label: { type: "string" },
  value: { type: "string" },
  role: { type: "string" },
  name: { type: "string" },
  out: { type: "string" },
  width: { type: "string" },
  sql: { type: "string" },
  timeout: { type: "string" },
  key: { type: "string" },
  file: { type: "string", multiple: true },
} as const;

type Option = Exclude<keyof typeof OPTIONS, "file">;
type Values = Partial<Record<Option, string>> & { file?: string[] };
type Result = { ok?: boolean } & Record<string, unknown>;
type Command = (values: Values, args: string[]) => Promise<Result>;

function need(values: Values, option: Option): string {
  const value = values[option];
  if (value === undefined) {
    throw new DriverError(`--${option} gerekli.`);
  }
  return value;
}

function running(values: Values): Instance {
  const instance = loadInstance(values.run);
  requireRunning(instance);
  return instance;
}

function onPage<T extends Result>(
  values: Values,
  work: (page: Page, instance: Instance) => Promise<T>,
): Promise<T> {
  const instance = running(values);
  const timeout = Number(values.timeout ?? 10_000);
  return browser.withPage(instance, (page) => work(page, instance), timeout);
}

/** Git Bash `/giris` gibi bağımsız değişkenleri Windows yoluna çevirir. */
function appPath(path: string | undefined): string {
  if (!path) {
    throw new DriverError("Yol gerekli: open /giris");
  }
  if (/^[A-Za-z]:[\\/]/.test(path)) {
    throw new DriverError(
      `Yol Windows yoluna çevrilmiş (${path}). Git Bash'te MSYS_NO_PATHCONV=1 ile çalıştır.`,
    );
  }
  return path;
}

const COMMANDS: Record<string, Command> = {
  launch: async (values) => {
    const dist = resolve(values.dist ?? join(REPO_ROOT, "frontend", "dist"));
    const port = values.port === undefined ? undefined : Number(values.port);
    const server = await startServer(values.run ?? newRunId(), dist, port);
    const instance = await browser
      .startBrowser(server)
      .catch(async (error: unknown) => {
        await stopRun(server);
        throw error;
      });
    saveInstance(instance);
    return {
      runId: instance.runId,
      baseUrl: instance.baseUrl,
      serverPid: instance.serverPid,
      browserPid: instance.browserPid,
      db: instance.dbPath,
      artifacts: join(instance.runDir, "artifacts"),
    };
  },
  doctor: async (values) => {
    const instance = running(values);
    const checks = await doctorChecks(instance);
    const failed = checks.filter((check) => !check.ok).map((it) => it.name);
    return {
      ok: failed.length === 0,
      runId: instance.runId,
      checks,
      ...(failed.length > 0 ? { error: `Kalan denetim: ${failed}` } : {}),
    };
  },
  manager: async (values) => ({
    username: need(values, "username"),
    output: createManager(
      running(values),
      need(values, "username"),
      need(values, "full-name"),
      need(values, "password"),
    ),
  }),
  open: (values, args) =>
    onPage(values, (page, instance) =>
      browser.open(page, instance, appPath(args[0])),
    ),
  fill: (values) =>
    onPage(values, (page) =>
      browser.fill(page, need(values, "label"), need(values, "value")),
    ),
  upload: (values) => {
    const files = (values.file ?? []).map((file) => resolve(file));
    if (files.length === 0) {
      throw new DriverError("--file gerekli (birden çok dosya için tekrarla).");
    }
    return onPage(values, (page) =>
      browser.upload(page, need(values, "label"), files),
    );
  },
  select: (values) =>
    onPage(values, (page) =>
      browser.select(page, need(values, "label"), need(values, "value")),
    ),
  click: (values) =>
    onPage(values, (page) =>
      browser.click(page, need(values, "role"), need(values, "name")),
    ),
  draw: (values) =>
    onPage(values, (page) =>
      browser.draw(page, need(values, "role"), need(values, "name")),
    ),
  press: (values) =>
    onPage(values, (page) => browser.press(page, need(values, "key"))),
  "wait-for": (values) =>
    onPage(values, (page) =>
      browser.waitFor(page, need(values, "role"), need(values, "name")),
    ),
  text: (values) =>
    onPage(values, (page) =>
      browser.text(page, need(values, "role"), values.name),
    ),
  snapshot: (values) =>
    onPage(values, (page, instance) =>
      browser.snapshot(page, instance, values.out ?? "snapshot.aria.yml"),
    ),
  screenshot: (values) =>
    onPage(values, (page, instance) =>
      browser.screenshot(
        page,
        instance,
        values.out ?? "screenshot.png",
        values.width === undefined ? undefined : Number(values.width),
      ),
    ),
  audit: (values) =>
    onPage(values, (page, instance) => {
      const width = Number(values.width ?? 360);
      const out = values.out ?? `audit-${width}.json`;
      return browser.audit(page, instance, width, out);
    }),
  db: async (values) => ({
    rows: querySelect(loadInstance(values.run), need(values, "sql")),
  }),
  stop: async (values) => {
    const instance = loadInstance(values.run);
    if (instance.stoppedAt) {
      return { runId: instance.runId, stoppedAt: instance.stoppedAt };
    }
    return { runId: instance.runId, ...(await stopRun(instance)) };
  },
};

async function main(argv: string[]): Promise<number> {
  const { values, positionals } = parseArgs({
    args: argv,
    options: OPTIONS,
    allowPositionals: true,
  });
  const [command, ...args] = positionals;
  const run = command === undefined ? undefined : COMMANDS[command];
  if (!run) {
    throw new DriverError(`Komutlar: ${Object.keys(COMMANDS).join(", ")}`);
  }
  const { ok = true, ...rest } = await run(values, args);
  console.log(JSON.stringify({ ok, command, ...rest }));
  return ok ? 0 : 1;
}

main(process.argv.slice(2)).then(
  (code) => {
    process.exitCode = code;
  },
  (error: unknown) => {
    const message = error instanceof Error ? error.message : String(error);
    console.log(
      JSON.stringify({ ok: false, command: process.argv[2], error: message }),
    );
    process.exitCode = 1;
  },
);
