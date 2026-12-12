import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { WorkshopCardOut } from "../../api/workorders";
import {
  json,
  mockApi,
  renderAt,
  SYNTHETIC_ME,
  SYNTHETIC_TECHNICIAN,
} from "../../test/api";

// Fiyatsız pano (FR-08, FR-24); sentetik kartlar.

const CARD: WorkshopCardOut = {
  work_order_id: 7,
  number: "2026-0001",
  plate: "34 ABC 123",
  plate_foreign: false,
  brand: "Fiat",
  model: "Egea",
  model_year: 2019,
  technician_name: "Ayşe Örnek",
  promised_at: "2026-10-22T14:30:00Z",
  late: false,
  mine: true,
};
const OTHER: WorkshopCardOut = {
  ...CARD,
  work_order_id: 8,
  number: "2026-0002",
  plate: "06 DEF 456",
  technician_name: "Hasan Örnek",
  mine: false,
};
const BOARD = {
  columns: [
    { status: "diagnosis", cards: [CARD] },
    { status: "in_progress", cards: [OTHER] },
  ],
};
const PRICE = /₺|\bTL\b|KDV|Ödenmedi|Ödendi/;

describe("Fiyatsız pano", () => {
  it("teknisyen panoyu salt okunur görür; yalnız kendi işini açar [FR-08]", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN),
      "GET /api/workshop-board": () => json(200, BOARD),
    });
    renderAt("/pano");

    const mine = await screen.findByRole("link", { name: "İş emri 2026-0001" });
    expect(mine).toHaveAttribute("href", "/islerim/7");
    expect(
      screen.queryByRole("link", { name: "İş emri 2026-0002" }),
    ).not.toBeInTheDocument();
    expect(screen.getByText("İş emri 2026-0002")).toBeVisible();
    expect(document.body.textContent).not.toMatch(PRICE);
    expect(screen.getByRole("link", { name: "Pano" })).toBeVisible();
  });

  it("TV modunda düğme ve tutar yoktur [FR-24]", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      "GET /api/workshop-board": () => json(200, BOARD),
    });
    renderAt("/pano/tv");

    const region = await screen.findByRole("region", { name: /^İşlemde/ });
    expect(within(region).getByText("06 DEF 456")).toBeVisible();
    expect(
      screen.getByText(/2 açık iş · 0 gecikmede · son yenileme/),
    ).toBeVisible();
    expect(screen.queryAllByRole("button")).toEqual([]);
    expect(screen.queryAllByRole("link")).toEqual([]);
    expect(document.body.textContent).not.toMatch(PRICE);
  });
});
