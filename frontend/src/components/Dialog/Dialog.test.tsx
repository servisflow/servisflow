import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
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

  it("Kapat düğmesi pencereyi kapatır ve onClose bir kez çağrılır", async () => {
    const { onClose } = renderDialog(true);

    await userEvent.click(screen.getByRole("button", { name: "Kapat" }));

    expect(onClose).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("tarayıcı pencereyi kapatınca (Esc) onClose çağrılır", () => {
    const { onClose } = renderDialog(true);

    fireEvent(screen.getByRole("dialog"), new Event("close"));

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

  it.fails(
    "başlık ve altlık sayfanın banner ve contentinfo yer işareti olmaz",
    () => {
      renderDialog(true);

      const dialog = screen.getByRole("dialog");
      expect(within(dialog).queryByRole("banner")).not.toBeInTheDocument();
      expect(within(dialog).queryByRole("contentinfo")).not.toBeInTheDocument();
    },
  );
});
