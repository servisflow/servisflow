import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it } from "vitest";
import { SegmentedControl } from "./SegmentedControl";

const OPTIONS = [
  { value: "person", label: "Kişi" },
  { value: "company", label: "Şirket" },
] as const;

function Harness() {
  const [value, setValue] = useState<"person" | "company">("person");
  return (
    <>
      <SegmentedControl
        legend="Tür"
        name="kind"
        options={OPTIONS}
        value={value}
        onChange={setValue}
      />
      <output>{value}</output>
    </>
  );
}

describe("SegmentedControl [NFR-10]", () => {
  it("seçenekler başlıklı bir radyo grubudur; seçilen değer bildirilir", async () => {
    render(<Harness />);
    const group = screen.getByRole("group", { name: "Tür" });
    expect(screen.getByRole("radio", { name: "Kişi" })).toBeChecked();

    await userEvent.click(screen.getByRole("radio", { name: "Şirket" }));

    expect(group).toContainElement(
      screen.getByRole("radio", { name: "Şirket" }),
    );
    expect(screen.getByRole("radio", { name: "Şirket" })).toBeChecked();
    expect(screen.getByRole("radio", { name: "Kişi" })).not.toBeChecked();
    expect(screen.getByRole("status")).toHaveTextContent("company");
  });

  it("ok tuşu seçimi değiştirir", async () => {
    render(<Harness />);
    await userEvent.click(screen.getByRole("radio", { name: "Kişi" }));

    await userEvent.keyboard("{ArrowRight}");

    expect(screen.getByRole("status")).toHaveTextContent("company");
  });
});
