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

  it("yardım metni açıklamadır; hata onun yerini alır, kutuyu geçersiz işaretler ve seçim değişince kalkar", async () => {
    render(
      <Select
        label="Teknisyen"
        options={ROLES}
        helper="İşi yapacak kişi."
        errorText="Bir teknisyen seçin."
      />,
    );
    const select = screen.getByRole("combobox", { name: "Teknisyen" });
    expect(select).toHaveAttribute("aria-invalid", "true");
    expect(select).toHaveAccessibleDescription("Bir teknisyen seçin.");
    expect(screen.queryByText("İşi yapacak kişi.")).not.toBeInTheDocument();

    await userEvent.selectOptions(select, "Teknisyen");

    expect(select).not.toHaveAttribute("aria-invalid");
    expect(select).toHaveAccessibleDescription("İşi yapacak kişi.");
  });

  it("gizli etiket yine erişilebilir addır", () => {
    render(<Select label="Rol: Deneme Kişi" options={ROLES} hideLabel />);

    expect(
      screen.getByRole("combobox", { name: "Rol: Deneme Kişi" }),
    ).toBeInTheDocument();
  });
});
