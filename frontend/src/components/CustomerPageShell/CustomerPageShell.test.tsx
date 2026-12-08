import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { CustomerPageShell } from "./CustomerPageShell";

describe("CustomerPageShell [NFR-10]", () => {
  it("servis başlığı ve içerik yer işaretlerinde; ara ve mesaj servisin telefonuna gider", () => {
    render(
      <CustomerPageShell
        shopName="Örnek Oto Servis"
        shopMeta="Kadıköy · ServisFlow ile"
        phone="0212 555 00 00"
      >
        <h1>Merhaba</h1>
      </CustomerPageShell>,
    );

    const header = within(screen.getByRole("banner"));
    expect(header.getByText("Örnek Oto Servis")).toBeVisible();
    expect(header.getByText("Kadıköy · ServisFlow ile")).toBeVisible();
    expect(header.getByRole("link", { name: "Servisi ara" })).toHaveAttribute(
      "href",
      "tel:02125550000",
    );
    expect(
      header.getByRole("link", { name: "Servise mesaj yaz" }),
    ).toHaveAttribute("href", "sms:02125550000");
    expect(
      within(screen.getByRole("main")).getByRole("heading", {
        name: "Merhaba",
      }),
    ).toBeVisible();
  });

  it("telefon yoksa ara ve mesaj bağlantısı yoktur; eylem çubuğu içerikten sonra gelir", () => {
    render(
      <CustomerPageShell
        shopName="Örnek Oto Servis"
        actionBar={<button type="button">Onayla ve imzala</button>}
      >
        <p>İçerik</p>
      </CustomerPageShell>,
    );

    expect(screen.queryByRole("link")).not.toBeInTheDocument();
    const action = screen.getByRole("button", { name: "Onayla ve imzala" });
    expect(within(screen.getByRole("main")).queryByRole("button")).toBeNull();
    expect(
      screen.getByText("İçerik").compareDocumentPosition(action) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });
});
