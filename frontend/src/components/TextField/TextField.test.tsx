import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { TextField } from "./TextField";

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

  it("açıklama yokken alan hiçbir öğeye bağlanmaz", () => {
    render(<TextField label="Parola" type="password" />);

    expect(screen.getByLabelText("Parola")).not.toHaveAttribute(
      "aria-describedby",
    );
  });
});
