import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SquareKanban, SlidersVertical } from "lucide-react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { initials } from "./AccountMenu";
import { DesktopShell, SEARCH_LABEL, type ShellAccount } from "./DesktopShell";

/** Sentetik personel; gerçek kişi değildir. */
const ACCOUNT: ShellAccount = {
  name: "Murat Kaya",
  role: "Danışman",
  passwordHref: "/parola",
  onLogout: () => undefined,
  loggingOut: false,
};

const NAV = [
  { to: "/", end: true, label: "Atölye panosu", icon: SquareKanban },
  { to: "/ayarlar", label: "Ayarlar", icon: SlidersVertical },
];

function renderShell(props: { onSearch?: () => void; shopName?: string }) {
  const router = createMemoryRouter(
    [
      {
        path: "*",
        element: (
          <DesktopShell title="Ayarlar" nav={NAV} account={ACCOUNT} {...props}>
            <h1>İçerik</h1>
          </DesktopShell>
        ),
      },
    ],
    { initialEntries: ["/ayarlar"] },
  );
  render(<RouterProvider router={router} />);
}

describe("DesktopShell [NFR-10]", () => {
  it("yer işaretleri: ana menü, üst çubuk ve içerik; seçili bölüm sayfa olarak okunur", () => {
    renderShell({});

    const menu = screen.getByRole("navigation", { name: "Ana menü" });
    expect(within(menu).getByRole("link", { name: "Ayarlar" })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(
      within(menu).getByRole("link", { name: "Atölye panosu" }),
    ).not.toHaveAttribute("aria-current");
    expect(
      within(screen.getByRole("banner")).getByText("Ayarlar"),
    ).toBeVisible();
    expect(
      within(screen.getByRole("main")).getByRole("heading", { name: "İçerik" }),
    ).toBeVisible();
  });

  it("arama verilmezse arama ve Yeni kabul görünmez", () => {
    renderShell({});

    expect(
      screen.queryByRole("button", { name: SEARCH_LABEL }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Yeni kabul" }),
    ).not.toBeInTheDocument();
  });

  it("arama ve Yeni kabul aynı aramayı açar; arama Ctrl K kısayolunu duyurur", async () => {
    const onSearch = vi.fn();
    renderShell({ onSearch });
    const search = screen.getByRole("button", { name: SEARCH_LABEL });

    await userEvent.click(search);
    await userEvent.click(screen.getByRole("button", { name: "Yeni kabul" }));

    expect(onSearch).toHaveBeenCalledTimes(2);
    expect(search).toHaveAttribute("aria-keyshortcuts", "Control+K");
  });

  it("kenar çubuğunun altında servis ve personel yazar", () => {
    renderShell({ shopName: "Örnek Oto Servis" });

    expect(screen.getByText("Örnek Oto Servis")).toBeVisible();
    expect(screen.getByText("Murat Kaya · Danışman")).toBeVisible();
  });

  it("hesap menüsü dışarı tıklanınca kapanır", async () => {
    renderShell({});
    const trigger = screen.getByRole("button", {
      name: "Hesap: Murat Kaya, MK",
    });

    await userEvent.click(trigger);
    expect(
      screen.getByRole("link", { name: "Parolayı değiştir" }),
    ).toBeVisible();
    await userEvent.click(screen.getByRole("main"));

    expect(trigger).toHaveAttribute("aria-expanded", "false");
    expect(
      screen.queryByRole("link", { name: "Parolayı değiştir" }),
    ).not.toBeInTheDocument();
  });

  it.each([
    ["Murat Kaya", "MK"],
    ["Ayşe Nur Işık", "AI"],
    ["İlknur", "İ"],
  ])("baş harfler: %s -> %s", (name, expected) => {
    expect(initials(name)).toBe(expected);
  });
});
