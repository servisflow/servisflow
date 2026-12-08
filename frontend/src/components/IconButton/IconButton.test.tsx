import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Phone, X } from "lucide-react";
import { describe, expect, it, vi } from "vitest";
import { IconButton, IconLink } from "./IconButton";

describe("IconButton [NFR-10]", () => {
  it("etiket düğmenin erişilebilir adı ve araç ipucudur; tıklama eylemi başlatır", async () => {
    const onClick = vi.fn();
    render(<IconButton label="Kapat" icon={X} onClick={onClick} />);
    const button = screen.getByRole("button", { name: "Kapat" });

    await userEvent.click(button);

    // Ad title'dan değil aria-label'dan gelir: title dokunmatik ekranda görünmez.
    expect(button).toHaveAttribute("aria-label", "Kapat");
    expect(button).toHaveAttribute("title", "Kapat");
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("klavyeyle odaklanır ve Enter ile çalışır", async () => {
    const onClick = vi.fn();
    render(<IconButton label="Kapat" icon={X} onClick={onClick} />);

    await userEvent.tab();
    expect(screen.getByRole("button", { name: "Kapat" })).toHaveFocus();
    await userEvent.keyboard("{Enter}");

    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("devre dışıyken tıklamayı yok sayar", async () => {
    const onClick = vi.fn();
    render(<IconButton label="Kapat" icon={X} disabled onClick={onClick} />);
    const button = screen.getByRole("button", { name: "Kapat" });

    await userEvent.click(button);

    expect(button).toBeDisabled();
    expect(onClick).not.toHaveBeenCalled();
  });

  it("varsayılan tür button'dır; formu göndermez", async () => {
    const onSubmit = vi.fn((event: SubmitEvent) => event.preventDefault());
    render(
      <form onSubmit={(event) => onSubmit(event.nativeEvent as SubmitEvent)}>
        <IconButton label="Temizle" icon={X} />
      </form>,
    );

    await userEvent.click(screen.getByRole("button", { name: "Temizle" }));

    expect(onSubmit).not.toHaveBeenCalled();
  });
});

describe("IconLink [NFR-10]", () => {
  it("etiket bağlantının adıdır ve adres href'e gider", () => {
    render(
      <IconLink label="Servisi ara" icon={Phone} href="tel:+905550000000" />,
    );

    const link = screen.getByRole("link", { name: "Servisi ara" });

    expect(link).toHaveAttribute("href", "tel:+905550000000");
    expect(link).toHaveAttribute("aria-label", "Servisi ara");
  });
});
