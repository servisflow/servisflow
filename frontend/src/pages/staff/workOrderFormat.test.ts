import { describe, expect, it } from "vitest";
import { formatDecimal, NUMBER_INVALID, parseNumber } from "./workOrderFormat";

describe("parseNumber: Türkçe sayı yazımı [BR-02]", () => {
  it.each([
    ["1.000", "1000"],
    ["12.345.678", "12345678"],
    ["1.250,5", "1250.5"],
    ["0,33", "0.33"],
    ["1500", "1500"],
    [" 2 ", "2"],
    ["", ""],
  ])("%j API'ye %j gider", (text, value) => {
    expect(parseNumber(text)).toEqual({ ok: true, value });
  });

  it.each(["1.5", "10.00", "1.0000", "1,000.5", "1,2,3", "1e1", "-1", ".5"])(
    "%j belirsizdir; alan hatası alır",
    (text) => {
      expect(parseNumber(text)).toEqual({ ok: false, error: NUMBER_INVALID });
    },
  );

  // "0.500" bin değil yarımdır; grup 0 ile başlarsa nokta binlik ayırıcı değildir.
  it.fails.each(["0.500", "0.050", "0.001", "00.500", "000.100"])(
    "%j: grup 0 ile başlar; belirsizdir, alan hatası alır",
    (text) => {
      expect(parseNumber(text)).toEqual({ ok: false, error: NUMBER_INVALID });
    },
  );

  it("okunan değer Türkçe yazılır", () => {
    expect(formatDecimal("1000")).toBe("1.000");
    expect(formatDecimal("1250.5")).toBe("1.250,5");
  });
});
