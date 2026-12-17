import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { FindingColor } from "../../labels";
import { FindingIndicator } from "./FindingIndicator";

// Beklenen metinler BR-13'ten: yeşil "sorun yok", sarı "yakında", kırmızı "hemen".
const cases: [FindingColor, string][] = [
  ["ok", "Yeşil · sorun yok"],
  ["soon", "Sarı · yakında"],
  ["urgent", "Kırmızı · hemen"],
];

describe("FindingIndicator [BR-13, NFR-10]", () => {
  it.each(cases)("%s düzeyini '%s' metniyle gösterir", (level, label) => {
    render(<FindingIndicator level={level} />);

    expect(screen.getByText(label)).toBeVisible();
  });
});
