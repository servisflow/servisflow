import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import {
  EMPTY_BOARD,
  json,
  mockApi,
  renderAt,
  SEARCH_BUTTON,
  sentRequest,
  SYNTHETIC_ME,
  SYNTHETIC_TECHNICIAN,
} from "../../test/api";

const CSRF_COOKIE = "sf_csrf=sentetik-csrf-degeri";

/** Üst çubuktaki hesap menüsünü açar; parola ve çıkış bu menüdedir. */
async function openAccountMenu() {
  await userEvent.click(
    await screen.findByRole("button", { name: "Hesap: Murat Kaya, MK" }),
  );
}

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

    expect(await screen.findByText("Murat Kaya · Danışman")).toBeVisible();
  });

  it("kenar çubuğu servis adını personelin üstünde yazar [FR-02]", async () => {
    mockApi({ "GET /api/auth/me": () => json(200, SYNTHETIC_ME) });
    renderAt("/");

    expect(await screen.findByText("Örnek Oto Servis")).toBeVisible();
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
    await openAccountMenu();
    expect(
      screen.getByRole("link", { name: "Parolayı değiştir" }),
    ).toBeVisible();
  });

  it("danışman Ayarlar bağlantısını görmez", async () => {
    mockApi({ "GET /api/auth/me": () => json(200, SYNTHETIC_ME) });
    renderAt("/");

    await openAccountMenu();
    expect(
      screen.getByRole("link", { name: "Parolayı değiştir" }),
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

    await openAccountMenu();
    await userEvent.click(screen.getByRole("button", { name: "Çıkış yap" }));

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

    await openAccountMenu();
    await userEvent.click(screen.getByRole("button", { name: "Çıkış yap" }));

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
      ...EMPTY_BOARD,
    });
    const router = renderAt("/");

    await openAccountMenu();
    await userEvent.click(screen.getByRole("button", { name: "Çıkış yap" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Bu işlem için yetkiniz yok.",
    );
    expect(router.state.location.pathname).toBe("/");
    expect(screen.getByRole("button", { name: "Çıkış yap" })).toBeEnabled();
  });

  it("teknisyende çıkış hatası açık Profil penceresinin içinde görünür", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN),
      "GET /api/my-jobs": () => json(200, []),
      "POST /api/auth/logout": () =>
        json(403, { message: "Bu işlem için yetkiniz yok." }),
    });
    renderAt("/");

    await userEvent.click(
      await screen.findByRole("button", { name: "Profil" }),
    );
    const sheet = screen.getByRole("dialog", { name: "Profil" });
    await userEvent.click(
      within(sheet).getByRole("button", { name: "Çıkış yap" }),
    );

    expect(await within(sheet).findByRole("alert")).toHaveTextContent(
      "Bu işlem için yetkiniz yok.",
    );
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

describe("StaffLayout kabuk [FR-01, FR-08, FR-09, NFR-10]", () => {
  it("danışman masaüstü kabukta; ana menüde seçili bölüm sayfa olarak okunur", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      ...EMPTY_BOARD,
    });
    renderAt("/");

    const menu = await screen.findByRole("navigation", { name: "Ana menü" });
    expect(
      within(menu).getByRole("link", { name: "Atölye panosu" }),
    ).toHaveAttribute("aria-current", "page");
    expect(
      screen.queryByRole("navigation", { name: "Alt menü" }),
    ).not.toBeInTheDocument();
  });

  it("Yeni kabul aracı buldurmak için genel aramayı açar [FR-03]", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      ...EMPTY_BOARD,
    });
    renderAt("/");

    await userEvent.click(
      await screen.findByRole("button", { name: "Yeni kabul" }),
    );

    expect(screen.getByRole("dialog", { name: "Genel arama" })).toBeVisible();
  });

  it("hesap menüsü Esc ile kapanır ve odak menü düğmesine döner", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      ...EMPTY_BOARD,
    });
    renderAt("/");
    await openAccountMenu();
    const trigger = screen.getByRole("button", {
      name: "Hesap: Murat Kaya, MK",
    });
    expect(trigger).toHaveAttribute("aria-expanded", "true");
    await userEvent.tab();
    expect(
      screen.getByRole("link", { name: "Parolayı değiştir" }),
    ).toHaveFocus();

    await userEvent.keyboard("{Escape}");

    expect(trigger).toHaveAttribute("aria-expanded", "false");
    expect(trigger).toHaveFocus();
    expect(
      screen.queryByRole("link", { name: "Parolayı değiştir" }),
    ).not.toBeInTheDocument();
  });

  it.fails(
    "odak Tab ile hesap menüsünden çıkınca menü kapanır; sonraki Esc odağı geri çekmez",
    async () => {
      mockApi({
        "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
        ...EMPTY_BOARD,
      });
      renderAt("/");
      await openAccountMenu();
      const trigger = screen.getByRole("button", {
        name: "Hesap: Murat Kaya, MK",
      });

      await userEvent.tab();
      await userEvent.tab();
      await userEvent.tab();
      const outside = document.activeElement;

      expect(trigger).toHaveAttribute("aria-expanded", "false");
      await userEvent.keyboard("{Escape}");
      expect(document.activeElement).toBe(outside);
    },
  );

  it.fails(
    "hesap menüsü açıkken Ctrl+K aramayı açar ve menüyü kapatır",
    async () => {
      mockApi({
        "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
        ...EMPTY_BOARD,
      });
      renderAt("/");
      await openAccountMenu();

      await userEvent.keyboard("{Control>}k{/Control}");

      expect(screen.getByRole("searchbox", { name: "Araç ara" })).toHaveFocus();
      expect(
        screen.getByRole("button", { name: "Hesap: Murat Kaya, MK" }),
      ).toHaveAttribute("aria-expanded", "false");
    },
  );

  it("teknisyen mobil kabukta; Profil parola ve çıkışı alt sayfada açar", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN),
      "GET /api/my-jobs": () => json(200, []),
    });
    renderAt("/");

    const menu = await screen.findByRole("navigation", { name: "Alt menü" });
    expect(within(menu).getByRole("link", { name: "İşlerim" })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(
      screen.queryByRole("navigation", { name: "Ana menü" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: SEARCH_BUTTON }),
    ).not.toBeInTheDocument();

    await userEvent.click(within(menu).getByRole("button", { name: "Profil" }));

    const sheet = screen.getByRole("dialog", { name: "Profil" });
    expect(within(sheet).getByText("Hasan Usta")).toBeVisible();
    expect(
      within(sheet).getByRole("link", { name: "Parolayı değiştir" }),
    ).toHaveAttribute("href", "/parola");
    expect(
      within(sheet).getByRole("button", { name: "Çıkış yap" }),
    ).toBeEnabled();
  });
});
