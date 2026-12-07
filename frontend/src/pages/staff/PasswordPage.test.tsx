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

async function fill(current: string, next: string, repeat: string) {
  await userEvent.type(await screen.findByLabelText("Mevcut parola"), current);
  await userEvent.type(screen.getByLabelText("Yeni parola"), next);
  await userEvent.type(screen.getByLabelText("Yeni parola (tekrar)"), repeat);
  await userEvent.click(
    screen.getByRole("button", { name: "Parolayı değiştir" }),
  );
}

describe("PasswordPage [FR-02]", () => {
  it("oturum yoksa giriş ekranına yönlendirir", async () => {
    mockApi({
      "GET /api/auth/me": () => json(401, { message: "Oturum bulunamadı." }),
    });
    const router = renderAt("/parola");

    expect(
      await screen.findByRole("button", { name: "Giriş yap" }),
    ).toBeVisible();
    expect(router.state.location.pathname).toBe("/giris");
  });

  it("geçici parolada açıklama görünür, ana sayfa bağlantısı görünmez", async () => {
    const me = { ...SYNTHETIC_ME, must_change_password: true };
    mockApi({ "GET /api/auth/me": () => json(200, me) });
    renderAt("/parola");

    expect(
      await screen.findByRole("heading", { name: "Yeni parola belirleyin" }),
    ).toBeVisible();
    expect(screen.getByRole("status")).toHaveTextContent(
      "Hesabınız geçici parolayla açıldı.",
    );
    expect(screen.getByLabelText("Geçici parola")).toBeRequired();
    expect(
      screen.getByRole("button", { name: "Parolayı kaydet ve devam et" }),
    ).toBeEnabled();
    expect(
      screen.queryByRole("link", { name: "Ana sayfaya dön" }),
    ).not.toBeInTheDocument();
  });

  it("parola kuralları yazdıkça karşılanır", async () => {
    mockApi({ "GET /api/auth/me": () => json(200, SYNTHETIC_ME) });
    renderAt("/parola");
    const rules = await screen.findByRole("list", { name: "Parola kuralları" });

    expect(rules).toHaveTextContent("Karşılanmadı: 8–128 karakter");
    expect(rules).toHaveTextContent("Karşılanmadı: İki alan aynı");

    await userEvent.type(screen.getByLabelText("Yeni parola"), "yeni-parola-1");
    await userEvent.type(
      screen.getByLabelText("Yeni parola (tekrar)"),
      "yeni-parola-1",
    );

    expect(rules).toHaveTextContent("Karşılandı: 8–128 karakter");
    expect(rules).toHaveTextContent("Karşılandı: İki alan aynı");
  });

  it("yeni parolalar aynı değilse istek gitmez ve alan hatası görünür", async () => {
    const fetchMock = mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
    });
    renderAt("/parola");

    await fill("eski-parola-1", "yeni-parola-1", "yeni-parola-2");

    expect(
      screen.getByLabelText("Yeni parola (tekrar)"),
    ).toHaveAccessibleDescription("Yeni parolalar aynı değil.");
    expect(
      sentRequest(fetchMock, "POST", "/api/auth/password"),
    ).toBeUndefined();
  });

  it("değişim mevcut ve yeni parolayı gönderir, sonra ana sayfa açılır", async () => {
    const fetchMock = mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      "POST /api/auth/password": () => json(200, SYNTHETIC_ME),
    });
    const router = renderAt("/parola");

    await fill("eski-parola-1", "yeni-parola-1", "yeni-parola-1");

    expect(await screen.findByText("Murat Kaya · Danışman")).toBeVisible();
    expect(router.state.location.pathname).toBe("/");
    const sent = sentRequest(fetchMock, "POST", "/api/auth/password");
    expect(JSON.parse(String(sent?.body))).toEqual({
      current_password: "eski-parola-1",
      new_password: "yeni-parola-1",
    });
  });

  it("sunucu reddederse mesaj uyarıda görünür ve ekran kalır", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      "POST /api/auth/password": () =>
        json(400, { message: "Mevcut parola hatalı." }),
    });
    const router = renderAt("/parola");

    await fill("yanlis-parola", "yeni-parola-1", "yeni-parola-1");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Mevcut parola hatalı.",
    );
    expect(router.state.location.pathname).toBe("/parola");
  });

  it("oturum bu arada bittiyse (401) giriş ekranına döner", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      "POST /api/auth/password": () =>
        json(401, { message: "Oturumunuz sona erdi." }),
    });
    const router = renderAt("/parola");

    await fill("eski-parola-1", "yeni-parola-1", "yeni-parola-1");

    expect(
      await screen.findByRole("button", { name: "Giriş yap" }),
    ).toBeVisible();
    expect(router.state.location.pathname).toBe("/giris");
  });
});
