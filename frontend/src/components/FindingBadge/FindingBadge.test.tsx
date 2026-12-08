import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { FindingColor } from "../../labels";
import { FindingBadge } from "./FindingBadge";

// Beklenen metinler BR-13'ten: yeşil "sorun yok", sarı "yakında", kırmızı "hemen".
const cases: [FindingColor, string][] = [
  ["ok", "Yeşil · sorun yok"],
  ["soon", "Sarı · yakında"],
  ["urgent", "Kırmızı · hemen"],
];

describe("FindingBadge [BR-13, NFR-10]", () => {
  it.each(cases)("%s rengini '%s' metniyle gösterir", (color, label) => {
    render(<FindingBadge color={color} />);

    expect(screen.getByText(label)).toBeVisible();
  });
});
