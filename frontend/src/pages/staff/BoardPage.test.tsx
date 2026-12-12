import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { BoardCardOut } from "../../api/workorders";
import {
  json,
  mockApi,
  renderAt,
  SYNTHETIC_ME,
  SYNTHETIC_TECHNICIAN,
} from "../../test/api";

/** Sentetik kart; plaka ve kişi uydurmadır. */
const CARD: BoardCardOut = {
  work_order_id: 7,
  number: "2026-0001",
  plate: "34 ABC 123",
  plate_foreign: false,
  brand: "Fiat",
  model: "Egea",
  model_year: 2019,
  technician_name: "Hasan Usta",
  promised_at: "2026-10-22T14:30:00Z",
  late: false,
  customer_name: "Elif Örnek",
  approved_total_kurus: 288_000,
  payment_status: "unpaid",
  proposed_count: 0,
  link_sent: false,
  link_opened_at: null,
};

const STATUSES = [
  "open",
  "diagnosis",
  "awaiting_approval",
  "in_progress",
  "awaiting_parts",
  "ready",
] as const;

function board(
  cards: Partial<Record<(typeof STATUSES)[number], BoardCardOut[]>>,
) {
  return {
    "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
    "GET /api/board": () =>
      json(200, {
        columns: STATUSES.map((status) => ({
          status,
          cards: cards[status] ?? [],
        })),
      }),
  };
}

/** Kartın tamamı: bağlantı, plaka ve ayrıntılar aynı liste öğesindedir. */
const cardOf = (link: HTMLElement) => link.closest("li") as HTMLElement;

const column = (name: string) =>
  within(screen.getByRole("region", { name: new RegExp(`^${name}`) }));

describe("BoardPage [FR-08]", () => {
  it("danışmanın ilk ekranı atölye panosudur; altı durum kolonu vardır [FR-01]", async () => {
    mockApi(board({}));
    renderAt("/");

    expect(
      await screen.findByRole("heading", { name: "Atölye panosu" }),
    ).toBeVisible();
    expect(await screen.findByText("0 açık iş · 0 gecikmede")).toBeVisible();
    for (const name of [
      "Açık",
      "Teşhis",
      "Onay bekliyor",
      "İşlemde",
      "Parça bekliyor",
      "Teslime hazır",
    ]) {
      expect(column(name).getByText("İş yok")).toBeVisible();
    }
  });

  it("kartta plaka, araç, teknisyen ve söz verilen saat yazar; kart iş emrine gider", async () => {
    mockApi(board({ diagnosis: [CARD] }));
    renderAt("/");

    const link = await screen.findByRole("link", { name: "İş emri 2026-0001" });
    expect(link).toHaveAttribute("href", "/is-emirleri/7");
    const card = within(cardOf(link));
    expect(card.getByText("34 ABC 123")).toBeVisible();
    expect(card.getByText("Fiat Egea 2019")).toBeVisible();
    expect(card.getByText("Usta: Hasan Usta")).toBeVisible();
    // 14:30 UTC, İstanbul saatiyle 17:30 (BR-15).
    expect(card.getByText(/Söz: 22\.10\.2026 17:30/)).toBeVisible();
    expect(card.queryByText(/gecikti/)).not.toBeInTheDocument();
    expect(column("Teşhis").getByRole("link")).toBe(link);
    expect(screen.getByText("1 açık iş · 0 gecikmede")).toBeVisible();
  });

  it('söz verilen zamanı geçen kart "gecikti" metniyle yazılır [BR-15, NFR-10]', async () => {
    mockApi(board({ in_progress: [{ ...CARD, late: true }] }));
    renderAt("/");

    const link = await screen.findByRole("link", { name: "İş emri 2026-0001" });
    expect(within(cardOf(link)).getByText(/gecikti/)).toBeVisible();
    expect(link).toHaveAccessibleDescription(/gecikti/);
    expect(screen.getByText("1 açık iş · 1 gecikmede")).toBeVisible();
  });

  it("teknisyen atanmamış ve söz verilen zamanı olmayan kart bunu yazar", async () => {
    mockApi(
      board({ open: [{ ...CARD, technician_name: null, promised_at: null }] }),
    );
    renderAt("/");

    const link = await screen.findByRole("link", { name: "İş emri 2026-0001" });
    expect(within(cardOf(link)).getByText("Usta atanmadı")).toBeVisible();
    expect(
      within(cardOf(link)).getByText("Söz verilen zaman yok"),
    ).toBeVisible();
  });

  it("pano yüklenemezse sunucunun mesajı uyarıda görünür", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      "GET /api/board": () =>
        json(403, { message: "Bu işlem için yetkiniz yok." }),
    });
    renderAt("/");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Bu işlem için yetkiniz yok.",
    );
  });

  it("teknisyen panoyu görmez; İşlerim'i görür [FR-01, FR-09]", async () => {
    const fetchMock = mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN),
      "GET /api/my-jobs": () => json(200, []),
    });
    renderAt("/");

    expect(
      await screen.findByRole("heading", { name: "İşlerim" }),
    ).toBeVisible();
    expect(await screen.findByText("Size atanmış açık iş yok.")).toBeVisible();
    expect(
      screen.queryByRole("heading", { name: "Atölye panosu" }),
    ).not.toBeInTheDocument();
    const askedBoard = fetchMock.mock.calls.some(
      ([input]) => String(input) === "/api/board",
    );
    expect(askedBoard).toBe(false);
  });
});

describe("Pano ekleri [FR-24]", () => {
  const OTHER: BoardCardOut = {
    ...CARD,
    work_order_id: 8,
    number: "2026-0002",
    plate: "06 DEF 456",
    technician_name: null,
    proposed_count: 2,
    link_sent: true,
    link_opened_at: "2026-10-22T11:02:00Z",
  };

  it("plaka süzgeci yalnız o aracın kartını bırakır; kartta tutar ve link durumu var", async () => {
    const user = userEvent.setup();
    mockApi(board({ diagnosis: [CARD], awaiting_approval: [OTHER] }));
    renderAt("/");

    const other = within(
      cardOf(await screen.findByRole("link", { name: "İş emri 2026-0002" })),
    );
    expect(other.getByText("2 kalem onay bekliyor")).toBeVisible();
    expect(other.getByText("Link açıldı 14:02")).toBeVisible();
    const mine = within(
      cardOf(screen.getByRole("link", { name: "İş emri 2026-0001" })),
    );
    expect(mine.getByText("2.880,00 ₺")).toBeVisible();
    expect(mine.getByText("Ödenmedi")).toBeVisible();

    await user.type(screen.getByLabelText(/^Plaka ile filtrele/), "06def");

    expect(screen.getByText("1 açık iş · 0 gecikmede")).toBeVisible();
    expect(
      screen.queryByRole("link", { name: "İş emri 2026-0001" }),
    ).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "TV modu" })).toHaveAttribute(
      "href",
      "/pano/tv",
    );
  });

  it("usta süzgecinde atanmamış iş seçilir", async () => {
    const user = userEvent.setup();
    mockApi(board({ diagnosis: [CARD], awaiting_approval: [OTHER] }));
    renderAt("/");
    await screen.findByRole("link", { name: "İş emri 2026-0002" });

    await user.selectOptions(screen.getByLabelText(/^Usta/), "-");

    expect(screen.getByText("1 açık iş · 0 gecikmede")).toBeVisible();
    expect(
      screen.getByRole("link", { name: "İş emri 2026-0002" }),
    ).toBeVisible();
  });
});
