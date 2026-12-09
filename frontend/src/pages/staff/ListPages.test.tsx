import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { CustomerCard, WorkOrderPage } from "../../api/lists";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_ME,
} from "../../test/api";

// Sentetik liste verisi; kişi, plaka ve tutarlar uydurmadır (NFR-12).

const ME = { "GET /api/auth/me": () => json(200, SYNTHETIC_ME) };

const ROW = {
  id: 7,
  number: "2026-0412",
  status: "in_progress" as const,
  plate: "34 ABC 123",
  plate_foreign: false,
  vehicle: "Fiat Egea 2019",
  customer_id: 3,
  customer_name: "Elif Örnek",
  opened_at: "2026-12-01T09:00:00Z",
  promised_at: null,
  money: {
    total_kurus: 468_000,
    balance_kurus: 268_000,
    status: "partial" as const,
  },
};

const page = (rows: (typeof ROW)[], total: number, at = 1): WorkOrderPage => ({
  rows,
  total,
  page: at,
  page_size: 20,
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("İş emirleri listesi [FR-21]", () => {
  it("satırlar, ödeme durumu ve süzgeçle yeniden okuma", async () => {
    const user = userEvent.setup();
    const fetchMock = mockApi({
      ...ME,
      "GET /api/lists/work-orders?page=1": () => json(200, page([ROW], 21)),
      "GET /api/lists/work-orders?page=1&paid=partial": () =>
        json(200, page([ROW], 1)),
      "GET /api/lists/work-orders?page=2&paid=partial": () =>
        json(200, page([], 1, 2)),
    });
    renderAt("/is-emirleri");

    const table = await screen.findByRole("table", { name: "İş emirleri" });
    expect(
      within(table).getByRole("link", { name: "2026-0412" }),
    ).toHaveAttribute("href", "/is-emirleri/7");
    expect(within(table).getByText("Kısmi ödendi")).toBeVisible();
    expect(within(table).getByText("2.680,00 ₺")).toBeVisible();
    expect(screen.getByText("21 kayıt · Sayfa 1 / 2")).toBeVisible();

    await user.selectOptions(screen.getByLabelText("Ödeme"), "Kısmi ödendi");
    expect(await screen.findByText("1 kayıt · Sayfa 1 / 1")).toBeVisible();
    expect(screen.getByRole("button", { name: "Sonraki" })).toBeDisabled();
    expect(
      sentRequest(
        fetchMock,
        "GET",
        "/api/lists/work-orders?page=1&paid=partial",
      ),
    ).toBeDefined();
  });

  it("sonuç yoksa boş durum", async () => {
    mockApi({
      ...ME,
      "GET /api/lists/work-orders?page=1": () => json(200, page([], 0)),
    });
    renderAt("/is-emirleri");
    expect(
      await screen.findByRole("heading", {
        name: "Süzgeçlere uyan iş emri yok.",
      }),
    ).toBeVisible();
  });

  it("menüde listeler masa personeline görünür", async () => {
    mockApi({
      ...ME,
      "GET /api/lists/work-orders?page=1": () => json(200, page([], 0)),
    });
    renderAt("/is-emirleri");
    const menu = await screen.findByRole("navigation", { name: "Ana menü" });
    for (const name of ["İş emirleri", "Araçlar", "Müşteriler"]) {
      expect(within(menu).getByRole("link", { name })).toBeVisible();
    }
  });
});

const CARD: CustomerCard = {
  id: 3,
  full_name: "Elif Örnek",
  kind: "person",
  phone: "0532 111 22 33",
  phone_masked: "0532 *** ** 33",
  contact_consent: true,
  contact_consent_at: "2026-11-01T09:00:00Z",
  campaign_consent: false,
  campaign_consent_at: null,
  created_at: "2026-11-01T09:00:00Z",
  vehicles: [
    { id: 5, plate: "34 ABC 123", plate_foreign: false, vehicle: "Fiat Egea" },
  ],
  work_orders: [ROW],
  balance_kurus: 268_000,
  consent_history: [],
};

describe("Müşteri kartı [FR-22]", () => {
  it("bilgiler, araçlar, iş emirleri ve bakiye; izin değişimi kaydedilir", async () => {
    const user = userEvent.setup();
    const updated: CustomerCard = {
      ...CARD,
      campaign_consent: true,
      campaign_consent_at: "2026-12-10T09:00:00Z",
      consent_history: [
        { kind: "campaign", value: true, changed_at: "2026-12-10T09:00:00Z" },
      ],
    };
    const fetchMock = mockApi({
      ...ME,
      "GET /api/customers/3": () => json(200, CARD),
      "PUT /api/customers/3": () => json(200, updated),
    });
    renderAt("/musteriler/3");

    expect(await screen.findAllByText("2.680,00 ₺")).toHaveLength(2);
    expect(
      screen.getByRole("link", { name: "Araç kartı 34 ABC 123" }),
    ).toHaveAttribute("href", "/araclar/5");
    expect(screen.getByRole("link", { name: "2026-0412" })).toBeVisible();
    await user.click(screen.getByLabelText("Kampanya izni (İYS)"));
    await user.click(screen.getByRole("button", { name: "Kaydet" }));

    expect(
      await screen.findByText("Müşteri bilgisi kaydedildi."),
    ).toBeVisible();
    expect(screen.getByText(/Kampanya izni: verildi/)).toBeVisible();
    expect(
      JSON.parse(
        String(sentRequest(fetchMock, "PUT", "/api/customers/3")?.body),
      ),
    ).toEqual({
      full_name: "Elif Örnek",
      phone: "0532 111 22 33",
      contact_consent: true,
      campaign_consent: true,
    });
  });

  it("geçersiz telefon alanın altında hata gösterir", async () => {
    const user = userEvent.setup();
    mockApi({
      ...ME,
      "GET /api/customers/3": () => json(200, CARD),
      "PUT /api/customers/3": () =>
        json(400, {
          message: "Telefon 5 ile başlayan 10 haneli bir numara olmalıdır.",
          field: "phone",
        }),
    });
    renderAt("/musteriler/3");
    const phone = await screen.findByLabelText("Telefon", {
      selector: "input",
    });
    await user.clear(phone);
    await user.type(phone, "123");
    await user.click(screen.getByRole("button", { name: "Kaydet" }));
    expect(
      await screen.findByText(
        "Telefon 5 ile başlayan 10 haneli bir numara olmalıdır.",
      ),
    ).toBeVisible();
    expect(phone).toHaveAttribute("aria-invalid", "true");
  });
});
