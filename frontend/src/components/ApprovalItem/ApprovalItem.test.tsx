import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ApprovalItem, type ApprovalItemLine } from "./ApprovalItem";

const PADS: ApprovalItemLine = {
  id: 41,
  description: "Ön fren balatalarının değişimi",
  price: "2.580,00 ₺",
  open: true,
  decision: undefined,
};

describe("ApprovalItem [FR-12]", () => {
  it("tek kalemli bulgu: renk, başlık, not, fotoğraf ve iki karar düğmesi", async () => {
    const onDecide = vi.fn();
    render(
      <ApprovalItem
        label="Bulgu 1"
        level="urgent"
        price="2.580,00 ₺"
        note="Balatalar 2 mm'ye inmiş."
        photos={[
          { src: "/p/1", alt: "Bulgu 1 fotoğraf 1", caption: "Fotoğraf 1" },
        ]}
        lines={[PADS]}
        onDecide={onDecide}
      />,
    );

    const card = within(screen.getByRole("region", { name: "Bulgu 1" }));
    expect(card.getByText("Kırmızı · hemen")).toBeVisible();
    expect(
      card.getByRole("heading", { name: "Ön fren balatalarının değişimi" }),
    ).toBeVisible();
    expect(card.getByText("2.580,00 ₺")).toBeVisible();
    expect(
      card.getByRole("img", { name: "Bulgu 1 fotoğraf 1" }),
    ).toHaveAttribute("src", "/p/1");
    const approve = card.getByRole("button", { name: /^Onayla:/ });
    expect(approve).toHaveAttribute("aria-pressed", "false");
    await userEvent.click(approve);
    expect(onDecide).toHaveBeenCalledWith(41, "approved");
    await userEvent.click(
      card.getByRole("button", { name: /^Şimdilik değil:/ }),
    );
    expect(onDecide).toHaveBeenLastCalledWith(41, "deferred");
  });

  it("seçili karar aria-pressed ve kart görünümüyle gösterilir", () => {
    const { rerender } = render(
      <ApprovalItem
        label="Bulgu 1"
        lines={[{ ...PADS, decision: "approved" }]}
      />,
    );
    const card = screen.getByRole("region", { name: "Bulgu 1" });
    expect(
      within(card).getByRole("button", { name: /^Onayla:/ }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(card).toHaveAttribute("data-state", "approved");

    rerender(
      <ApprovalItem
        label="Bulgu 1"
        lines={[{ ...PADS, decision: "deferred" }]}
      />,
    );
    expect(
      within(card).getByRole("button", { name: /^Şimdilik değil:/ }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(card).toHaveAttribute("data-state", "deferred");
  });

  it("çok kalemli kartta her kalemin tutarı ve düğmeleri; kayıtlı kalem rozetle", () => {
    render(
      <ApprovalItem
        label="Diğer öneriler"
        price="3.000,00 ₺"
        lines={[
          PADS,
          {
            id: 42,
            description: "Silecek takımı",
            price: "420,00 ₺",
            open: false,
            status: "approved",
          },
        ]}
      />,
    );

    const card = within(screen.getByRole("region", { name: "Diğer öneriler" }));
    expect(card.getByText("Diğer öneriler")).toBeVisible();
    expect(
      card.getByRole("group", {
        name: "Ön fren balatalarının değişimi için karar",
      }),
    ).toBeVisible();
    expect(card.getByText("420,00 ₺")).toBeVisible();
    expect(card.getByText("Onaylandı")).toBeVisible();
    expect(card.getAllByRole("button", { name: /^Onayla:/ })).toHaveLength(1);
  });

  it("kalemsiz bulgu düğmesiz görünür", () => {
    render(
      <ApprovalItem
        label="Bulgu 2"
        level="ok"
        note="Hidrolik normal."
        lines={[]}
      />,
    );

    const card = within(screen.getByRole("region", { name: "Bulgu 2" }));
    expect(card.getByText("Hidrolik normal.")).toBeVisible();
    expect(card.queryByRole("button")).not.toBeInTheDocument();
  });
});
