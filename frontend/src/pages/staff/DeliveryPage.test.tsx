import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { DeliveryOut } from "../../api/delivery";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_CARD,
  SYNTHETIC_ME,
} from "../../test/api";
import { drawStroke, stubCanvas } from "../../test/canvas";
import { DETAIL, PART_LINE } from "../../test/workOrders";
import { RECEIVER_DECLARATION } from "./ReceiverDialog";

// Sentetik teslim verisi; kişi ve plaka uydurmadır (NFR-12).

const ME = { "GET /api/auth/me": () => json(200, SYNTHETIC_ME) };
const PATH = "/api/work-orders/7/delivery";
const CLOSE = "/api/work-orders/7/close";

const DEFERRED_LINE = {
  ...PART_LINE,
  id: 33,
  description: "Arka balata takımı",
  approval_status: "deferred" as const,
  approval_channel: "link" as const,
};

const READY: DeliveryOut = {
  work_order_id: 7,
  number: "2026-0412",
  status: "ready",
  plate: "34 ABC 123",
  plate_foreign: false,
  brand: "Fiat",
  model: "Egea",
  model_year: 2019,
  owner_name: "Elif Örnek",
  km_in: 84_200,
  proposed_count: 0,
  approved: [PART_LINE],
  deferred: [DEFERRED_LINE],
  totals: PART_LINE.amounts!,
  slip: null,
};

const DELIVERED: DeliveryOut = {
  ...READY,
  status: "delivered",
  slip: {
    id: 1,
    km_out: 84_270,
    received_by_name: "Elif Örnek",
    delivered_at: "2026-10-22T12:40:00Z",
    delivered_by_name: "Murat Kaya",
    totals: PART_LINE.amounts!,
    next_service_km: 99_200,
    next_service_date: "2027-03-12",
  },
};

function checklistItem(title: string) {
  const list = screen.getByRole("list");
  return within(list)
    .getByText(title, { exact: false })
    .closest("li") as HTMLElement;
}

const closeButton = () =>
  screen.getByRole("button", { name: "İşi kapat ve teslim et" });

async function sign(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole("button", { name: "İmza al" }));
  const dialog = screen.getByRole("dialog", { name: "Teslim alan imzası" });
  await user.type(
    within(dialog).getByLabelText(/Teslim alanın adı soyadı/),
    "Elif Örnek",
  );
  drawStroke(within(dialog).getByRole("img", { name: /İmza alanı/ }));
  await user.click(within(dialog).getByLabelText(RECEIVER_DECLARATION));
  await user.click(
    within(dialog).getByRole("button", { name: "İmzayı kaydet" }),
  );
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("DeliveryPage [FR-14, BR-14, KT-3]", () => {
  it("kontrol listesi KT-3 maddelerini gösterir; eksik varken kapatma kapalıdır", async () => {
    mockApi({ ...ME, [`GET ${PATH}`]: () => json(200, READY) });
    renderAt("/is-emirleri/7/teslim");

    expect(await screen.findByText("Kapanış kontrolü")).toBeVisible();
    expect(checklistItem("Durum Teslime hazır")).toHaveTextContent("(tamam)");
    expect(checklistItem("Tüm kalemler kararlı")).toHaveTextContent(
      "1 onaylandı · 1 ertelendi",
    );
    expect(checklistItem("Çıkış km girildi")).toHaveTextContent("(eksik)");
    expect(checklistItem("Teslim alanın adı")).toHaveTextContent("(eksik)");
    expect(
      screen.getByText("2 kontrol eksik: çıkış km, teslim alan imzası"),
    ).toBeVisible();
    expect(closeButton()).toBeDisabled();
  });

  it("çıkış km giriş km'sinden küçükse madde eksik kalır; eşitse tamamdır [BR-14]", async () => {
    const user = userEvent.setup();
    mockApi({ ...ME, [`GET ${PATH}`]: () => json(200, READY) });
    renderAt("/is-emirleri/7/teslim");

    const km = await screen.findByLabelText(/^Çıkış km/, { selector: "input" });
    await user.type(km, "84.199");
    expect(checklistItem("Çıkış km girildi")).toHaveTextContent("(eksik)");
    await user.clear(km);
    await user.type(km, "84.200");
    expect(checklistItem("Çıkış km girildi")).toHaveTextContent(
      "(tamam)84.200 km",
    );
  });

  it("önerilen kalem ve Teslime hazır olmayan durum eksik madde olarak görünür", async () => {
    mockApi({
      ...ME,
      [`GET ${PATH}`]: () =>
        json(200, { ...READY, status: "in_progress", proposed_count: 2 }),
    });
    renderAt("/is-emirleri/7/teslim");

    expect(
      await screen.findByText("2 önerilen kalem karar bekliyor"),
    ).toBeVisible();
    expect(checklistItem("Durum Teslime hazır")).toHaveTextContent(
      "Şu anki durum: İşlemde",
    );
    expect(screen.getByRole("link", { name: "İş emrine git" })).toHaveAttribute(
      "href",
      "/is-emirleri/7",
    );
    expect(screen.getByText(/^4 kontrol eksik/)).toBeVisible();
  });

  it("imza, km ve sonraki bakımla kapatır; fiş görünür [FR-14, FR-19, FR-32]", async () => {
    stubCanvas();
    const user = userEvent.setup();
    const fetchMock = mockApi({
      ...ME,
      [`GET ${PATH}`]: () => json(200, READY),
      [`POST ${CLOSE}`]: () => json(200, DELIVERED),
    });
    renderAt("/is-emirleri/7/teslim");

    await user.type(
      await screen.findByLabelText(/^Çıkış km/, { selector: "input" }),
      "84.270",
    );
    await user.type(
      screen.getByLabelText(/^Sonraki bakım km/, { selector: "input" }),
      "99.200",
    );
    await user.type(
      screen.getByLabelText(/^Sonraki bakım tarihi/, { selector: "input" }),
      "2027-03-12",
    );
    await sign(user);
    expect(checklistItem("Teslim alanın adı")).toHaveTextContent(
      "Elif Örnek · imzaladı",
    );
    expect(screen.getByText("Kontroller tamam.")).toBeVisible();
    await user.click(closeButton());

    expect(
      await screen.findByRole("heading", { name: "Servis fişi · 2026-0412" }),
    ).toBeVisible();
    const sent = sentRequest(fetchMock, "POST", CLOSE);
    expect(JSON.parse(String(sent?.body))).toEqual({
      km_out: 84_270,
      received_by_name: "Elif Örnek",
      declaration_accepted: true,
      signature_png_base64: "iVBORw0KGgoAAAANSUhEUg==",
      next_service_km: 99_200,
      next_service_date: "2027-03-12",
    });
    expect(
      screen.getByRole("img", { name: "Elif Örnek imzası" }),
    ).toHaveAttribute("src", "/api/work-orders/7/slip/signature");
    expect(
      screen.queryByRole("button", { name: "İşi kapat ve teslim et" }),
    ).toBeNull();
  });

  it("sunucunun alan hatası alanın altında görünür [BR-26]", async () => {
    stubCanvas();
    const user = userEvent.setup();
    mockApi({
      ...ME,
      [`GET ${PATH}`]: () => json(200, READY),
      [`POST ${CLOSE}`]: () =>
        json(400, {
          message: "Sonraki bakım tarihi teslim gününden sonra olmalıdır.",
          field: "next_service_date",
        }),
    });
    renderAt("/is-emirleri/7/teslim");

    await user.type(
      await screen.findByLabelText(/^Çıkış km/, { selector: "input" }),
      "84270",
    );
    await user.type(
      screen.getByLabelText(/^Sonraki bakım tarihi/, { selector: "input" }),
      "2026-10-22",
    );
    await sign(user);
    await user.click(closeButton());

    expect(
      await screen.findByText(
        "Sonraki bakım tarihi teslim gününden sonra olmalıdır.",
      ),
    ).toBeVisible();
    expect(
      screen.getByLabelText(/^Sonraki bakım tarihi/, { selector: "input" }),
    ).toHaveAttribute("aria-invalid", "true");
  });

  it("başka sekmede teslim edildiyse (409) sayfa kayıtlı fişi yükler", async () => {
    stubCanvas();
    const user = userEvent.setup();
    let delivered = false;
    mockApi({
      ...ME,
      [`GET ${PATH}`]: () => json(200, delivered ? DELIVERED : READY),
      [`POST ${CLOSE}`]: () => {
        delivered = true;
        return json(409, { message: "Bu iş emri zaten teslim edildi." });
      },
    });
    renderAt("/is-emirleri/7/teslim");

    await user.type(
      await screen.findByLabelText(/^Çıkış km/, { selector: "input" }),
      "84270",
    );
    await sign(user);
    await user.click(closeButton());

    expect(
      await screen.findByRole("heading", { name: "Servis fişi · 2026-0412" }),
    ).toBeVisible();
  });

  it("teslim edilmiş iş emrinde kayıtlı fiş, sonraki bakım ve ertelenenler görünür", async () => {
    mockApi({ ...ME, [`GET ${PATH}`]: () => json(200, DELIVERED) });
    renderAt("/is-emirleri/7/teslim");

    const slip = await screen.findByRole("region", {
      name: "Servis fişi · 2026-0412",
    });
    expect(
      within(slip).getByText("Çıkış km").nextElementSibling,
    ).toHaveTextContent("84.270 km");
    expect(
      within(slip).getByText("Sonraki bakım tarihi").nextElementSibling,
    ).toHaveTextContent("12.03.2027");
    expect(
      within(slip).getByText("Toplam (KDV dahil)").nextElementSibling,
    ).toHaveTextContent("2.880,00 ₺");
    expect(
      within(slip).getByText(/Ertelenen: Arka balata takımı/),
    ).toBeVisible();
    expect(within(slip).getByRole("button", { name: "Yazdır" })).toBeVisible();
  });
});

describe("Teslim bağlantıları [FR-14, FR-15, FR-32]", () => {
  it("Teslime hazır iş emrinde Teslim et kapanış ekranına gider", async () => {
    mockApi({
      ...ME,
      "GET /api/work-orders/7": () => json(200, { ...DETAIL, status: "ready" }),
      "GET /api/work-orders/7/intake": () =>
        json(200, {
          id: 1,
          km_in: 84_200,
          km_reason: null,
          complaint: "Frenlerden ses geliyor.",
          handed_over_by: "Elif Örnek",
          handed_over_at: "2026-10-22T07:00:00Z",
          received_by: "Murat Kaya",
          photos: [],
        }),
    });
    renderAt("/is-emirleri/7");

    expect(
      await screen.findByRole("link", { name: "Teslim et" }),
    ).toHaveAttribute("href", "/is-emirleri/7/teslim");
  });

  it("araç kartında sonraki bakım görünür", async () => {
    mockApi({
      ...ME,
      "GET /api/vehicles/5": () =>
        json(200, {
          ...SYNTHETIC_CARD,
          next_service_km: 99_200,
          next_service_date: "2027-03-12",
        }),
    });
    renderAt("/araclar/5");

    expect(
      (await screen.findByText("Sonraki bakım", { selector: "dt" }))
        .nextElementSibling,
    ).toHaveTextContent("99.200 km ya da 12.03.2027");
  });
});

describe("Kapanış inceleme bulguları [BR-14, KT-3]", () => {
  it("imza penceresinde Enter kapanışı göndermez", async () => {
    stubCanvas();
    const user = userEvent.setup();
    const fetchMock = mockApi({
      ...ME,
      [`GET ${PATH}`]: () => json(200, READY),
      [`POST ${CLOSE}`]: () => json(200, DELIVERED),
    });
    renderAt("/is-emirleri/7/teslim");
    await user.type(
      await screen.findByLabelText(/^Çıkış km/, { selector: "input" }),
      "84.270",
    );
    await sign(user);
    await user.click(screen.getByRole("button", { name: "Yeniden imzala" }));
    const dialog = screen.getByRole("dialog", { name: "Teslim alan imzası" });
    await user.type(
      within(dialog).getByLabelText(/Teslim alanın adı soyadı/),
      "x{Enter}",
    );
    expect(sentRequest(fetchMock, "POST", CLOSE)).toBeUndefined();
  });

  it("yazım hatalı km yazarken hata görünür kalır", async () => {
    const user = userEvent.setup();
    mockApi({ ...ME, [`GET ${PATH}`]: () => json(200, READY) });
    renderAt("/is-emirleri/7/teslim");
    const next = await screen.findByLabelText(/^Sonraki bakım km/, {
      selector: "input",
    });
    await user.type(next, "99,200");
    expect(next).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByText("Km'yi rakamla yazın (ör. 84.270).")).toBeVisible();
  });

  it("adresteki kimlik 07 olsa da kapanıştan sonra fiş görünür", async () => {
    stubCanvas();
    const user = userEvent.setup();
    mockApi({
      ...ME,
      ["GET /api/work-orders/07/delivery"]: () => json(200, READY),
      [`POST ${CLOSE}`]: () => json(200, DELIVERED),
    });
    renderAt("/is-emirleri/07/teslim");
    await user.type(
      await screen.findByLabelText(/^Çıkış km/, { selector: "input" }),
      "84.270",
    );
    await sign(user);
    await user.click(closeButton());
    expect(
      await screen.findByRole("heading", { name: "Servis fişi · 2026-0412" }),
    ).toBeVisible();
  });
});
