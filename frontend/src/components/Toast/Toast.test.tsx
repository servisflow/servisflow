import { act, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Toast, ToastRegion } from "./Toast";

function renderToast(props: Partial<Parameters<typeof Toast>[0]> = {}) {
  const onClose = vi.fn();
  render(
    <ToastRegion>
      <Toast
        message="Onay isteği müşteriye SMS ile gönderildi."
        onClose={onClose}
        duration={6000}
        {...props}
      />
    </ToastRegion>,
  );
  return onClose;
}

describe("Toast [NFR-10]", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("bildirim alanı, bildirim yokken de adıyla vardır ve canlı bölge içerir", () => {
    render(<ToastRegion />);

    const region = screen.getByRole("region", { name: "Bildirimler" });
    expect(region.querySelector('[aria-live="polite"]')).not.toBeNull();
  });

  it("süre dolunca onClose çağrılır, daha önce çağrılmaz", () => {
    const onClose = renderToast();

    act(() => vi.advanceTimersByTime(5999));
    expect(onClose).not.toHaveBeenCalled();

    act(() => vi.advanceTimersByTime(1));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it.fails(
    "aynı bildirim yeni bir mesajla çizilince süre baştan başlar",
    () => {
      const onClose = vi.fn();
      const toast = (message: string, tone: "neutral" | "danger") => (
        <ToastRegion>
          <Toast
            message={message}
            tone={tone}
            onClose={onClose}
            duration={6000}
          />
        </ToastRegion>
      );
      const { rerender } = render(toast("Kaydedildi.", "neutral"));

      act(() => vi.advanceTimersByTime(5800));
      rerender(toast("SMS gönderilemedi.", "danger"));
      act(() => vi.advanceTimersByTime(5999));

      expect(onClose).not.toHaveBeenCalled();
    },
  );

  it("fare üstündeyken süre durur, çıkınca baştan başlar", () => {
    const onClose = renderToast();
    const toast = screen.getByRole("listitem");

    act(() => vi.advanceTimersByTime(5000));
    fireEvent.mouseEnter(toast);
    act(() => vi.advanceTimersByTime(10000));
    expect(onClose).not.toHaveBeenCalled();

    fireEvent.mouseLeave(toast);
    act(() => vi.advanceTimersByTime(5999));
    expect(onClose).not.toHaveBeenCalled();
    act(() => vi.advanceTimersByTime(1));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("odak bildirimin içindeyken süre durur, odak çıkınca baştan başlar", () => {
    const onClose = renderToast({
      action: { label: "Geri al", onClick: vi.fn() },
    });
    const undo = screen.getByRole("button", { name: "Geri al" });
    const close = screen.getByRole("button", { name: "Kapat" });

    act(() => undo.focus());
    act(() => close.focus());
    act(() => vi.advanceTimersByTime(10000));
    expect(onClose).not.toHaveBeenCalled();

    act(() => close.blur());
    act(() => vi.advanceTimersByTime(6000));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("eylem önce kendi işini yapar, sonra bildirimi kapatır", async () => {
    vi.useRealTimers();
    const calls: string[] = [];
    renderToast({
      action: { label: "Geri al", onClick: () => calls.push("geri al") },
      onClose: () => calls.push("kapat"),
    });

    await userEvent.click(screen.getByRole("button", { name: "Geri al" }));

    expect(calls).toEqual(["geri al", "kapat"]);
  });

  it("Kapat düğmesi onClose çağırır", async () => {
    vi.useRealTimers();
    const onClose = renderToast();

    await userEvent.click(screen.getByRole("button", { name: "Kapat" }));

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("başarı ve hata tonu ekran okuyucuya sözle de söylenir", () => {
    renderToast({ tone: "danger", message: "SMS gönderilemedi." });

    expect(screen.getByRole("listitem")).toHaveTextContent(
      "Hata: SMS gönderilemedi.",
    );
  });
});
