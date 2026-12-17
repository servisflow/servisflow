import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Button } from "./Button";

describe("Button [NFR-10]", () => {
  it("etiketi düğmenin erişilebilir adıdır ve tıklama eylemi başlatır", async () => {
    const onClick = vi.fn();
    render(<Button label="Kaydet" onClick={onClick} />);

    await userEvent.click(screen.getByRole("button", { name: "Kaydet" }));

    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("yüklenirken meşgul görünür, kilitlidir ve tıklamayı yok sayar", async () => {
    const onClick = vi.fn();
    render(<Button label="Kaydet" loading onClick={onClick} />);
    const button = screen.getByRole("button", { name: "Kaydet" });

    await userEvent.click(button);

    expect(button).toHaveAttribute("aria-busy", "true");
    expect(button).toBeDisabled();
    expect(onClick).not.toHaveBeenCalled();
  });

  it("devre dışıyken tıklamayı yok sayar ve meşgul görünmez", async () => {
    const onClick = vi.fn();
    render(<Button label="Kaydet" disabled onClick={onClick} />);
    const button = screen.getByRole("button", { name: "Kaydet" });

    await userEvent.click(button);

    expect(button).toBeDisabled();
    expect(button).not.toHaveAttribute("aria-busy");
    expect(onClick).not.toHaveBeenCalled();
  });

  it("formu yalnız submit türünde gönderir; varsayılan tür button'dır", async () => {
    const onSubmit = vi.fn((event: SubmitEvent) => event.preventDefault());
    render(
      <form onSubmit={(event) => onSubmit(event.nativeEvent as SubmitEvent)}>
        <Button label="Vazgeç" />
        <Button label="Gönder" type="submit" />
      </form>,
    );

    await userEvent.click(screen.getByRole("button", { name: "Vazgeç" }));
    expect(onSubmit).not.toHaveBeenCalled();

    await userEvent.click(screen.getByRole("button", { name: "Gönder" }));
    expect(onSubmit).toHaveBeenCalledTimes(1);
  });
});
