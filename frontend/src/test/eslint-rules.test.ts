// @vitest-environment node
import { ESLint } from "eslint";
import { beforeAll, describe, expect, it } from "vitest";

/**
 * Kural tablosunun ESLint satırları (doğrulama çerçevesi 3.2): ham HTML basma
 * (NFR-14) ve satır içi stil (ADR-015) lint'te kalır. Yalnız bu kuralların
 * mesajları sayılır; biçim (prettier) bulguları ayrı tutulur.
 */
const eslint = new ESLint();

async function restricted(code: string): Promise<string[]> {
  const [result] = await eslint.lintText(code, { filePath: "src/probe.tsx" });
  return (result?.messages ?? [])
    .filter((message) => message.ruleId === "no-restricted-syntax")
    .map((message) => message.message);
}

describe("ESLint güvenli kod kuralları", () => {
  // İlk lintText yapılandırmayı ve TypeScript ayrıştırıcısını yükler (yerelde
  // 3–6 sn). Paralel test dosyaları çoğalınca ilk test 5 sn sınırını aşıyordu;
  // yükleme burada, kendi süre sınırıyla yapılır.
  beforeAll(() => eslint.lintText("", { filePath: "src/probe.tsx" }), 30_000);

  it.each([
    [
      "innerHTML",
      "export const f = (e: Element, t: string) => { e.innerHTML = t; };",
    ],
    [
      "outerHTML",
      "export const f = (e: Element, t: string) => { e.outerHTML = t; };",
    ],
    [
      "insertAdjacentHTML",
      'export const f = (e: Element, t: string) => e.insertAdjacentHTML("beforeend", t);',
    ],
    [
      "createElement ile dangerouslySetInnerHTML",
      'import { createElement } from "react";\nexport const f = (t: string) => createElement("span", { dangerouslySetInnerHTML: { __html: t } });',
    ],
  ])("%s HTML olarak basmayı reddeder (NFR-14)", async (_, code) => {
    const messages = await restricted(code);
    expect(messages).toHaveLength(1);
    expect(messages[0]).toContain("NFR-14");
  });

  it("satır içi style özniteliğini reddeder (ADR-015)", async () => {
    const messages = await restricted(
      'export const A = () => <div style={{ color: "#ff0000", padding: "16px" }} />;',
    );
    expect(messages).toHaveLength(1);
    expect(messages[0]).toContain("ADR-015");
  });

  it("HTML'i okumak ve metni JSX'te basmak serbesttir", async () => {
    const messages = await restricted(
      'export const A = ({ e }: { e: Element }) => <p className="x">{e.innerHTML}</p>;',
    );
    expect(messages).toEqual([]);
  });
});
