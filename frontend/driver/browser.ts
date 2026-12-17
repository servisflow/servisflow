import AxeBuilder from "@axe-core/playwright";
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { chromium, type Browser, type Page } from "playwright";
import {
  DriverError,
  artifactPath,
  freePort,
  spawnDetached,
  waitUntil,
  type Instance,
} from "./run.ts";

type Role = Parameters<Page["getByRole"]>[0];

const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const WINDOW = { width: 1280, height: 800 };

/** Başsız Chromium'u ayrı süreç olarak başlatır; sonraki komutlar CDP ile bağlanır. */
export async function startBrowser(instance: Instance): Promise<Instance> {
  const cdpPort = await freePort();
  const browserPid = spawnDetached(
    chromium.executablePath(),
    [
      "--headless=new",
      `--remote-debugging-port=${cdpPort}`,
      `--user-data-dir=${instance.profileDir}`,
      `--window-size=${WINDOW.width},${WINDOW.height}`,
      "--no-first-run",
      "--no-default-browser-check",
      "about:blank",
    ],
    join(instance.runDir, "logs", "browser.log"),
  );
  await waitUntil(
    `CDP ${cdpPort}`,
    async () => {
      try {
        return (await fetch(`http://127.0.0.1:${cdpPort}/json/version`)).ok;
      } catch {
        return false;
      }
    },
    20_000,
  );
  return { ...instance, browserPid, cdpPort };
}

/** Çalışan tarayıcıya bağlanır, açık sekmede işi yapar, bağlantıyı bırakır. */
export async function withPage<T>(
  instance: Instance,
  work: (page: Page) => Promise<T>,
  timeoutMs = 10_000,
): Promise<T> {
  if (!instance.cdpPort) {
    throw new DriverError("Bu çalıştırmada tarayıcı yok.");
  }
  let browser: Browser;
  try {
    browser = await chromium.connectOverCDP(
      `http://127.0.0.1:${instance.cdpPort}`,
    );
  } catch (error) {
    throw new DriverError(
      `Tarayıcıya bağlanılamadı (doctor çalıştır): ${error}`,
    );
  }
  try {
    const context = browser.contexts()[0] ?? (await browser.newContext());
    const page = context.pages()[0] ?? (await context.newPage());
    page.setDefaultTimeout(timeoutMs);
    return await work(page);
  } finally {
    await browser.close();
  }
}

export async function open(page: Page, instance: Instance, path: string) {
  await page.goto(new URL(path, instance.baseUrl).href, {
    waitUntil: "networkidle",
  });
  return { url: page.url() };
}

export async function fill(page: Page, label: string, value: string) {
  await page.getByLabel(label, { exact: true }).fill(value);
  return { label, url: page.url() };
}

/**
 * Etiketi verilen dosya alanına dosyaları koyar; kullanıcının dosya seçmesiyle
 * aynı `change` olayı oluşur. Tablette kamera açan alan da böyle doldurulur.
 */
export async function upload(page: Page, label: string, files: string[]) {
  await page.getByLabel(label, { exact: true }).setInputFiles(files);
  return { label, files, url: page.url() };
}

/** Etiketi verilen seçim kutusunda görünen adı `option` olan seçeneği seçer. */
export async function select(page: Page, label: string, option: string) {
  await page.getByLabel(label, { exact: true }).selectOption({ label: option });
  return { label, option, url: page.url() };
}

export async function click(page: Page, role: string, name: string) {
  await page.getByRole(role as Role, { name, exact: true }).click();
  return { role, name, url: page.url() };
}

/**
 * Öğenin üzerinde fareyle dalgalı bir çizgi çizer (ör. imza alanı, FR-19).
 * Çizgi öğenin soldan sağa ortasından geçer; işaretçi olayları gerçek
 * fareyle aynıdır.
 */
export async function draw(page: Page, role: string, name: string) {
  const target = page.getByRole(role as Role, { name, exact: true });
  await target.scrollIntoViewIfNeeded();
  const box = await target.boundingBox();
  if (box === null) {
    throw new Error(`Öğe görünmüyor: ${role} "${name}"`);
  }
  const steps = 12;
  await page.mouse.move(box.x + box.width * 0.1, box.y + box.height / 2);
  await page.mouse.down();
  for (let i = 1; i <= steps; i += 1) {
    const x = box.x + box.width * (0.1 + (0.8 * i) / steps);
    const y = box.y + box.height * (i % 2 === 0 ? 0.35 : 0.65);
    await page.mouse.move(x, y, { steps: 4 });
  }
  await page.mouse.up();
  return { role, name, url: page.url() };
}

/** Klavye tuşu ya da kısayolu basar: `Enter`, `Escape`, `Control+K`. */
export async function press(page: Page, key: string) {
  await page.keyboard.press(key);
  return { key, url: page.url() };
}

export async function waitFor(page: Page, role: string, name: string) {
  await page.getByRole(role as Role, { name, exact: true }).waitFor();
  return { role, name, url: page.url() };
}

export async function text(page: Page, role: string, name?: string) {
  const all =
    name === undefined
      ? page.getByRole(role as Role)
      : page.getByRole(role as Role, { name, exact: true });
  await all.first().waitFor();
  return { role, texts: await all.allInnerTexts(), url: page.url() };
}

export async function snapshot(page: Page, instance: Instance, out: string) {
  const path = artifactPath(instance, out);
  writeFileSync(path, `${await page.locator("body").ariaSnapshot()}\n`);
  return { path, url: page.url() };
}

/**
 * Tam sayfa ekran görüntüsü. Genişlik verilirse görüntü o genişlikte alınır
 * (ör. 360 px telefon); her komut sayfaya yeniden bağlandığı için önceki
 * `audit`'in genişliği burada geçerli değildir.
 */
export async function screenshot(
  page: Page,
  instance: Instance,
  out: string,
  width?: number,
) {
  if (width !== undefined) {
    await page.setViewportSize({ width, height: WINDOW.height });
    await page.evaluate(async () => {
      await document.fonts.ready;
    });
  }
  const path = artifactPath(instance, out);
  await page.screenshot({ path, fullPage: true });
  return { path, url: page.url(), width: page.viewportSize()?.width };
}

/** axe-core WCAG 2.2 AA (kontrast dahil) ve verilen genişlikte yatay taşma (NFR-10). */
export async function audit(
  page: Page,
  instance: Instance,
  width: number,
  out: string,
) {
  await page.setViewportSize({ width, height: WINDOW.height });
  await page.evaluate(async () => {
    await document.fonts.ready;
  });
  const axe = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  const layout = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
  }));
  const overflow = layout.scrollWidth > layout.innerWidth;
  const violations = axe.violations.map((violation) => ({
    id: violation.id,
    impact: violation.impact,
    help: violation.help,
    nodes: violation.nodes.map((node) => ({
      target: node.target.join(" "),
      summary: node.failureSummary,
    })),
  }));
  const path = artifactPath(instance, out);
  writeFileSync(
    path,
    JSON.stringify(
      {
        url: page.url(),
        width,
        tags: WCAG_TAGS,
        violations,
        passes: axe.passes.map((rule) => rule.id),
        layout: { ...layout, overflow },
      },
      null,
      2,
    ),
  );
  const problems = [
    ...violations.map((violation) => `axe ihlali: ${violation.id}`),
    ...(overflow
      ? [
          `yatay kaydırma: scrollWidth ${layout.scrollWidth} > innerWidth ${layout.innerWidth}`,
        ]
      : []),
  ];
  return {
    ok: problems.length === 0,
    width,
    violations: violations.map((violation) => violation.id),
    overflow,
    report: path,
    ...(problems.length > 0 ? { error: problems.join("; ") } : {}),
  };
}
