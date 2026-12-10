import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { VehicleHistory } from "../../api/vehicles";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_CARD,
  SYNTHETIC_ME,
} from "../../test/api";

// Araç kartı ekleri (FR-26); sentetik veri.

const HISTORY: VehicleHistory = {
  plates: [
    {
      plate: "34 ABC 123",
      plate_foreign: false,
      started_at: "2021-03-01T09:00:00Z",
      ended_at: null,
    },
    {
      plate: "06 TRK 245",
      plate_foreign: false,
      started_at: "2017-05-01T09:00:00Z",
      ended_at: "2021-03-01T09:00:00Z",
    },
  ],
  owners: [
    {
      customer_id: 12,
      full_name: "Elif Örnek",
      started_at: "2021-03-01T09:00:00Z",
      ended_at: null,
    },
  ],
  readings: [
    {
      km: 84_260,
      read_at: "2026-10-22T07:00:00Z",
      source: "intake",
      work_order_number: "2026-0001",
    },
  ],
};
const DEFERRED = {
  id: 41,
  kind: "part" as const,
  description: "Arka balata takımı",
  work_order_number: "2026-0001",
  deferred_at: "2026-10-22T09:00:00Z",
};

function api(card = SYNTHETIC_CARD, extra = {}) {
  return mockApi({
    "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
    "GET /api/vehicles/5": () => json(200, card),
    "GET /api/vehicles/5/history": () => json(200, HISTORY),
    ...extra,
  });
}

describe("Araç kartı ekleri [FR-26]", () => {
  it("plaka geçmişi başlangıç ve bitişle; plaka değiştirilir", async () => {
    const user = userEvent.setup();
    const fetchMock = api(SYNTHETIC_CARD, {
      "PUT /api/vehicles/5/plate": () => json(200, HISTORY),
    });
    renderAt("/araclar/5");

    await user.click(await screen.findByRole("tab", { name: "Plaka geçmişi" }));
    const list = await screen.findByRole("list", { name: "Plaka geçmişi" });
    expect(within(list).getByText("01.05.2017 → 01.03.2021")).toBeVisible();
    expect(within(list).getByText("01.03.2021 → bugün")).toBeVisible();

    await user.type(screen.getByLabelText(/^Yeni plaka/), "06 xyz 789");
    await user.click(screen.getByRole("button", { name: "Plakayı değiştir" }));

    expect(
      JSON.parse(
        String(sentRequest(fetchMock, "PUT", "/api/vehicles/5/plate")?.body),
      ),
    ).toEqual({ plate: "06 xyz 789", plate_foreign: false });
  });

  it("km geçmişi ve sahiplik sekmeleri", async () => {
    const user = userEvent.setup();
    api();
    renderAt("/araclar/5");

    await user.click(await screen.findByRole("tab", { name: "Km geçmişi" }));
    const km = await screen.findByRole("table", { name: "Km geçmişi" });
    expect(within(km).getByText("84.260 km")).toBeVisible();
    expect(within(km).getByText("Kabul")).toBeVisible();
    await user.click(screen.getByRole("tab", { name: "Sahiplik" }));
    expect(
      within(screen.getByRole("table", { name: "Sahiplik geçmişi" })).getByText(
        "Elif Örnek",
      ),
    ).toBeVisible();
  });

  it("ertelenen kalem açık iş emri yokken eklenemez", async () => {
    api({ ...SYNTHETIC_CARD, deferred_lines: [DEFERRED] });
    renderAt("/araclar/5");
    const button = await screen.findByRole("button", {
      name: "Yeni teklife ekle",
    });
    expect(button).toBeDisabled();
    expect(
      screen.getByText("Yeni teklife eklemek için önce kabul açın."),
    ).toBeVisible();
  });

  it("açık iş emri varken ertelenen kalem yeni teklife eklenir", async () => {
    const user = userEvent.setup();
    const fetchMock = api(
      {
        ...SYNTHETIC_CARD,
        deferred_lines: [DEFERRED],
        open_work_order: { id: 9, number: "2026-0009" },
      },
      {
        "POST /api/lines/41/copy": () => json(201, { id: 9 }),
        "GET /api/work-orders/9": () => json(404, { message: "Yok." }),
        "GET /api/work-orders/9/intake": () => json(404, { message: "Yok." }),
      },
    );
    const router = renderAt("/araclar/5");
    await user.click(
      await screen.findByRole("button", { name: "Yeni teklife ekle" }),
    );

    expect(sentRequest(fetchMock, "POST", "/api/lines/41/copy")).toBeDefined();
    await screen.findByText("Yok.");
    expect(router.state.location.pathname).toBe("/is-emirleri/9");
  });

  it("başlıkta Randevu ve Mesaj bağlantıları", async () => {
    api();
    renderAt("/araclar/5");
    expect(
      await screen.findByRole("link", { name: "Randevu" }),
    ).toHaveAttribute("href", "/randevular");
    expect(screen.getByRole("link", { name: "Mesaj" })).toHaveAttribute(
      "href",
      "https://wa.me/905550000001",
    );
  });
});
