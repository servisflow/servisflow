import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { Checkbox } from "./Checkbox";

describe("Checkbox [NFR-10]", () => {
  it("etiket kutunun erişilebilir adıdır; etikete tıklamak kutuyu işaretler", async () => {
    render(<Checkbox label="İletişim izni var" />);
    const box = screen.getByRole("checkbox", { name: "İletişim izni var" });
    expect(box).not.toBeChecked();

    await userEvent.click(screen.getByText("İletişim izni var"));

    expect(box).toBeChecked();
  });

  it("kısmi seçim karışık olarak bildirilir; kalkınca kutu yeniden ikili olur", () => {
    const { rerender } = render(<Checkbox label="Tümünü seç" indeterminate />);
    const box = screen.getByRole("checkbox", { name: "Tümünü seç" });
    expect(box).toBePartiallyChecked();

    rerender(<Checkbox label="Tümünü seç" indeterminate={false} />);

    expect(box).not.toBePartiallyChecked();
  });
});
