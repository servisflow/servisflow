import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { DeliveryOut } from "../../api/delivery";
import type { InvoiceOut, InvoiceStateOut } from "../../api/invoices";
import type { PaymentsOut } from "../../api/payments";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_ME,
} from "../../test/api";
import { PART_LINE } from "../../test/workOrders";

// Sentetik fatura verisi; kişi, kimlik numarası ve tutar uydurmadır (NFR-12).

const STATE_PATH = "/api/work-orders/7/invoice";
const DELIVERED: DeliveryOut = {
  work_order_id: 7,
  number: "2026-0412",
  status: "delivered",
  plate: "34 ABC 123",
  plate_foreign: false,
  brand: "Fiat",
  model: "Egea",
  model_year: 2019,
  owner_name: "Elif Örnek",
  km_in: 84_200,
  proposed_count: 0,
  approved: [PART_LINE],
  deferred: [],
  totals: { net_kurus: 400_000, vat_kurus: 80_000, total_kurus: 480_000 },
  slip: {
    id: 1,
    km_out: 84_270,
    received_by_name: "Elif Örnek",
    delivered_at: "2026-12-10T12:40:00Z",
    delivered_by_name: "Murat Kaya",
    totals: PART_LINE.amounts!,
    next_service_km: null,
    next_service_date: null,
  },
};
const PAYMENTS: PaymentsOut = {
  work_order_id: 7,
  balance: {
    total_kurus: 480_000,
    paid_kurus: 480_000,
    balance_kurus: 0,
    status: "paid",
  },
  payments: [],
};
const INVOICE: InvoiceOut = {
  id: 3,
  work_order_id: 7,
  work_order_number: "2026-0412",
  plate: "34 ABC 123",
  plate_foreign: false,
  number: "SFA2026000000001",
  ettn: "5b0c3a1e-0000-4000-8000-000000000001",
  kind: "e_arsiv",
  status: "draft",
  seller_name: "Örnek Otomotiv Ltd. Şti.",
  buyer_name: "Elif Örnek",
  buyer_tax_id_masked: "1••••••••50",
  buyer_tax_office: null,
  total_net_kurus: 400_000,
  total_vat_kurus: 80_000,
  total_kurus: 480_000,
  issued_at: "2026-12-10T12:45:00Z",
  sent_at: null,
  error_message: null,
  lines: [],
};
const EMPTY: InvoiceStateOut = { invoice: null, billing: null, blocker: null };

function handlers(state: InvoiceStateOut) {
  return {
    "GET /api/auth/me": () =>
      json(200, {
        ...SYNTHETIC_ME,
        permissions: [...SYNTHETIC_ME.permissions, "issue_invoice"],
      }),
    "GET /api/work-orders/7/delivery": () => json(200, DELIVERED),
    "GET /api/work-orders/7/payments": () => json(200, PAYMENTS),
    [`GET ${STATE_PATH}`]: () => json(200, state),
  };
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("Fatura kartı [FR-18, BR-20, BR-21]", () => {
  it("alıcı girilir, taslak oluşur ve test modunda gönderilir", async () => {
    const user = userEvent.setup();
    const fetchMock = mockApi({
      ...handlers(EMPTY),
      [`POST ${STATE_PATH}`]: () =>
        json(200, { ...EMPTY, invoice: INVOICE } satisfies InvoiceStateOut),
      "POST /api/invoices/3/send": () =>
        json(200, { ...INVOICE, status: "sent" }),
    });
    renderAt("/is-emirleri/7/teslim");

    await user.type(
      await screen.findByLabelText(/^TCKN ya da VKN/, { selector: "input" }),
      "12345678950",
    );
    await user.type(
      screen.getByLabelText(/^Ad soyad ya da unvan/, { selector: "input" }),
      "Elif Örnek",
    );
    await user.click(screen.getByRole("button", { name: "Fatura oluştur" }));

    expect(await screen.findByText("Taslak")).toBeVisible();
    expect(screen.getByText("e-Arşiv")).toBeVisible();
    expect(screen.getByText("1••••••••50")).toBeVisible();
    expect(
      JSON.parse(String(sentRequest(fetchMock, "POST", STATE_PATH)?.body)),
    ).toEqual({
      buyer: { tax_id: "12345678950", title: "Elif Örnek", tax_office: null },
    });

    await user.click(screen.getByRole("button", { name: "Gönder" }));
    expect(await screen.findByText("Gönderildi (test)")).toBeVisible();
    expect(
      screen.queryByRole("button", { name: "Gönder" }),
    ).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "PDF'i aç" })).toHaveAttribute(
      "href",
      "/api/invoices/3/pdf",
    );
  });

  it("geçersiz kimlik numarası alanın altında görünür [BR-20]", async () => {
    const user = userEvent.setup();
    const message =
      "TCKN 11, VKN 10 haneli olmalı ve denetim basamağı tutmalıdır.";
    mockApi({
      ...handlers(EMPTY),
      [`POST ${STATE_PATH}`]: () => json(400, { message, field: "tax_id" }),
    });
    renderAt("/is-emirleri/7/teslim");

    await user.type(
      await screen.findByLabelText(/^TCKN ya da VKN/, { selector: "input" }),
      "12345678951",
    );
    await user.click(screen.getByRole("button", { name: "Fatura oluştur" }));

    expect(await screen.findByText(message)).toBeVisible();
  });

  it("kayıtlı alıcı maskeli görünür ve onunla oluşturulur", async () => {
    const user = userEvent.setup();
    const fetchMock = mockApi({
      ...handlers({
        ...EMPTY,
        billing: {
          tax_id_masked: "1••••••••50",
          is_company: false,
          title: "Elif Örnek",
          tax_office: null,
        },
      }),
      [`POST ${STATE_PATH}`]: () =>
        json(200, { ...EMPTY, invoice: INVOICE } satisfies InvoiceStateOut),
    });
    renderAt("/is-emirleri/7/teslim");

    expect(await screen.findByText("1••••••••50")).toBeVisible();
    await user.click(screen.getByRole("button", { name: "Fatura oluştur" }));

    expect(await screen.findByText("Taslak")).toBeVisible();
    expect(
      JSON.parse(String(sentRequest(fetchMock, "POST", STATE_PATH)?.body)),
    ).toEqual({ buyer: null });
  });

  it("Hata'daki fatura hata metnini gösterir ve yeniden gönderilir [UC-09 7a]", async () => {
    mockApi(
      handlers({
        ...EMPTY,
        invoice: {
          ...INVOICE,
          status: "error",
          error_message: "Alıcının kimlik numarası doğrulanamadı (test modu).",
        },
      }),
    );
    renderAt("/is-emirleri/7/teslim");

    expect(
      await screen.findByText(
        "Alıcının kimlik numarası doğrulanamadı (test modu).",
      ),
    ).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Yeniden gönder" }),
    ).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Alıcıyı düzelt" }),
    ).toBeVisible();
  });

  it("servisin fatura bilgisi eksikse neden ve Ayarlar bağlantısı görünür [UC-09 4b]", async () => {
    const blocker =
      "Servisin fatura bilgisi eksik: unvan, VKN, vergi dairesi ve seri öneki Ayarlar'da girilmelidir.";
    mockApi(handlers({ ...EMPTY, blocker }));
    renderAt("/is-emirleri/7/teslim");

    expect(await screen.findByText(blocker)).toBeVisible();
    expect(screen.getByRole("link", { name: "Ayarlar" })).toHaveAttribute(
      "href",
      "/ayarlar",
    );
  });
});
