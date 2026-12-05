import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { ApprovalStatus } from "../../labels";
import { ApprovalBadge } from "./ApprovalBadge";

// Beklenen adlar BR-09'daki kalem durumlarından alındı.
const cases: [ApprovalStatus, string][] = [
  ["proposed", "Önerildi"],
  ["approved", "Onaylandı"],
  ["deferred", "Ertelendi"],
];

describe("ApprovalBadge [BR-09, NFR-10]", () => {
  it.each(cases)("%s durumunu '%s' metniyle gösterir", (status, label) => {
    render(<ApprovalBadge status={status} />);

    expect(screen.getByText(label)).toBeVisible();
  });
});
