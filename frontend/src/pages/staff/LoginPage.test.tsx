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

    expect(await screen.findByText("Murat Kaya")).toBeVisible();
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
