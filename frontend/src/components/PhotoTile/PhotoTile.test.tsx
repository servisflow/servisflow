import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { PhotoTile } from "./PhotoTile";

const photo = (name: string) =>
  new File(["jpeg"], name, { type: "image/jpeg" });

describe("PhotoTile [FR-05, NFR-10]", () => {
  it("boşken zorunlu olduğunu yazar; seçilen dosyaları bildirir", async () => {
    const onSelect = vi.fn();
    render(
      <PhotoTile
        label="Ön"
        inputLabel="Ön fotoğrafı"
        files={[]}
        required
        onSelect={onSelect}
      />,
    );
    const input = screen.getByLabelText("Ön fotoğrafı");
    expect(input).toHaveAccessibleDescription("Zorunlu");
    expect(input).toHaveAttribute("accept", "image/jpeg,image/png");

    const file = photo("on.jpg");
    await userEvent.upload(input, file);

    expect(onSelect).toHaveBeenCalledWith([file]);
  });

  it("seçili dosyayı önizler ve durumu metinle yazar", () => {
    render(
      <PhotoTile
        label="Hasar"
        inputLabel="Hasar fotoğrafları"
        files={[photo("a.jpg"), photo("b.jpg")]}
        multiple
        onSelect={() => undefined}
      />,
    );

    expect(
      screen.getByLabelText("Hasar fotoğrafları"),
    ).toHaveAccessibleDescription("2 fotoğraf seçildi");
    expect(document.querySelector("img")?.src).toMatch(/^blob:/);
  });

  it("hasar fotoğrafı önizlemede 'Hasar' yazısıyla işaretlenir", () => {
    render(
      <PhotoTile
        label="Hasar"
        inputLabel="Hasar fotoğrafları"
        files={[photo("cizik.jpg")]}
        damage
        onSelect={() => undefined}
      />,
    );

    expect(screen.getByText("Hasar", { selector: "span" })).toBeVisible();
    expect(document.querySelector("img")?.src).toMatch(/^blob:/);
  });

  it("yüklenirken durum 'Yükleniyor' olur ve alanın açıklamasıdır", () => {
    render(
      <PhotoTile
        label="Ön"
        inputLabel="Ön fotoğrafı"
        files={[photo("on.jpg")]}
        required
        uploading
        onSelect={() => undefined}
      />,
    );

    expect(screen.getByLabelText("Ön fotoğrafı")).toHaveAccessibleDescription(
      "Yükleniyor",
    );
  });

  it("seçili dosya reddedilince kutu yeniden denemeyi önerir", () => {
    render(
      <PhotoTile
        label="Arka"
        inputLabel="Arka fotoğrafı"
        files={[photo("arka.jpg")]}
        required
        errorText="Fotoğraf yüklenemedi."
        onSelect={() => undefined}
      />,
    );

    expect(screen.getByText("Tekrar dene")).toBeVisible();
  });

  it("hatada alan geçersiz işaretlenir ve hata durumun yerini alır", () => {
    render(
      <PhotoTile
        label="Sol"
        inputLabel="Sol fotoğrafı"
        files={[photo("sol.jpg")]}
        required
        errorText="Dosya bir JPEG ya da PNG fotoğraf değil."
        onSelect={() => undefined}
      />,
    );
    const input = screen.getByLabelText("Sol fotoğrafı");

    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription(
      "Dosya bir JPEG ya da PNG fotoğraf değil.",
    );
  });
});
