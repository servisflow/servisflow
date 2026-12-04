import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import {
  json,
  mockApi,
  renderAt,
  SEARCH_BUTTON,
  sentRequest,
  SYNTHETIC_ME,
  SYNTHETIC_TECHNICIAN,
} from "../../test/api";

const CSRF_COOKIE = "sf_csrf=sentetik-csrf-degeri";

afterEach(() => {
  document.cookie = "sf_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT";
});

describe("StaffLayout oturum [FR-01]", () => {
  it("oturum yoksa giriş ekranına yönlendirir", async () => {
    mockApi({
      "GET /api/auth/me": () => json(401, { message: "Oturum bulunamadı." }),
    });
    const router = renderAt("/");

    expect(
      await screen.findByRole("button", { name: "Giriş yap" }),
    ).toBeVisible();
    expect(router.state.location.pathname).toBe("/giris");
  });

  it("oturum varken personelin adını ve rolünün Türkçe adını gösterir", async () => {
    mockApi({ "GET /api/auth/me": () => json(200, SYNTHETIC_ME) });
    renderAt("/");

    expect(
      await screen.findByRole("heading", { name: "Hoş geldiniz, Murat Kaya" }),
    ).toBeVisible();
    expect(screen.getByText("Danışman")).toBeVisible();
  });

  it("geçici parolası olan personeli parola ekranına yönlendirir [FR-02]", async () => {
    const me = { ...SYNTHETIC_ME, must_change_password: true };
    mockApi({ "GET /api/auth/me": () => json(200, me) });
    const router = renderAt("/");

    expect(
      await screen.findByRole("heading", { name: "Parola değiştir" }),
    ).toBeVisible();
    expect(router.state.location.pathname).toBe("/parola");
  });

  it("Ayarlar bağlantısını yalnız ayar yetkisi olan görür [FR-02]", async () => {
    const manager = {
      ...SYNTHETIC_ME,
      role: "manager",
      permissions: ["manage_settings", "manage_staff"],
    };
    mockApi({ "GET /api/auth/me": () => json(200, manager) });
    renderAt("/");

    expect(await screen.findByRole("link", { name: "Ayarlar" })).toBeVisible();
    expect(
      screen.getByRole("link", { name: "Parolayı değiştir" }),
    ).toBeVisible();
  });

  it("danışman Ayarlar bağlantısını görmez", async () => {
    mockApi({ "GET /api/auth/me": () => json(200, SYNTHETIC_ME) });
    renderAt("/");

    expect(
      await screen.findByRole("link", { name: "Parolayı değiştir" }),
    ).toBeVisible();
    expect(
      screen.queryByRole("link", { name: "Ayarlar" }),
    ).not.toBeInTheDocument();
  });

  it("oturum dışı bir hata olursa mesajı uyarıda gösterir ve yönlendirmez", async () => {
    mockApi({
      "GET /api/auth/me": () =>
        json(500, { message: "Beklenmeyen bir hata oluştu." }),
    });
    const router = renderAt("/");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Beklenmeyen bir hata oluştu.",
    );
    expect(router.state.location.pathname).toBe("/");
  });
});

describe("StaffLayout çıkış [FR-01, NFR-14]", () => {
  it("çıkış, sf_csrf çerezindeki değeri X-CSRF-Token ile POST eder ve giriş ekranına döner (ADR-016)", async () => {
    document.cookie = CSRF_COOKIE;
    const fetchMock = mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      "POST /api/auth/logout": async () => new Response(null, { status: 204 }),
    });
    const router = renderAt("/");

    await userEvent.click(
      await screen.findByRole("button", { name: "Çıkış yap" }),
    );

    expect(
      await screen.findByRole("button", { name: "Giriş yap" }),
    ).toBeVisible();
    expect(router.state.location.pathname).toBe("/giris");
    const sent = sentRequest(fetchMock, "POST", "/api/auth/logout");
    expect(sent?.headers.get("X-CSRF-Token")).toBe("sentetik-csrf-degeri");
  });

  it("oturum zaten bitmişse (401) yine giriş ekranına döner", async () => {
    document.cookie = CSRF_COOKIE;
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      "POST /api/auth/logout": () =>
        json(401, { message: "Oturum bulunamadı." }),
    });
    const router = renderAt("/");

    await userEvent.click(
      await screen.findByRole("button", { name: "Çıkış yap" }),
    );

    expect(
      await screen.findByRole("button", { name: "Giriş yap" }),
    ).toBeVisible();
    expect(router.state.location.pathname).toBe("/giris");
  });

  it("CSRF reddedilirse (403) oturum sürer; mesaj uyarıda görünür ve ekran kalır", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      "POST /api/auth/logout": () =>
        json(403, { message: "Bu işlem için yetkiniz yok." }),
    });
    const router = renderAt("/");

    await userEvent.click(
      await screen.findByRole("button", { name: "Çıkış yap" }),
    );

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Bu işlem için yetkiniz yok.",
    );
    expect(router.state.location.pathname).toBe("/");
    expect(screen.getByRole("button", { name: "Çıkış yap" })).toBeEnabled();
  });
});

describe("StaffLayout genel arama [FR-03, ADR-009]", () => {
  it("danışman Ctrl+K ile arama penceresini açar", async () => {
    mockApi({ "GET /api/auth/me": () => json(200, SYNTHETIC_ME) });
    renderAt("/");
    await screen.findByRole("button", { name: SEARCH_BUTTON });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    await userEvent.keyboard("{Control>}k{/Control}");

    expect(
      screen.getByRole("dialog", { name: "Genel arama" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("searchbox", { name: "Araç ara" })).toHaveFocus();
  });

  it("ana sayfadaki Araç ara düğmesi de pencereyi açar", async () => {
    mockApi({ "GET /api/auth/me": () => json(200, SYNTHETIC_ME) });
    renderAt("/");

    await userEvent.click(
      await screen.findByRole("button", { name: "Araç ara" }),
    );

    expect(screen.getByRole("dialog", { name: "Genel arama" })).toBeVisible();
  });

  it("teknisyende arama düğmesi yoktur; Ctrl+K pencere açmaz ve tarayıcıya kalır", async () => {
    mockApi({ "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN) });
    renderAt("/");
    await screen.findByText("Teknisyen");
    const shortcut = new KeyboardEvent("keydown", {
      key: "k",
      ctrlKey: true,
      cancelable: true,
    });

    document.dispatchEvent(shortcut);

    expect(shortcut.defaultPrevented).toBe(false);

    expect(
      screen.queryByRole("button", { name: SEARCH_BUTTON }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Yeni araç kaydı" }),
    ).not.toBeInTheDocument();
  });
});
