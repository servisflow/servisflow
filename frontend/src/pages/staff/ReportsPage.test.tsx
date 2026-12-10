import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { DashboardOut } from "../../api/reports";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_ME,
} from "../../test/api";

// Sentetik rapor; kişi ve tutar uydurmadır (NFR-12). Saat 07.12.2026 11:40
// İstanbul (pazartesi).

const WEEK = "/api/reports/dashboard?start=2026-12-07&end=2026-12-13";
const TODAY = "/api/reports/dashboard?start=2026-12-07&end=2026-12-07";
const MANAGER = {
  "GET /api/auth/me": () =>
    json(200, {
      ...SYNTHETIC_ME,
      role: "manager",
      permissions: [...SYNTHETIC_ME.permissions, "view_reports"],
    }),
};

const days = (values: number[]) =>
  values.map((total_kurus, i) => ({
    day: `2026-12-${String(7 + i).padStart(2, "0")}`,
    total_kurus,
  }));

const REPORT: DashboardOut = {
  start: "2026-12-07",
  end: "2026-12-13",
  revenue_kurus: 468_000,
  delivered_count: 1,
  previous_revenue_kurus: 0,
  open_count: 3,
  late_count: 1,
  average_delivery_minutes: 2592,
  approved_lines: 1,
  deferred_lines: 1,
  approval_percent: 50,
  receivable_kurus: 468_000,
  daily: days([468_000, 0, 0, 0, 0, 0, 0]),
  technicians: [
    { name: "Hasan Örnek", open_jobs: 2, labor_x100: 650 },
    { name: null, open_jobs: 1, labor_x100: 0 },
  ],
  late_jobs: [
    {
      work_order_id: 4,
      number: "2026-0004",
      plate: "34 GHT 319",
      plate_foreign: false,
      status: "in_progress",
      promised_at: "2026-12-07T07:00:00Z",
      late_minutes: 100,
    },
  ],
  open_balances: [
    {
      work_order_id: 1,
      number: "2026-0001",
      customer_id: 9,
      customer_name: "Aylin Örnek",
      balance_kurus: 468_000,
      days: 3,
    },
  ],
};

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date("2026-12-07T08:40:00Z"));
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe("Raporlar [FR-20, BR-27]", () => {
  it("bu haftanın sayıları, grafik değerleri ve tablolar görünür", async () => {
    mockApi({ ...MANAGER, [`GET ${WEEK}`]: () => json(200, REPORT) });
    renderAt("/raporlar");

    expect(
      await screen.findByText(/07\.12\.2026 – 13\.12\.2026 · son güncelleme/),
    ).toBeVisible();
    expect(screen.getAllByText("4.680,00 ₺").length).toBeGreaterThan(0);
    expect(screen.getByText("1 gecikti")).toBeVisible();
    expect(screen.getByText("1,8 gün")).toBeVisible();
    expect(screen.getByText("%50")).toBeVisible();
    expect(
      screen.getByText("Karar verilen 2 kalemden 1 onaylandı, 1 ertelendi"),
    ).toBeVisible();
    expect(screen.getByText("1 iş emri · en eskisi 3 gün")).toBeVisible();
    expect(screen.getByRole("link", { name: /Açık iş emri/ })).toHaveAttribute(
      "href",
      "/is-emirleri",
    );
    expect(screen.getByText("2 iş · 6,5 sa")).toBeVisible();
    expect(screen.getByText("1 iş teknisyen bekliyor")).toBeVisible();
    const late = screen.getByRole("table", { name: "Geciken işler" });
    expect(within(late).getByText("1 sa 40 dk")).toBeVisible();
    const balances = screen.getByRole("table", { name: "Açık bakiyeler" });
    expect(
      within(balances).getByRole("link", { name: "Aylin Örnek" }),
    ).toHaveAttribute("href", "/musteriler/9");
  });

  it("karar yoksa onay oranı — yazar; 0 yazmaz [UC-10 3a]", async () => {
    mockApi({
      ...MANAGER,
      [`GET ${WEEK}`]: () =>
        json(200, {
          ...REPORT,
          approved_lines: 0,
          deferred_lines: 0,
          approval_percent: null,
        }),
    });
    renderAt("/raporlar");

    expect(
      await screen.findByText("Bu dönemde müşteri kararı yok"),
    ).toBeVisible();
    expect(screen.queryByText("%0")).not.toBeInTheDocument();
  });

  it("dönem değişince o dönemi ister", async () => {
    const user = userEvent.setup();
    const fetchMock = mockApi({
      ...MANAGER,
      [`GET ${WEEK}`]: () => json(200, REPORT),
      [`GET ${TODAY}`]: () =>
        json(200, { ...REPORT, end: "2026-12-07", daily: days([468_000]) }),
    });
    renderAt("/raporlar");
    await screen.findByText("1 gecikti");

    await user.click(screen.getByRole("radio", { name: "Bugün" }));

    expect(await screen.findByText(/^07\.12\.2026 · son/)).toBeVisible();
    expect(sentRequest(fetchMock, "GET", TODAY)).toBeDefined();
  });

  it("veri yoksa boş durum, hata olursa Yeniden dene", async () => {
    const user = userEvent.setup();
    let calls = 0;
    mockApi({
      ...MANAGER,
      [`GET ${WEEK}`]: () => {
        calls += 1;
        return calls === 1
          ? json(500, { message: "Beklenmeyen bir hata oluştu." })
          : json(200, {
              ...REPORT,
              revenue_kurus: 0,
              delivered_count: 0,
              open_count: 0,
              late_count: 0,
              receivable_kurus: 0,
              late_jobs: [],
              open_balances: [],
            });
      },
    });
    renderAt("/raporlar");

    expect(await screen.findByText("Rapor hesaplanamadı")).toBeVisible();
    await user.click(screen.getByRole("button", { name: "Yeniden dene" }));
    expect(await screen.findByText("Bu dönem için veri yok")).toBeVisible();
  });
});
