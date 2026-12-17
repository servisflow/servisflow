import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DateTimeField } from "./DateTimeField";

/** jsdom tarayıcı seçicisi açmaz; showPicker çağrısını kaydeden bir yedek konur. */
function stubShowPicker() {
  const showPicker = vi.fn();
  Object.defineProperty(HTMLInputElement.prototype, "showPicker", {
    configurable: true,
    value: showPicker,
  });
  return showPicker;
}

afterEach(() => {
  Reflect.deleteProperty(HTMLInputElement.prototype, "showPicker");
});

describe("DateTimeField [NFR-10]", () => {
  it("etiket tarih alanının adıdır ve alan tarih türündedir", () => {
    render(<DateTimeField label="Söz verilen teslim" kind="date" />);

    expect(screen.getByLabelText("Söz verilen teslim")).toHaveAttribute(
      "type",
      "date",
    );
  });

  it("saat türünde alan saat girişidir ve yazılan değeri tutar", async () => {
    render(<DateTimeField label="Teslim saati" kind="time" />);
    const input = screen.getByLabelText("Teslim saati");

    await userEvent.type(input, "16:00");

    expect(input).toHaveAttribute("type", "time");
    expect(input).toHaveValue("16:00");
  });

  it("hata alana bağlanır ve yardım metninin yerini alır", () => {
    render(
      <DateTimeField
        label="Söz verilen teslim"
        kind="date"
        helper="GG.AA.YYYY"
        errorText="Teslim tarihi geçmişte olamaz"
      />,
    );
    const input = screen.getByLabelText("Söz verilen teslim");

    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription("Teslim tarihi geçmişte olamaz");
    expect(screen.queryByText("GG.AA.YYYY")).not.toBeInTheDocument();
  });

  it("takvim ikonuna tıklamak seçiciyi açar; alana tıklamak açmaz", async () => {
    const showPicker = stubShowPicker();
    render(<DateTimeField label="Söz verilen teslim" kind="date" />);
    const input = screen.getByLabelText("Söz verilen teslim");

    await userEvent.click(input);
    expect(showPicker).not.toHaveBeenCalled();

    const icon = input.nextElementSibling;
    expect(icon).not.toBeNull();
    await userEvent.click(icon as Element);
    expect(showPicker).toHaveBeenCalledTimes(1);
    expect(input).toHaveFocus();
  });

  it("devre dışı alanda ikon seçiciyi açmaz", async () => {
    const showPicker = stubShowPicker();
    render(<DateTimeField label="Söz verilen teslim" kind="date" disabled />);
    const input = screen.getByLabelText("Söz verilen teslim");

    await userEvent.click(input.nextElementSibling as Element);

    expect(showPicker).not.toHaveBeenCalled();
  });
});
