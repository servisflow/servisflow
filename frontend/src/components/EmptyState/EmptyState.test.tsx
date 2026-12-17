import { render, screen } from "@testing-library/react";
import { Calendar } from "lucide-react";
import { describe, expect, it } from "vitest";
import { EmptyState } from "./EmptyState";

describe("EmptyState [NFR-10]", () => {
  it("durumu başlıkla söyler, açıklamayı ve sonraki adımı gösterir", () => {
    render(
      <EmptyState
        icon={Calendar}
        title="Bugün randevu yok"
        description="Yeni randevu ekleyebilirsiniz."
        action={<button type="button">Randevu ekle</button>}
      />,
    );

    expect(
      screen.getByRole("heading", { level: 2, name: "Bugün randevu yok" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Yeni randevu ekleyebilirsiniz."),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Randevu ekle" }),
    ).toBeInTheDocument();
  });

  it("başlık düzeyi sayfanın başlık sırasına göre seçilir", () => {
    render(
      <EmptyState
        icon={Calendar}
        title="Sonuç yok"
        size="compact"
        headingLevel={3}
      />,
    );

    expect(
      screen.getByRole("heading", { level: 3, name: "Sonuç yok" }),
    ).toBeInTheDocument();
  });
});
