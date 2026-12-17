import { act, fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { Dialog } from "./Dialog";

function renderDialog(open: boolean, onClose = vi.fn()) {
  const view = render(
    <Dialog
      open={open}
      onClose={onClose}
      title="Durumu değiştir"
      footer={<button type="button">Onayla</button>}
    >
      İş emri teslime hazır olarak işaretlenecek.
    </Dialog>,
  );
  return { ...view, onClose };
}

describe("Dialog [NFR-10]", () => {
  it("açıkken başlığıyla adlandırılmış bir penceredir; gövde ve altlık görünür", () => {
    renderDialog(true);

    const dialog = screen.getByRole("dialog", { name: "Durumu değiştir" });
    expect(dialog).toHaveTextContent(
      "İş emri teslime hazır olarak işaretlenecek.",
    );
    expect(screen.getByRole("button", { name: "Onayla" })).toBeVisible();
  });

  it("kapalıyken pencere gösterilmez", () => {
    renderDialog(false);

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("Kapat düğmesi onClose çağırır; çağıran open=false verince pencere kapanır", async () => {
    function Controlled() {
      const [open, setOpen] = useState(true);
      return (
        <Dialog
          open={open}
          onClose={() => setOpen(false)}
          title="Durumu değiştir"
        >
          Gövde
        </Dialog>
      );
    }
    render(<Controlled />);

    await userEvent.click(screen.getByRole("button", { name: "Kapat" }));

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("tarayıcı pencereyi kendisi kapatınca onClose bir kez çağrılır", () => {
    const { onClose } = renderDialog(true);

    act(() => (screen.getByRole("dialog") as HTMLDialogElement).close());

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("çağıran open=false verince onClose yeniden çağrılmaz", () => {
    const { onClose, rerender } = renderDialog(true);

    rerender(
      <Dialog open={false} onClose={onClose} title="Durumu değiştir">
        Gövde
      </Dialog>,
    );

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(onClose).not.toHaveBeenCalled();
  });

  it("Kapat ve Esc yalnız onClose çağırır; çağıran open'ı değiştirmezse pencere açık kalır", () => {
    const { onClose } = renderDialog(true);
    const dialog = screen.getByRole("dialog");

    fireEvent.click(screen.getByRole("button", { name: "Kapat" }));
    const cancel = new Event("cancel", { cancelable: true });
    dialog.dispatchEvent(cancel);

    expect(onClose).toHaveBeenCalledTimes(2);
    expect(cancel.defaultPrevented).toBe(true);
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });

  it("kapanıp hemen yeniden açılan pencereyi geç gelen close olayı kapatmaz", () => {
    // Tarayıcı close olayını bir sonraki görevde verir (HTML, dialog close()).
    const close = vi
      .spyOn(HTMLDialogElement.prototype, "close")
      .mockImplementation(function (this: HTMLDialogElement) {
        this.open = false;
        setTimeout(() => this.dispatchEvent(new Event("close")), 0);
      });
    vi.useFakeTimers();
    const { onClose, rerender } = renderDialog(true);
    const view = (open: boolean) => (
      <Dialog open={open} onClose={onClose} title="Durumu değiştir">
        Gövde
      </Dialog>
    );

    try {
      rerender(view(false));
      rerender(view(true));
      act(() => vi.runAllTimers());

      expect(onClose).not.toHaveBeenCalled();
      expect(screen.getByRole("dialog")).toBeInTheDocument();
    } finally {
      vi.useRealTimers();
      close.mockRestore();
    }
  });

  it("başlık ve altlık sayfanın banner ve contentinfo yer işareti olmaz", () => {
    renderDialog(true);

    const dialog = screen.getByRole("dialog");
    expect(within(dialog).queryByRole("banner")).not.toBeInTheDocument();
    expect(within(dialog).queryByRole("contentinfo")).not.toBeInTheDocument();
  });
});
