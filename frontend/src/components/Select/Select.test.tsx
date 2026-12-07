import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { Select } from "./Select";

const ROLES = [
  { value: "advisor", label: "Danışman" },
  { value: "technician", label: "Teknisyen" },
];

describe("Select [NFR-10]", () => {
  it("etiket seçim kutusunun erişilebilir adıdır ve seçilen değer kutuda görünür", async () => {
    render(<Select label="Rol" options={ROLES} defaultValue="advisor" />);
    const select = screen.getByRole("combobox", { name: "Rol" });

    await userEvent.selectOptions(select, "Teknisyen");

    expect(select).toHaveValue("technician");
    expect(screen.getByText("Rol")).toBeVisible();
  });

  it("gizli etiket yine erişilebilir addır", () => {
    render(<Select label="Rol: Deneme Kişi" options={ROLES} hideLabel />);

    expect(
      screen.getByRole("combobox", { name: "Rol: Deneme Kişi" }),
    ).toBeInTheDocument();
  });
});
