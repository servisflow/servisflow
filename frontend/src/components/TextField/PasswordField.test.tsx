import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { PasswordField } from "./PasswordField";

describe("PasswordField [NFR-10]", () => {
  it("parola gizli başlar; göz düğmesi gösterir ve yeniden gizler", async () => {
    render(<PasswordField label="Parola" name="password" />);
    const input = screen.getByLabelText("Parola");
    const toggle = screen.getByRole("button", { name: "Parolayı göster" });
    await userEvent.type(input, "gizli-parola");

    expect(input).toHaveAttribute("type", "password");
    expect(toggle).toHaveAttribute("aria-pressed", "false");

    await userEvent.click(toggle);
    expect(input).toHaveAttribute("type", "text");
    expect(input).toHaveValue("gizli-parola");
    expect(toggle).toHaveAttribute("aria-pressed", "true");

    await userEvent.click(toggle);
    expect(input).toHaveAttribute("type", "password");
  });

  it("göz düğmesi formu göndermez", async () => {
    let submitted = false;
    render(
      <form
        onSubmit={(event) => {
          event.preventDefault();
          submitted = true;
        }}
      >
        <PasswordField label="Parola" name="password" />
      </form>,
    );

    await userEvent.click(
      screen.getByRole("button", { name: "Parolayı göster" }),
    );

    expect(submitted).toBe(false);
  });
});
