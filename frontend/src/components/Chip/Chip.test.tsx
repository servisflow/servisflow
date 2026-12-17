import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Plus } from "lucide-react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { Chip } from "./Chip";

/** Seçimi kendi state'inde tutan filtre çipi. */
function ToggleableFilter() {
  const [selected, setSelected] = useState(false);
  return (
    <Chip
      kind="filter"
      label="Bekleyenler"
      selected={selected}
      onSelectedChange={setSelected}
    />
  );
}

describe("Chip [NFR-10]", () => {
  it("bilgi çipi etkileşimsiz bir metindir", () => {
    render(<Chip label="Ödenmedi" tone="danger" />);

    expect(screen.getByText("Ödenmedi")).toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("filtre çipi tıklanınca seçimi değişir ve aria-pressed bunu söyler", async () => {
    render(<ToggleableFilter />);
    const chip = screen.getByRole("button", { name: "Bekleyenler" });
    expect(chip).toHaveAttribute("aria-pressed", "false");

    await userEvent.click(chip);
    expect(chip).toHaveAttribute("aria-pressed", "true");

    await userEvent.keyboard("{Enter}");
    expect(chip).toHaveAttribute("aria-pressed", "false");
  });

  it("filtre çipi yeni seçimi geri çağrıya verir", async () => {
    const onSelectedChange = vi.fn();
    render(
      <Chip
        kind="filter"
        label="Bekleyenler"
        selected
        onSelectedChange={onSelectedChange}
      />,
    );

    await userEvent.click(screen.getByRole("button", { name: "Bekleyenler" }));

    expect(onSelectedChange).toHaveBeenCalledWith(false);
  });

  it("eylem çipi seçim taşımayan bir düğmedir ve eylemi başlatır", async () => {
    const onClick = vi.fn();
    render(
      <Chip kind="action" label="Kalem ekle" icon={Plus} onClick={onClick} />,
    );
    const chip = screen.getByRole("button", { name: "Kalem ekle" });

    await userEvent.click(chip);

    expect(chip).not.toHaveAttribute("aria-pressed");
    expect(onClick).toHaveBeenCalledTimes(1);
  });
});
