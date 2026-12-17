import { describe, expect, it } from "vitest";
import {
  durationText,
  hoursText,
  lateText,
  periodRange,
  rangeText,
} from "./reportFormat";

describe("Rapor dönemleri ve süreler [FR-20, BR-15]", () => {
  // 07.12.2026 Pazartesi 00:30 İstanbul = 06.12.2026 21:30 UTC.
  const now = new Date("2026-12-06T21:30:00Z");

  it("dönemler İstanbul gününe göredir", () => {
    expect(periodRange("today", now)).toEqual(["2026-12-07", "2026-12-07"]);
    expect(periodRange("week", now)).toEqual(["2026-12-07", "2026-12-13"]);
    expect(periodRange("month", now)).toEqual(["2026-12-01", "2026-12-31"]);
    expect(periodRange("month", new Date("2027-02-10T09:00:00Z"))).toEqual([
      "2027-02-01",
      "2027-02-28",
    ]);
    expect(rangeText(["2026-12-07", "2026-12-13"])).toBe(
      "07.12.2026 – 13.12.2026",
    );
  });

  it("süreler gün, saat ve dakikayla yazılır", () => {
    expect(durationText(2592)).toBe("1,8 gün");
    expect(durationText(1440)).toBe("1 gün");
    expect(durationText(150)).toBe("2 sa 30 dk");
    expect(durationText(120)).toBe("2 sa");
    expect(durationText(45)).toBe("45 dk");
    expect(durationText(0)).toBe("< 1 dk");
    expect(lateText(90)).toBe("1 sa 30 dk");
    expect(lateText(1500)).toBe("1 gün");
    expect(hoursText(650)).toBe("6,5 sa");
    expect(hoursText(400)).toBe("4 sa");
  });
});
