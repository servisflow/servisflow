import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Stepper } from "./Stepper";

const STEPS = ["Araç", "Müşteri", "Şikâyet", "Onay"] as const;

describe("Stepper [NFR-10]", () => {
  it("adımlar sıralı bir listedir; şu anki adım aria-current taşır", () => {
    render(<Stepper label="Kabul adımları" steps={STEPS} current={2} />);
    const list = screen.getByRole("list", { name: "Kabul adımları" });
    const items = within(list).getAllByRole("listitem");

    expect(items).toHaveLength(4);
    expect(items[2]).toHaveAttribute("aria-current", "step");
    expect(
      items.filter((item) => item.hasAttribute("aria-current")),
    ).toHaveLength(1);
  });

  it("tamamlanan adımlar metinle de tamamlandı olarak işaretlenir", () => {
    render(<Stepper label="Kabul adımları" steps={STEPS} current={2} />);
    const items = screen.getAllByRole("listitem");

    expect(items.map((item) => item.textContent)).toEqual([
      "Araç tamamlandı",
      "Müşteri tamamlandı",
      "3Şikâyet",
      "4Onay",
    ]);
  });

  it("aralık dışı adım sırası ilk ya da son adıma çekilir", () => {
    const { rerender } = render(
      <Stepper label="Kabul adımları" steps={STEPS} current={9} />,
    );
    expect(screen.getAllByRole("listitem")[3]).toHaveAttribute(
      "aria-current",
      "step",
    );

    rerender(<Stepper label="Kabul adımları" steps={STEPS} current={-1} />);
    expect(screen.getAllByRole("listitem")[0]).toHaveAttribute(
      "aria-current",
      "step",
    );
  });

  it("compact düzende anlamı metin taşır", () => {
    render(
      <Stepper
        label="Kabul adımları"
        steps={STEPS}
        current={1}
        layout="compact"
      />,
    );
    const group = screen.getByRole("group", { name: "Kabul adımları" });

    expect(group).toHaveTextContent("Adım 2 / 4 Müşteri");
    expect(screen.queryByRole("list")).not.toBeInTheDocument();
  });
});
