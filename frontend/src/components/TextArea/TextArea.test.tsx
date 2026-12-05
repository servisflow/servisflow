import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { TextArea } from "./TextArea";

describe("TextArea [NFR-10]", () => {
  it("etiket alanın adıdır; satır sonu yazılabilir", async () => {
    render(<TextArea label="Şikâyet" />);
    const input = screen.getByRole("textbox", { name: "Şikâyet" });

    await userEvent.type(input, "Fren sesi.{Enter}Klima soğutmuyor.");

    expect(input).toHaveValue("Fren sesi.\nKlima soğutmuyor.");
    expect(input).not.toHaveAttribute("aria-invalid");
  });

  it("yardım metni açıklamadır; hata onun yerini alır ve alanı geçersiz işaretler", () => {
    const { rerender } = render(
      <TextArea label="Şikâyet" helper="Müşterinin sözleriyle." />,
    );
    const input = screen.getByRole("textbox", { name: "Şikâyet" });
    expect(input).toHaveAccessibleDescription("Müşterinin sözleriyle.");

    rerender(
      <TextArea
        label="Şikâyet"
        helper="Müşterinin sözleriyle."
        errorText="Şikâyet 1–1000 karakter olmalıdır."
      />,
    );

    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription(
      "Şikâyet 1–1000 karakter olmalıdır.",
    );
  });
});
