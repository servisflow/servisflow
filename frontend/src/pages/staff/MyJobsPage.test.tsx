import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { JobCardOut } from "../../api/jobs";
import { json, mockApi, renderAt, SYNTHETIC_TECHNICIAN } from "../../test/api";

// Sıralamayı sunucu yapar (FR-09); ekran gelen sırayı korur.
const CARDS: JobCardOut[] = [
  {
    work_order_id: 8,
    number: "2026-0002",
    status: "in_progress",
    plate: "06 DEF 456",
    plate_foreign: false,
    brand: "Renault",
    model: "Clio",
    model_year: null,
    promised_at: "2026-10-22T09:00:00Z",
    late: true,
  },
  {
    work_order_id: 7,
    number: "2026-0001",
    status: "diagnosis",
    plate: "34 ABC 123",
    plate_foreign: false,
    brand: "Fiat",
    model: "Egea",
    model_year: 2019,
    promised_at: null,
    late: false,
  },
];

describe("MyJobsPage [FR-09]", () => {
  it("işleri sunucunun sırasıyla, durum ve gecikmeyle gösterir", async () => {
    mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN),
      "GET /api/my-jobs": () => json(200, CARDS),
    });
    renderAt("/");

    const list = within(
      await screen.findByRole("list", { name: "İş listesi" }),
    );
    const links = list.getAllByRole("link");
    expect(links.map((link) => link.textContent)).toEqual([
      "İş emri 2026-0002",
      "İş emri 2026-0001",
    ]);
    expect(links[0]).toHaveAttribute("href", "/islerim/8");
    expect(list.getByText("İşlemde")).toBeVisible();
    expect(list.getByText(/· gecikti/)).toBeVisible();
    expect(list.getByText("Söz verilen zaman yok")).toBeVisible();
    expect(screen.getByText("2 iş · 1 gecikmede")).toBeVisible();
  });
});
