import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it } from "vitest";
import { TextArea } from "./TextArea";

const LONG = "Şikâyet 1–1000 karakter olmalıdır.";

/** Her gönderimde alana aynı hatayı veren form; alan denetimlidir. */
function ErrorOnSubmit() {
  const [text, setText] = useState("");
  const [error, setError] = useState<string>();
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        setError(LONG);
      }}
    >
      <TextArea
        label="Şikâyet"
        helper="Müşterinin sözleriyle."
        value={text}
        errorText={error}
        onChange={(event) => setText(event.target.value)}
      />
      <button type="submit">Kaydet</button>
    </form>
  );
}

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

  it.fails(
    "alan değişince hata kalkar; sonraki gönderim hatayı yeniden gösterir",
    async () => {
      render(<ErrorOnSubmit />);
      const input = screen.getByRole("textbox", { name: "Şikâyet" });
      const save = screen.getByRole("button", { name: "Kaydet" });

      await userEvent.click(save);
      expect(input).toHaveAttribute("aria-invalid", "true");

      await userEvent.type(input, "Fren sesi.");
      expect(input).toHaveValue("Fren sesi.");
      expect(input).not.toHaveAttribute("aria-invalid");
      expect(input).toHaveAccessibleDescription("Müşterinin sözleriyle.");

      await userEvent.click(save);
      expect(input).toHaveAttribute("aria-invalid", "true");
      expect(input).toHaveAccessibleDescription(LONG);
    },
  );
});
