import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Card } from "./Card";

describe("Card [NFR-10]", () => {
  it("başlıklı kart, adı başlığı olan bir bölümdür; içerik, eylem ve alt alan içindedir", () => {
    render(
      <Card
        title="Bulgular"
        subtitle="Teknisyen A. · 11:20"
        action={<button type="button">Düzenle</button>}
        footer={<button type="button">Bulgu ekle</button>}
      >
        <p>Ön balatalar aşınmış.</p>
      </Card>,
    );
    const region = screen.getByRole("region", { name: "Bulgular" });

    expect(
      within(region).getByRole("heading", { level: 2, name: "Bulgular" }),
    ).toBeInTheDocument();
    expect(
      within(region).getByText("Teknisyen A. · 11:20"),
    ).toBeInTheDocument();
    expect(
      within(region).getByText("Ön balatalar aşınmış."),
    ).toBeInTheDocument();
    expect(
      within(region).getByRole("button", { name: "Düzenle" }),
    ).toBeInTheDocument();
    expect(
      within(region).getByRole("button", { name: "Bulgu ekle" }),
    ).toBeInTheDocument();
  });

  it("başlık düzeyi sayfanın başlık sırasına göre seçilir", () => {
    render(<Card title="Özet" headingLevel={3} />);

    expect(
      screen.getByRole("heading", { level: 3, name: "Özet" }),
    ).toBeInTheDocument();
  });

  it("başlıksız kart bölüm ya da başlık oluşturmaz", () => {
    render(
      <Card>
        <p>Serbest içerik</p>
      </Card>,
    );

    expect(screen.getByText("Serbest içerik")).toBeInTheDocument();
    expect(screen.queryByRole("region")).not.toBeInTheDocument();
    expect(screen.queryByRole("heading")).not.toBeInTheDocument();
  });
});
