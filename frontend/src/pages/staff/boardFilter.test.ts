import { describe, expect, it } from "vitest";
import { matches, type BoardFilters } from "./boardFilter";

const NOW = new Date("2026-12-10T09:00:00Z"); // perşembe, İstanbul 12:00
const card = (change = {}) => ({
  plate: "34 ABC 123",
  technician_name: "Hasan Örnek",
  promised_at: "2026-12-10T14:00:00Z",
  late: false,
  ...change,
});
const all: BoardFilters = { plate: "", technician: "", date: "all" };

describe("Pano süzgeçleri [FR-24]", () => {
  it("plaka yazımından bağımsız eşleşir; yalnız o aracın kartı kalır", () => {
    expect(matches(card(), { ...all, plate: "34abc" }, NOW)).toBe(true);
    expect(matches(card(), { ...all, plate: "34 ABC 1" }, NOW)).toBe(true);
    expect(matches(card(), { ...all, plate: "06" }, NOW)).toBe(false);
  });

  it("usta ve atanmamış süzgeci", () => {
    expect(matches(card(), { ...all, technician: "Hasan Örnek" }, NOW)).toBe(
      true,
    );
    expect(matches(card(), { ...all, technician: "Ayşe Örnek" }, NOW)).toBe(
      false,
    );
    expect(
      matches(
        card({ technician_name: null }),
        { ...all, technician: "-" },
        NOW,
      ),
    ).toBe(true);
    expect(matches(card(), { ...all, technician: "-" }, NOW)).toBe(false);
  });

  it("bugün gecikmişi de içerir; bu hafta pazara kadar; sözsüz kart günde yok", () => {
    const today = { ...all, date: "today" as const };
    const week = { ...all, date: "week" as const };
    expect(matches(card(), today, NOW)).toBe(true);
    expect(
      matches(card({ promised_at: "2026-12-08T09:00:00Z" }), today, NOW),
    ).toBe(true);
    expect(
      matches(card({ promised_at: "2026-12-11T09:00:00Z" }), today, NOW),
    ).toBe(false);
    expect(
      matches(card({ promised_at: "2026-12-13T18:00:00Z" }), week, NOW),
    ).toBe(true);
    expect(
      matches(card({ promised_at: "2026-12-14T09:00:00Z" }), week, NOW),
    ).toBe(false);
    expect(matches(card({ promised_at: null }), today, NOW)).toBe(false);
  });
});
