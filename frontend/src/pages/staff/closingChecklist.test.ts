import { describe, expect, it } from "vitest";
import { parseKm } from "./closingChecklist";

describe("parseKm [BR-08, BR-14]", () => {
  it("Türkçe binlik yazımı okur, boşu boş bırakır", () => {
    expect(parseKm("84.270")).toBe(84_270);
    expect(parseKm("84270")).toBe(84_270);
    expect(parseKm(" ")).toBeNull();
  });

  it("0 ile başlayan grubu, ondalığı ve taşan sayıyı reddeder", () => {
    expect(parseKm("0.500")).toBeNaN();
    expect(parseKm("84,2")).toBeNaN();
    expect(parseKm("1.5")).toBeNaN();
    expect(parseKm("9".repeat(310))).toBeNaN();
  });
});
