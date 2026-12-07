import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { drawStroke, SIGNATURE_PNG, stubCanvas } from "../../test/canvas";
import { SignaturePad } from "./SignaturePad";

const pad = () =>
  screen.getByRole("img", { name: /^İmza alanı/ }) as HTMLCanvasElement;

describe("SignaturePad [UC-06 6]", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("çizilen imzayı PNG olarak bildirir; Temizle siler ve null bildirir", async () => {
    const context = stubCanvas();
    const onChange = vi.fn();
    render(<SignaturePad signer="Elif Örnek" onChange={onChange} />);

    expect(pad()).toHaveAccessibleDescription("İmzalayan: Elif Örnek");
    // Sunucu en çok 1200 × 400 piksel kabul eder.
    expect(pad().width).toBeLessThanOrEqual(1200);
    expect(pad().height).toBeLessThanOrEqual(400);
    drawStroke(pad());
    expect(context.stroke).toHaveBeenCalled();
    expect(onChange).toHaveBeenLastCalledWith(SIGNATURE_PNG);

    await userEvent.click(screen.getByRole("button", { name: "Temizle" }));
    expect(context.clearRect).toHaveBeenCalled();
    expect(onChange).toHaveBeenLastCalledWith(null);
  });

  it("parmak kalkmadan yeni imza bildirilmez; ad boşsa çizgi yazar", () => {
    stubCanvas();
    const onChange = vi.fn();
    render(<SignaturePad signer="  " onChange={onChange} />);

    expect(screen.getByText("İmzalayan: —")).toBeVisible();
    // Basılmadan gelen hareket ve kalkış çizim değildir.
    pad().dispatchEvent(new Event("pointermove", { bubbles: true }));
    pad().dispatchEvent(new Event("pointerup", { bubbles: true }));
    expect(onChange).not.toHaveBeenCalled();
  });

  it("tek dokunuş imza sayılmaz: çizgi çizilmez, gönder açılmaz [6b]", () => {
    const context = stubCanvas();
    const onChange = vi.fn();
    render(<SignaturePad signer="Elif Örnek" onChange={onChange} />);

    fireEvent.pointerDown(pad(), { pointerId: 1, clientX: 10, clientY: 20 });
    fireEvent.pointerUp(pad(), { pointerId: 1, clientX: 10, clientY: 20 });
    expect(context.stroke).not.toHaveBeenCalled();
    expect(onChange).not.toHaveBeenCalled();
  });

  it("2B bağlam yoksa çizmez ve imza bildirmez", () => {
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(null);
    const onChange = vi.fn();
    render(<SignaturePad signer="Elif Örnek" onChange={onChange} />);

    drawStroke(pad());
    expect(onChange).not.toHaveBeenCalled();
  });
});
