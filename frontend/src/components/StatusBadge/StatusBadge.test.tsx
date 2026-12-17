import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Status } from "../../labels";
import { StatusBadge } from "./StatusBadge";

// Beklenen adlar BR-12'nin durum adlarından ve tasarım sistemi envanterinden
// (06-tasarim-sistemi/envanter-ve-kapsam.md, "Durum değerleri") alındı.
const cases: [Status, string][] = [
  ["open", "Açık"],
  ["diagnosis", "Teşhis"],
  ["awaiting_approval", "Onay bekliyor"],
  ["in_progress", "İşlemde"],
  ["awaiting_parts", "Parça bekliyor"],
  ["ready", "Teslime hazır"],
  ["delivered", "Teslim edildi"],
  ["cancelled", "İptal"],
];

describe("StatusBadge [BR-12, NFR-10]", () => {
  it.each(cases)("%s durumunu '%s' metniyle gösterir", (status, label) => {
    render(<StatusBadge status={status} />);

    expect(screen.getByText(label)).toBeVisible();
  });
});
