import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { SearchHit } from "../../api/vehicles";
import {
  EMPTY_BOARD,
  json,
  mockApi,
  renderAt,
  SEARCH_BUTTON,
  SYNTHETIC_ME,
} from "../../test/api";

/** Sentetik arama sonucu; plaka ve kişi uydurmadır. */
const HIT: SearchHit = {
  vehicle_id: 5,
  plate: "34 ABC 123",
  plate_foreign: false,
  brand: "Fiat",
  model: "Egea",
  model_year: 2019,
  owner_name: "Elif Örnek",
  owner_phone_masked: "0555 *** ** 01",
  reasons: ["plate", "name"],
};
const ME = {
  "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
  ...EMPTY_BOARD,
};

async function openSearch() {
  await userEvent.click(
    await screen.findByRole("button", { name: SEARCH_BUTTON }),
  );
  return screen.getByRole("searchbox", { name: "Araç ara" });
}

const newVehicleLink = () =>
  screen.getByRole("link", { name: "Yeni araç olarak kaydet" });

describe("SearchDialog [FR-03]", () => {
  it.fails(
    "pencerenin altlığı sayfanın contentinfo yer işareti olmaz [NFR-10]",
    async () => {
      mockApi(ME);
      renderAt("/");
      await openSearch();

      const dialog = screen.getByRole("dialog", { name: "Genel arama" });
      expect(within(dialog).queryByRole("contentinfo")).not.toBeInTheDocument();
    },
  );

  it("sonuçlar sınırda kesildiyse bunu yazar ve aramayı daraltmayı önerir", async () => {
    mockApi({
      ...ME,
      "GET /api/search?q=0555": () =>
        json(200, { hits: [HIT], plate_candidate: null, truncated: true }),
    });
    renderAt("/");

    await userEvent.type(await openSearch(), "0555");

    await screen.findByRole("list", { name: "Arama sonuçları" });
    expect(screen.getByRole("status")).toHaveTextContent(
      "İlk 1 araç gösteriliyor; daha fazla sonuç var. Aramayı daraltın: tam plaka, şasinin son 6 hanesi ya da telefon.",
    );
  });

  it("sonuç plakayı, aracı, sahibi ve eşleşme nedenini gösterir; tıklanınca araç kartı açılır", async () => {
    mockApi({
      ...ME,
      "GET /api/search?q=34+abc": () =>
        json(200, { hits: [HIT], plate_candidate: null }),
    });
    const router = renderAt("/");

    await userEvent.type(await openSearch(), "34 abc");

    const results = await screen.findByRole("list", {
      name: "Arama sonuçları",
    });
    const link = within(results).getByRole("link");
    expect(link).toHaveTextContent("34 ABC 123");
    expect(link).toHaveTextContent("Fiat Egea 2019");
    expect(link).toHaveTextContent(
      "Elif Örnek · 0555 *** ** 01 · eşleşen: plaka, müşteri adı",
    );
    expect(screen.getByRole("status")).toHaveTextContent("1 araç bulundu.");

    await userEvent.click(link);

    expect(router.state.location.pathname).toBe("/araclar/5");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("Enter ilk sonucu açar", async () => {
    mockApi({
      ...ME,
      "GET /api/search?q=elif": () =>
        json(200, {
          hits: [HIT, { ...HIT, vehicle_id: 6 }],
          plate_candidate: null,
        }),
    });
    const router = renderAt("/");
    const input = await openSearch();
    await userEvent.type(input, "elif");
    await screen.findByRole("list", { name: "Arama sonuçları" });

    await userEvent.type(input, "{Enter}");

    expect(router.state.location.pathname).toBe("/araclar/5");
  });

  it("↓ ve ↑ sonuçlar arasında odağı taşır", async () => {
    mockApi({
      ...ME,
      "GET /api/search?q=elif": () =>
        json(200, {
          hits: [HIT, { ...HIT, vehicle_id: 6 }],
          plate_candidate: null,
        }),
    });
    renderAt("/");
    const input = await openSearch();
    await userEvent.type(input, "elif");
    const links = within(
      await screen.findByRole("list", { name: "Arama sonuçları" }),
    ).getAllByRole("link");

    await userEvent.keyboard("{ArrowDown}");
    expect(links[0]).toHaveFocus();
    await userEvent.keyboard("{ArrowDown}");
    expect(links[1]).toHaveFocus();
    await userEvent.keyboard("{ArrowUp}");
    expect(links[0]).toHaveFocus();
  });

  it("sonuç yoksa bunu söyler ve plaka biçimindeki girdiyle yeni kayıt önerir", async () => {
    mockApi({
      ...ME,
      "GET /api/search?q=35xyz99": () =>
        json(200, { hits: [], plate_candidate: "35 XYZ 99" }),
    });
    renderAt("/");

    await userEvent.type(await openSearch(), "35xyz99");

    expect(
      await screen.findByText(/“35xyz99” için kayıtlı araç yok\./),
    ).toHaveRole("status");
    expect(newVehicleLink()).toHaveAttribute(
      "href",
      "/araclar/yeni?plaka=35+XYZ+99",
    );
  });

  it("yabancı plaka önerisi yeni kayıt formunda yabancı plaka işaretini de taşır", async () => {
    mockApi({
      ...ME,
      "GET /api/search?q=ab+123": () =>
        json(200, {
          hits: [],
          plate_candidate: "AB123",
          plate_candidate_foreign: true,
          truncated: false,
        }),
    });
    renderAt("/");

    await userEvent.type(await openSearch(), "ab 123");

    await screen.findByText(/için kayıtlı araç yok/);
    expect(newVehicleLink()).toHaveAttribute(
      "href",
      "/araclar/yeni?plaka=AB123&yabanci=1",
    );
  });

  it("plaka biçiminde olmayan girdide yeni kayıt formu boş açılır", async () => {
    mockApi({
      ...ME,
      "GET /api/search?q=zeynep": () =>
        json(200, { hits: [], plate_candidate: null }),
    });
    renderAt("/");

    await userEvent.type(await openSearch(), "zeynep");

    await screen.findByText(/için kayıtlı araç yok/);
    expect(newVehicleLink()).toHaveAttribute("href", "/araclar/yeni");
  });

  it("2 karakterden kısa girdide istek atılmaz", async () => {
    const fetchMock = mockApi(ME);
    renderAt("/");

    await userEvent.type(await openSearch(), "3");
    await new Promise((resolve) => setTimeout(resolve, 400));

    expect(screen.getByRole("status")).toHaveTextContent(
      "En az 2 karakter yazın.",
    );
    const searched = fetchMock.mock.calls.some(([input]) =>
      String(input).startsWith("/api/search"),
    );
    expect(searched).toBe(false);
  });

  it("geç dönen eski yanıt yeni aramanın sonucunun yerine geçmez", async () => {
    let answerOld: (response: Response) => void = () => undefined;
    mockApi({
      ...ME,
      "GET /api/search?q=34": () =>
        new Promise((resolve) => {
          answerOld = resolve;
        }),
      "GET /api/search?q=34a": () =>
        json(200, { hits: [HIT], plate_candidate: null }),
    });
    renderAt("/");
    const input = await openSearch();
    await userEvent.type(input, "34");
    await new Promise((resolve) => setTimeout(resolve, 400));

    await userEvent.type(input, "a");
    await screen.findByRole("list", { name: "Arama sonuçları" });
    answerOld(
      await json(200, {
        hits: [{ ...HIT, vehicle_id: 99, plate: "34 ZZZ 99" }],
        plate_candidate: null,
      }),
    );
    await new Promise((resolve) => setTimeout(resolve, 50));

    expect(
      screen.getByRole("list", { name: "Arama sonuçları" }),
    ).toHaveTextContent("34 ABC 123");
    expect(screen.queryByText("34 ZZZ 99")).not.toBeInTheDocument();
  });

  it("metin değişince eski sonuçlar gizlenir ve yeni arama beklenir", async () => {
    mockApi({
      ...ME,
      "GET /api/search?q=elif": () =>
        json(200, { hits: [HIT], plate_candidate: null }),
      "GET /api/search?q=elifx": () =>
        json(200, { hits: [], plate_candidate: null }),
    });
    renderAt("/");
    const input = await openSearch();
    await userEvent.type(input, "elif");
    await screen.findByRole("list", { name: "Arama sonuçları" });

    await userEvent.type(input, "x");

    expect(screen.getByRole("status")).toHaveTextContent("Aranıyor…");
    expect(
      screen.queryByRole("list", { name: "Arama sonuçları" }),
    ).not.toBeInTheDocument();
    expect(
      await screen.findByText(/“elifx” için kayıtlı araç yok/),
    ).toBeVisible();
  });

  it("sunucu hatasının mesajını durum satırında gösterir", async () => {
    mockApi({
      ...ME,
      "GET /api/search?q=34abc": () =>
        json(500, { message: "Beklenmeyen bir hata oluştu." }),
    });
    renderAt("/");

    await userEvent.type(await openSearch(), "34abc");

    expect(await screen.findByText("Beklenmeyen bir hata oluştu.")).toHaveRole(
      "status",
    );
  });
});
