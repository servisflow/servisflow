import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { BottomSheet } from "./BottomSheet";

function renderSheet(open: boolean, onClose = vi.fn()) {
  render(
    <BottomSheet
      open={open}
      onClose={onClose}
      title="Teslim alan imzası"
      footer={<button type="button">Teslim et</button>}
    >
      Aracı teslim alan kişi imzalar.
    </BottomSheet>,
  );
  return onClose;
}

describe("BottomSheet [NFR-10]", () => {
  it("açıkken başlığıyla adlandırılmış bir penceredir; gövde ve eylem görünür", () => {
    renderSheet(true);

    const sheet = screen.getByRole("dialog", { name: "Teslim alan imzası" });
    expect(sheet).toHaveTextContent("Aracı teslim alan kişi imzalar.");
    expect(screen.getByRole("button", { name: "Teslim et" })).toBeVisible();
  });

  it("kapalıyken gösterilmez", () => {
    renderSheet(false);

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("Kapat düğmesi sayfayı kapatır ve onClose bir kez çağrılır", async () => {
    const onClose = renderSheet(true);

    await userEvent.click(screen.getByRole("button", { name: "Kapat" }));

    expect(onClose).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("tarayıcı sayfayı kapatınca (Esc) onClose çağrılır", () => {
    const onClose = renderSheet(true);

    fireEvent(screen.getByRole("dialog"), new Event("close"));

    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
