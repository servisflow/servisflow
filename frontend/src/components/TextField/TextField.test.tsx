import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it } from "vitest";
import { TextField } from "./TextField";

const SHORT = "Kullanıcı adı en az 3 karakter olmalıdır.";

/** Her gönderimde alana aynı hatayı veren form; alan denetimsizdir. */
function ErrorOnSubmit() {
  const [error, setError] = useState<string>();
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        setError(SHORT);
      }}
    >
      <TextField
        label="Kullanıcı adı"
        helper="En az 3 karakter"
        errorText={error}
      />
      <button type="submit">Kaydet</button>
    </form>
  );
}

describe("TextField [NFR-10]", () => {
  it("etiket alanın erişilebilir adıdır ve yazılan değer alanda görünür", async () => {
    render(<TextField label="Kullanıcı adı" />);
    const input = screen.getByRole("textbox", { name: "Kullanıcı adı" });

    await userEvent.type(input, "murat");

    expect(input).toHaveValue("murat");
    expect(input).not.toHaveAttribute("aria-invalid");
  });

  it("yardım metni alanın açıklamasıdır", () => {
    render(<TextField label="Kullanıcı adı" helper="En az 3 karakter" />);

    expect(
      screen.getByRole("textbox", { name: "Kullanıcı adı" }),
    ).toHaveAccessibleDescription("En az 3 karakter");
  });

  it("hatada alan geçersiz işaretlenir; hata metni ikonla görünür ve yardım metninin yerini alır", () => {
    render(
      <TextField
        label="Kullanıcı adı"
        helper="En az 3 karakter"
        errorText="Kullanıcı adı boş olamaz"
      />,
    );
    const input = screen.getByRole("textbox", { name: "Kullanıcı adı" });

    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription("Kullanıcı adı boş olamaz");
    expect(screen.queryByText("En az 3 karakter")).not.toBeInTheDocument();
    expect(
      screen.getByText("Kullanıcı adı boş olamaz").querySelector("svg"),
    ).not.toBeNull();
  });

  it("salt okunur alan klavyeyle odaklanır ama yazılanla değişmez", async () => {
    render(<TextField label="Plaka" defaultValue="34 ABC 123" readOnly />);
    const input = screen.getByRole("textbox", { name: "Plaka" });

    await userEvent.tab();
    expect(input).toHaveFocus();

    await userEvent.type(input, "9");
    expect(input).toHaveValue("34 ABC 123");
  });

  it("açıklama yokken alan hiçbir öğeye bağlanmaz", () => {
    render(<TextField label="Parola" type="password" />);

    expect(screen.getByLabelText("Parola")).not.toHaveAttribute(
      "aria-describedby",
    );
  });

  it("alan değişince hata kalkar ve yardım metni görünür; sonraki gönderim hatayı yeniden gösterir", async () => {
    render(<ErrorOnSubmit />);
    const input = screen.getByRole("textbox", { name: "Kullanıcı adı" });
    const save = screen.getByRole("button", { name: "Kaydet" });

    await userEvent.type(input, "ab");
    await userEvent.click(save);
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription(SHORT);

    await userEvent.type(input, "c");
    expect(input).not.toHaveAttribute("aria-invalid");
    expect(input).toHaveAccessibleDescription("En az 3 karakter");

    await userEvent.click(save);
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription(SHORT);
  });
});
