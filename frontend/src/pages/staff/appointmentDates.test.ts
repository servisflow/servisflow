import { describe, expect, it } from "vitest";
import {
  addDays,
  clockOf,
  dayOf,
  dayTitle,
  hourRows,
  mondayOf,
  slotRows,
} from "./appointmentDates";

describe("Randevu takvimi tarihleri [BR-15, BR-19]", () => {
  it("anın günü ve saati İstanbul'a göredir", () => {
    // 20:30 UTC, İstanbul'da 23:30: aynı gün; 21:00 UTC ertesi gün 00:00.
    expect(dayOf("2026-10-22T20:30:00Z")).toBe("2026-10-22");
    expect(clockOf("2026-10-22T20:30:00Z")).toBe("23:30");
    expect(dayOf("2026-10-22T21:00:00Z")).toBe("2026-10-23");
  });

  it("gün aritmetiği ay ve yıl sınırını geçer; hafta pazartesiden başlar", () => {
    expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
    expect(addDays("2026-03-01", -1)).toBe("2026-02-28");
    expect(mondayOf("2026-12-13")).toBe("2026-12-07"); // pazar
    expect(mondayOf("2026-12-07")).toBe("2026-12-07");
    expect(dayTitle("2026-12-07")).toBe("Pazartesi · 07.12.2026");
  });

  it("satırlar 08:00–17:30; dışarıdaki randevu aralığı genişletir", () => {
    const rows = slotRows([]);
    expect(rows[0]).toBe(8 * 60);
    expect(rows.at(-1)).toBe(17 * 60 + 30);
    expect(rows).toHaveLength(20);
    expect(slotRows(["07:30", "23:30"]).at(-1)).toBe(23 * 60 + 30);
    expect(slotRows(["07:30"])[0]).toBe(7 * 60 + 30);
    expect(hourRows(["19:30"]).at(-1)).toBe(19);
  });
});
