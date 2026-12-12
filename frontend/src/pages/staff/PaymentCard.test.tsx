import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { DeliveryOut } from "../../api/delivery";
import type { PaymentsOut } from "../../api/payments";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_ME,
} from "../../test/api";
import { PART_LINE } from "../../test/workOrders";

// Sentetik tahsilat verisi; kişi ve tutar uydurmadır (NFR-12).

const PATH = "/api/work-orders/7/payments";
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
  deferred: [],
  totals: { net_kurus: 400_000, vat_kurus: 80_000, total_kurus: 480_000 },
  slip: null,
};

const balance = (paid: number) => ({
  total_kurus: 480_000,
  paid_kurus: paid,
  balance_kurus: 480_000 - paid,
  status:
    paid === 0
      ? ("unpaid" as const)
      : paid < 480_000
        ? ("partial" as const)
        : ("paid" as const),
});

const EMPTY: PaymentsOut = {
  work_order_id: 7,
  balance: balance(0),
  payments: [],
};

const CASH = {
  id: 1,
  method: "cash" as const,
  amount_kurus: 200_000,
  due_date: null,
  reverses_id: null,
  reversed_by_id: null,
  reason: null,
  recorded_by_name: "Murat Kaya",
  recorded_at: "2026-12-09T09:00:00Z",
};

const PARTIAL: PaymentsOut = {
  ...EMPTY,
  balance: balance(200_000),
  payments: [CASH],
};

function handlers(me: object = SYNTHETIC_ME) {
  return {
    "GET /api/auth/me": () => json(200, me),
    "GET /api/work-orders/7/delivery": () => json(200, READY),
  };
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("Tahsilat kartı [FR-17, BR-17, BR-18, KT-4]", () => {
  it("toplam, ödenen, kalan ve ödeme durumu; kısmi tahsilat kaydedilir", async () => {
    const user = userEvent.setup();
    const fetchMock = mockApi({
      ...handlers(),
      [`GET ${PATH}`]: () => json(200, EMPTY),
      [`POST ${PATH}`]: () => json(201, PARTIAL),
    });
    renderAt("/is-emirleri/7/teslim");

    expect(await screen.findByText("Ödenmedi")).toBeVisible();
    const amount = screen.getByLabelText(/^Tahsil edilen tutar/, {
      selector: "input",
    });
    expect(amount).toHaveValue("4.800,00");
    await user.clear(amount);
    await user.type(amount, "2.000,00");
    await user.click(screen.getByRole("button", { name: "Tahsilat al" }));

    expect(await screen.findByText("Kısmi ödendi")).toBeVisible();
    expect(
      JSON.parse(String(sentRequest(fetchMock, "POST", PATH)?.body)),
    ).toEqual({ method: "cash", amount_try: "2000.00", due_date: null });
    expect(screen.getByRole("list", { name: "Tahsilatlar" })).toHaveTextContent(
      "Nakit",
    );
  });

  it("kartın alanları kapanış formuna değil tahsilat formuna bağlıdır", async () => {
    const user = userEvent.setup();
    const fetchMock = mockApi({
      ...handlers(),
      [`GET ${PATH}`]: () => json(200, EMPTY),
    });
    renderAt("/is-emirleri/7/teslim");
    const amount = (await screen.findByLabelText(/^Tahsil edilen tutar/, {
      selector: "input",
    })) as HTMLInputElement;
    // Tarayıcıda Enter alanın form sahibini gönderir; sahip tahsilat formudur.
    expect(amount.form).toHaveAccessibleName("Tahsilat al");
    expect(screen.getByLabelText("Yöntem")).toHaveProperty("form", amount.form);
    await user.type(amount, "{Enter}");
    expect(
      sentRequest(fetchMock, "POST", "/api/work-orders/7/close"),
    ).toBeUndefined();
  });

  it("çek/senette vade alanı açılır; sunucunun alan hatası alanın altında", async () => {
    const user = userEvent.setup();
    mockApi({
      ...handlers(),
      [`GET ${PATH}`]: () => json(200, EMPTY),
      [`POST ${PATH}`]: () =>
        json(400, {
          message: "Çek ya da senette vade tarihi zorunludur.",
          field: "due_date",
        }),
    });
    renderAt("/is-emirleri/7/teslim");
    await user.selectOptions(
      await screen.findByLabelText("Yöntem"),
      "Çek/senet",
    );
    expect(
      screen.getByLabelText(/^Vade tarihi/, { selector: "input" }),
    ).toBeVisible();
    await user.click(screen.getByRole("button", { name: "Tahsilat al" }));
    expect(
      await screen.findByText("Çek ya da senette vade tarihi zorunludur."),
    ).toBeVisible();
  });

  it("ters kayıt yalnız ters kayıt yetkisi olana görünür", async () => {
    mockApi({
      ...handlers(),
      [`GET ${PATH}`]: () => json(200, PARTIAL),
    });
    renderAt("/is-emirleri/7/teslim");
    expect(await screen.findByText("Kısmi ödendi")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Ters kayıt" })).toBeNull();
  });

  it("servis sahibi gerekçeyle ters kayıt yapar; bakiye geri artar", async () => {
    const user = userEvent.setup();
    const owner = {
      ...SYNTHETIC_ME,
      role: "manager" as const,
      permissions: [...SYNTHETIC_ME.permissions, "reverse_payment"],
    };
    const reversed: PaymentsOut = {
      ...EMPTY,
      payments: [
        { ...CASH, reversed_by_id: 2 },
        { ...CASH, id: 2, reverses_id: 1, reason: "Yanlış tutar." },
      ],
    };
    const fetchMock = mockApi({
      ...handlers(owner),
      [`GET ${PATH}`]: () => json(200, PARTIAL),
      ["POST /api/payments/1/reversal"]: () => json(201, reversed),
    });
    renderAt("/is-emirleri/7/teslim");
    await user.click(await screen.findByRole("button", { name: "Ters kayıt" }));
    await user.type(
      screen.getByLabelText(/^Ters kayıt gerekçesi/, { selector: "input" }),
      "Yanlış tutar.",
    );
    await user.click(screen.getByRole("button", { name: "Ters kaydı kaydet" }));
    expect(await screen.findByText("Ödenmedi")).toBeVisible();
    expect(
      JSON.parse(
        String(
          sentRequest(fetchMock, "POST", "/api/payments/1/reversal")?.body,
        ),
      ),
    ).toEqual({ reason: "Yanlış tutar." });
    expect(screen.getByRole("list", { name: "Tahsilatlar" })).toHaveTextContent(
      "Ters kayıt · Nakit",
    );
    expect(
      screen.getByLabelText(/^Tahsil edilen tutar/, { selector: "input" }),
    ).toHaveValue("4.800,00");
  });
});
