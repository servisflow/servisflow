import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  json,
  mockApi,
  renderAt,
  SYNTHETIC_CARD as CARD,
  SYNTHETIC_ME,
} from "../../test/api";

const ME = { "GET /api/auth/me": () => json(200, SYNTHETIC_ME) };

function fact(term: string) {
  return screen.getByText(term, { selector: "dt" }).nextElementSibling;
}

describe("VehicleCardPage [FR-15]", () => {
  it("araç ve sahip bilgisini gösterir; iş emri ve ertelenen kalem yoksa bunu söyler", async () => {
    mockApi({ ...ME, "GET /api/vehicles/5": () => json(200, CARD) });
    renderAt("/araclar/5");

    expect(
      await screen.findByRole("heading", { name: "Fiat Egea 2019" }),
    ).toBeVisible();
    expect(screen.getByText("34 ABC 123")).toBeVisible();
    expect(fact("Sahibi")).toHaveTextContent("Elif Örnek");
    expect(fact("Telefon")).toHaveTextContent("0555 000 00 01");
    expect(fact("Müşteri türü")).toHaveTextContent("Kişi");
    expect(fact("İletişim izni")).toHaveTextContent("Var");
    expect(fact("Şasi numarası")).toHaveTextContent("VF1RFB00X56123456");
    expect(fact("Renk")).toHaveTextContent("Girilmedi");
    expect(screen.getByText("Bu aracın servis kaydı yok.")).toBeVisible();
    expect(screen.getByText("Ertelenen iş yok.")).toBeVisible();
  });

  it("Kabul başlat bu aracın kabul formunu açar [FR-05]", async () => {
    mockApi({ ...ME, "GET /api/vehicles/5": () => json(200, CARD) });
    renderAt("/araclar/5");

    expect(
      await screen.findByRole("link", { name: "Kabul başlat" }),
    ).toHaveAttribute("href", "/araclar/5/kabul");
    expect(fact("Son km")).toHaveTextContent("Kayıt yok");
  });

  it("açık iş emri varken kabul başlatılamaz; açık iş emrine bağlantı görünür [BR-08]", async () => {
    mockApi({
      ...ME,
      "GET /api/vehicles/5": () =>
        json(200, {
          ...CARD,
          last_reading: { km: 84260, read_at: "2026-10-22T07:00:00Z" },
          open_work_order: { id: 2, number: "2026-0412" },
        }),
    });
    renderAt("/araclar/5");

    expect(
      await screen.findByRole("link", { name: "Açık iş emrini aç" }),
    ).toHaveAttribute("href", "/is-emirleri/2");
    expect(
      screen.queryByRole("link", { name: "Kabul başlat" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText(
        "Açık iş emri 2026-0412 varken yeni kabul başlatılamaz.",
      ),
    ).toBeVisible();
    expect(fact("Son km")).toHaveTextContent("84.260 km (22.10.2026)");
  });

  it("iş emirlerini API'nin sırasıyla, ertelenen kalemleri iş emri numarasıyla ayrı gösterir", async () => {
    mockApi({
      ...ME,
      "GET /api/vehicles/5": () =>
        json(200, {
          ...CARD,
          work_orders: [
            {
              id: 2,
              number: "IE-2026-0412",
              status: "awaiting_approval",
              opened_at: "2026-10-22T07:00:00Z",
              km_in: 84200,
              complaint: "Frenden ses geliyor.",
            },
            {
              id: 1,
              number: "IE-2026-0177",
              status: "delivered",
              opened_at: "2026-06-12T07:00:00Z",
              km_in: 79850,
              complaint: "Periyodik bakım.",
            },
          ],
          deferred_lines: [
            {
              id: 9,
              kind: "part",
              description: "Arka balata takımı",
              work_order_number: "IE-2026-0177",
              deferred_at: "2026-06-12T09:00:00Z",
            },
          ],
        }),
    });
    renderAt("/araclar/5");

    const table = await screen.findByRole("table");
    const rows = within(table).getAllByRole("row").slice(1);
    expect(rows.map((row) => row.textContent)).toEqual([
      "22.10.2026IE-2026-041284.200 kmFrenden ses geliyor.Onay bekliyor",
      "12.06.2026IE-2026-017779.850 kmPeriyodik bakım.Teslim edildi",
    ]);
    expect(
      within(table).getByRole("link", { name: "IE-2026-0412" }),
    ).toHaveAttribute("href", "/is-emirleri/2");
    const deferred = screen.getByRole("list");
    expect(deferred).toHaveTextContent("Arka balata takımı");
    expect(deferred).toHaveTextContent(
      "Parça · IE-2026-0177 · Ertelendi: 12.06.2026",
    );
  });

  it("olmayan aracın kartında sunucunun mesajı görünür", async () => {
    mockApi({
      ...ME,
      "GET /api/vehicles/999": () => json(404, { message: "Araç bulunamadı." }),
    });
    renderAt("/araclar/999");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Araç bulunamadı.",
    );
  });
});
