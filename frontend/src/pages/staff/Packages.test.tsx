import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { CheckItemOut, PackageOut } from "../../api/catalog";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_ME,
  SYNTHETIC_TECHNICIAN,
} from "../../test/api";
import { JOB, JOB_RECORD } from "../../test/jobs";
import { DETAIL, LABOR_LINE, PART_LINE } from "../../test/workOrders";

// Sentetik paket ve kontrol maddeleri (NFR-12).

const PACKAGE: PackageOut = {
  id: 1,
  name: "Periyodik bakım · benzinli",
  active: true,
  total_kurus: 278_400,
  lines: [
    {
      kind: "labor",
      description: "Periyodik bakım işçiliği",
      quantity: "1",
      unit: "saat",
      unit_price_try: "1500",
      vat_rate: 20,
    },
    {
      kind: "part",
      description: "Motor yağı 5W-30",
      quantity: "4",
      unit: "lt",
      unit_price_try: "160",
      vat_rate: 20,
    },
  ],
};
const CHECK: CheckItemOut = {
  id: 3,
  name: "Fren balataları ve diskler",
  notes: ["Balata 3 mm", "Disk çizik"],
  active: true,
};
const MANAGER = {
  "GET /api/auth/me": () =>
    json(200, {
      ...SYNTHETIC_ME,
      role: "manager",
      permissions: [...SYNTHETIC_ME.permissions, "manage_settings"],
    }),
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe("Ayarlar · Paketler ve kontrol maddeleri [FR-23]", () => {
  async function openTab(extra = {}) {
    const fetchMock = mockApi({
      ...MANAGER,
      "GET /api/settings": () => json(200, null),
      "GET /api/packages?all=true": () => json(200, [PACKAGE]),
      "GET /api/check-items?all=true": () => json(200, [CHECK]),
      ...extra,
    });
    renderAt("/ayarlar");
    await userEvent.click(
      await screen.findByRole("tab", { name: "Paketler ve kontrol maddeleri" }),
    );
    return fetchMock;
  }

  it("paketi, kalem özetini, toplamı ve ayrıntı tablosunu gösterir", async () => {
    await openTab();

    expect(
      await screen.findByText("İşçilik 1 sa · Motor yağı 5W-30 4 lt"),
    ).toBeVisible();
    expect(screen.getByText("2.784,00 ₺ · KDV dahil")).toBeVisible();
    const table = screen.getByRole("table", {
      name: "Periyodik bakım · benzinli kalemleri",
    });
    expect(within(table).getByText("4 lt")).toBeVisible();
    expect(
      screen.getByRole("checkbox", { name: "Fren balataları ve diskler" }),
    ).toBeChecked();
  });

  it("yeni paket kalemleriyle kaydedilir; sunucunun kalem hatası satırında görünür", async () => {
    const message = "Birim fiyat 0 ile 1.000.000 TL arasında olmalıdır.";
    const fetchMock = await openTab({
      "POST /api/packages": () =>
        json(400, { message, field: "lines.0.unit_price_try" }),
    });
    await userEvent.click(
      await screen.findByRole("button", { name: "Paket ekle" }),
    );
    const dialog = screen.getByRole("dialog", { name: "Paket ekle" });
    await userEvent.type(
      within(dialog).getByLabelText(/^Paket adı/),
      "Klima bakımı",
    );
    await userEvent.type(within(dialog).getByLabelText(/^Açıklama/), "İşçilik");
    await userEvent.type(within(dialog).getByLabelText(/^Süre/), "0,5");
    await userEvent.type(
      within(dialog).getByLabelText(/^Saat ücreti/),
      "2000000",
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Kaydet" }),
    );

    expect(await within(dialog).findByText(message)).toBeVisible();
    expect(
      JSON.parse(String(sentRequest(fetchMock, "POST", "/api/packages")?.body)),
    ).toEqual({
      name: "Klima bakımı",
      lines: [
        {
          kind: "labor",
          description: "İşçilik",
          quantity: "0.5",
          unit: null,
          unit_price_try: "2000000",
          vat_rate: 20,
        },
      ],
    });
  });

  it("kontrol maddesi kapatılınca Kapalı yazar", async () => {
    await openTab({
      "PUT /api/check-items/3": () => json(200, { ...CHECK, active: false }),
    });
    await userEvent.click(
      await screen.findByRole("checkbox", {
        name: "Fren balataları ve diskler",
      }),
    );
    expect(await screen.findByText("Kapalı")).toBeVisible();
  });
});

describe("İş emrine paket ekleme [BR-25]", () => {
  it("seçilen paket eklenir ve kalemler gelir", async () => {
    const fetchMock = mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
      "GET /api/work-orders/7": () => json(200, DETAIL),
      "GET /api/work-orders/7/intake": () => json(200, JOB_RECORD),
      "GET /api/packages": () => json(200, [PACKAGE]),
      "POST /api/work-orders/7/packages": () =>
        json(200, { ...DETAIL, lines: [LABOR_LINE, PART_LINE] }),
    });
    renderAt("/is-emirleri/7");

    await userEvent.selectOptions(
      await screen.findByLabelText(/^Hazır paket/),
      "1",
    );
    await userEvent.click(screen.getByRole("button", { name: "Paketi ekle" }));

    expect(
      await screen.findByRole("table", { name: "Kalem listesi" }),
    ).toBeVisible();
    expect(
      JSON.parse(
        String(
          sentRequest(fetchMock, "POST", "/api/work-orders/7/packages")?.body,
        ),
      ),
    ).toEqual({ package_id: 1 });
  });
});

describe("Bulguda kontrol maddesi [FR-23]", () => {
  it("madde ve hazır not seçilir; ikisi de gönderilir", async () => {
    const fetchMock = mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN),
      "GET /api/my-jobs/7": () => json(200, JOB),
      "GET /api/work-orders/7/intake": () => json(200, JOB_RECORD),
      "GET /api/check-items": () => json(200, [CHECK]),
      "POST /api/work-orders/7/findings": () => json(201, JOB),
    });
    renderAt("/islerim/7");

    await userEvent.click(
      await screen.findByRole("radio", { name: "Sarı · yakında" }),
    );
    await userEvent.selectOptions(
      await screen.findByLabelText(/^Kontrol maddesi/),
      "3",
    );
    await userEvent.click(screen.getByRole("button", { name: "Balata 3 mm" }));
    expect(screen.getByRole("textbox", { name: "Not" })).toHaveValue(
      "Balata 3 mm",
    );
    await userEvent.upload(
      screen.getByLabelText("Bulgu fotoğrafı"),
      new File(["jpeg"], "a.jpg", { type: "image/jpeg" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Bulguyu kaydet" }),
    );

    const form = sentRequest(fetchMock, "POST", "/api/work-orders/7/findings")
      ?.body as FormData;
    expect(form.get("check_item_id")).toBe("3");
    expect(form.get("note")).toBe("Balata 3 mm");
  });
});
