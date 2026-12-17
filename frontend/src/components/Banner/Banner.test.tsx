import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Banner } from "./Banner";

describe("Banner [NFR-10]", () => {
  it.each([
    ["danger", "alert", "Hata:"],
    ["warning", "alert", "Uyarı:"],
    ["info", "status", "Bilgi:"],
    ["success", "status", "Başarılı:"],
  ] as const)(
    "%s tonu %s rolündedir ve tonu metinle de söyler",
    (tone, role, word) => {
      render(
        <Banner tone={tone} title="Onay bekleniyor">
          Müşteri ek işi henüz onaylamadı.
        </Banner>,
      );

      expect(screen.getByRole(role)).toHaveTextContent(
        `${word}Onay bekleniyor`,
      );
      expect(screen.getByRole(role)).toHaveTextContent(
        "Müşteri ek işi henüz onaylamadı.",
      );
    },
  );

  it("eylem düğmesi eylemi başlatır", async () => {
    const onClick = vi.fn();
    render(
      <Banner tone="warning" action={{ label: "Hatırlatma gönder", onClick }}>
        Onay bekleniyor.
      </Banner>,
    );

    await userEvent.click(
      screen.getByRole("button", { name: "Hatırlatma gönder" }),
    );

    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("kapatma düğmesi yalnız onClose verilince görünür ve onu çağırır", async () => {
    const onClose = vi.fn();
    const { rerender } = render(<Banner tone="info">Bilgi notu.</Banner>);
    expect(
      screen.queryByRole("button", { name: "Kapat" }),
    ).not.toBeInTheDocument();

    rerender(
      <Banner tone="info" onClose={onClose}>
        Bilgi notu.
      </Banner>,
    );
    await userEvent.click(screen.getByRole("button", { name: "Kapat" }));

    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
