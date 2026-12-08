import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_ME,
} from "../../test/api";

async function submitLogin(username: string, password: string) {
  await userEvent.type(
    screen.getByRole("textbox", { name: "Kullanıcı adı" }),
    username,
  );
  await userEvent.type(screen.getByLabelText("Parola"), password);
  await userEvent.click(screen.getByRole("button", { name: "Giriş yap" }));
}

describe("LoginPage [FR-01]", () => {
  it("doğru bilgilerle giriş bilgileri API'ye gider ve ana sayfa açılır", async () => {
    const fetchMock = mockApi({
      "POST /api/auth/login": () => json(200, SYNTHETIC_ME),
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
    });
    const router = renderAt("/giris");

    await submitLogin("murat", "sentetik-parola-1");

    expect(await screen.findByText("Murat Kaya · Danışman")).toBeVisible();
    expect(router.state.location.pathname).toBe("/");
    const sent = sentRequest(fetchMock, "POST", "/api/auth/login");
    expect(JSON.parse(String(sent?.body))).toEqual({
      username: "murat",
      password: "sentetik-parola-1",
    });
  });

  it("401 yanıtında sunucunun mesajı uyarıda görünür ve giriş ekranı kalır (ADR-007)", async () => {
    mockApi({
      "POST /api/auth/login": () =>
        json(401, { message: "Kullanıcı adı ya da parola hatalı." }),
    });
    const router = renderAt("/giris");

    await submitLogin("murat", "yanlis-parola");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Kullanıcı adı ya da parola hatalı.",
    );
    expect(router.state.location.pathname).toBe("/giris");
    expect(screen.getByRole("button", { name: "Giriş yap" })).toBeEnabled();
  });

  it("sunucuya ulaşılamazsa boş ekran yerine Türkçe uyarı görünür", async () => {
    mockApi({
      "POST /api/auth/login": () =>
        Promise.reject(new TypeError("Failed to fetch")),
    });
    renderAt("/giris");

    await submitLogin("murat", "sentetik-parola-1");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Sunucuya ulaşılamadı.",
    );
  });

  it("CAPTCHA gerekiyorsa soru görünür; yanıt soru anahtarıyla gider ve yeni soru alınır", async () => {
    let question = 0;
    const fetchMock = mockApi({
      "POST /api/auth/login": () =>
        json(401, { message: "Robot doğrulaması gerekli." }),
      "POST /api/auth/captcha": () => {
        question += 1;
        return json(200, {
          required: true,
          token: `anahtar-${question}`,
          question: `${question} + 5 kaç eder?`,
        });
      },
    });
    renderAt("/giris");

    await submitLogin("murat", "sentetik-parola-1");
    expect(await screen.findByText("1 + 5 kaç eder?")).toBeVisible();
    const sentCaptcha = sentRequest(fetchMock, "POST", "/api/auth/captcha");
    expect(JSON.parse(String(sentCaptcha?.body))).toEqual({
      username: "murat",
    });

    await userEvent.type(
      screen.getByRole("textbox", { name: "Sorunun cevabı" }),
      "6",
    );
    await userEvent.click(screen.getByRole("button", { name: "Giriş yap" }));

    expect(await screen.findByText("2 + 5 kaç eder?")).toBeVisible();
    const [, second] = fetchMock.mock.calls.filter(
      ([input]) => String(input) === "/api/auth/login",
    );
    expect(JSON.parse(String(second?.[1]?.body))).toMatchObject({
      captcha_token: "anahtar-1",
      captcha_answer: "6",
    });
    expect(screen.getByRole("textbox", { name: "Sorunun cevabı" })).toHaveValue(
      "",
    );
  });

  it("'Yeni soru' aynı kullanıcı adı için yeni soru getirir; hata bandı soruyu ister", async () => {
    let question = 0;
    const fetchMock = mockApi({
      "POST /api/auth/login": () =>
        json(401, { message: "Robot doğrulaması gerekli." }),
      "POST /api/auth/captcha": () => {
        question += 1;
        return json(200, {
          required: true,
          token: `anahtar-${question}`,
          question: `${question} + 5 kaç eder?`,
        });
      },
    });
    renderAt("/giris");

    await submitLogin("murat", "sentetik-parola-1");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Robot doğrulaması gerekli.");
    expect(alert).toHaveTextContent("güvenlik sorusunu da yanıtlayın");
    await userEvent.click(
      await screen.findByRole("button", { name: "Yeni soru" }),
    );

    expect(await screen.findByText("2 + 5 kaç eder?")).toBeVisible();
    const asked = fetchMock.mock.calls.filter(
      ([input]) => String(input) === "/api/auth/captcha",
    );
    expect(asked).toHaveLength(2);
    expect(JSON.parse(String(asked[1]?.[1]?.body))).toEqual({
      username: "murat",
    });
  });

  it("CAPTCHA gerekmiyorsa soru alanı görünmez", async () => {
    mockApi({
      "POST /api/auth/login": () =>
        json(401, { message: "Kullanıcı adı veya parola hatalı." }),
      "POST /api/auth/captcha": () =>
        json(200, { required: false, token: null, question: null }),
    });
    renderAt("/giris");

    await submitLogin("murat", "yanlis-parola");

    expect(await screen.findByRole("alert")).toBeVisible();
    expect(
      screen.queryByRole("textbox", { name: "Sorunun cevabı" }),
    ).not.toBeInTheDocument();
  });

  it("geçici parolayla giren personel parola ekranına gider [FR-02]", async () => {
    const me = { ...SYNTHETIC_ME, must_change_password: true };
    mockApi({
      "POST /api/auth/login": () => json(200, me),
      "GET /api/auth/me": () => json(200, me),
    });
    const router = renderAt("/giris");

    await submitLogin("murat", "gecici-parola-1");

    expect(
      await screen.findByRole("heading", { name: "Yeni parola belirleyin" }),
    ).toBeVisible();
    expect(router.state.location.pathname).toBe("/parola");
  });

  it("hata gövdesi JSON değilse genel mesaj görünür; ayrıntı gösterilmez (ADR-007)", async () => {
    mockApi({
      "POST /api/auth/login": async () =>
        new Response("Traceback (most recent call last)", { status: 500 }),
    });
    renderAt("/giris");

    await submitLogin("murat", "sentetik-parola-1");

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Beklenmeyen bir hata oluştu.");
    expect(alert).not.toHaveTextContent("Traceback");
  });
});
