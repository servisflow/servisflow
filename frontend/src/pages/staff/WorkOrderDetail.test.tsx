import { screen, within, type ByRoleMatcher } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { IntakeOut } from "../../api/intake";
import type { WorkOrderOut } from "../../api/workorders";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_ME,
  SYNTHETIC_TECHNICIAN,
} from "../../test/api";
import { URGENT } from "../../test/jobs";
import { ASSIGNED, DETAIL, LABOR_LINE, PART_LINE } from "../../test/workOrders";

const ADVISOR = {
  ...SYNTHETIC_ME,
  permissions: [...SYNTHETIC_ME.permissions, "manage_work_order"],
};

/** Sentetik kabul kaydı; kişi ve plaka uydurmadır. */
const RECORD: IntakeOut = {
  work_order_id: 7,
  number: "2026-0001",
  status: "open",
  opened_at: "2026-10-22T07:00:00Z",
  vehicle_id: 5,
  plate: "34 ABC 123",
  plate_foreign: false,
  brand: "Fiat",
  model: "Egea",
  model_year: 2019,
  owner_name: "Elif Örnek",
  km_in: 84300,
  km_reason: null,
  complaint: "Fren sesi.",
  handed_over_by: "Elif Örnek",
  handed_over_at: "2026-10-22T07:00:00Z",
  received_by: "Murat Kaya",
  photos: [],
};

type Handlers = Parameters<typeof mockApi>[0];

function page(
  detail: WorkOrderOut,
  extra: Handlers = {},
  me: typeof ADVISOR | typeof SYNTHETIC_TECHNICIAN = ADVISOR,
) {
  const fetchMock = mockApi({
    "GET /api/auth/me": () => json(200, me),
    "GET /api/work-orders/7": () => json(200, detail),
    "GET /api/work-orders/7/intake": () => json(200, RECORD),
    "GET /api/technicians": () =>
      json(200, [{ id: 9, full_name: "Hasan Usta" }]),
    ...extra,
  });
  renderAt("/is-emirleri/7");
  return fetchMock;
}

const sentJson = (
  fetchMock: ReturnType<typeof mockApi>,
  method: string,
  path: string,
) => JSON.parse(String(sentRequest(fetchMock, method, path)?.body)) as unknown;

function fact(term: string) {
  return screen.getByText(term, { selector: "dt" }).nextElementSibling;
}

/**
 * Öğe gelene kadar ucuz bir metin sorgusuyla bekler, sonra rolü ve adı bir kez,
 * süre sınırı olmadan denetler. findByRole her denemede erişilebilirlik ağacını
 * baştan kurar; yük altında tek deneme 1 sn'yi aştı ve bekleme bir kez bile
 * bitmeden doldu (16 paralel koşuda 3 kez). Metin sorgusu milisaniyeler sürer.
 */
async function findOnce(role: ByRoleMatcher, name: string, anchor = name) {
  await screen.findAllByText(anchor);
  return screen.getByRole(role, { name });
}

/** Teknisyen listesi yüklenince "Hasan Usta" seçilir. */
async function chooseTechnician() {
  await screen.findAllByText("Hasan Usta", { selector: "option" });
  await userEvent.selectOptions(
    screen.getByLabelText("Teknisyen"),
    "Hasan Usta",
  );
}

const section = (name: string) => within(screen.getByRole("region", { name }));

/** Sayfanın bölümleri sekmelerdedir; sekme adı sayıyı da içerir ("Kalemler 2"). */
const openTab = (name: RegExp) =>
  userEvent.click(screen.getByRole("tab", { name }));

/** Durum geçişleri başlıktaki "Durumu değiştir" penceresindedir. */
async function openStatusDialog() {
  await userEvent.click(await findOnce("button", "Durumu değiştir"));
}

describe("WorkOrderPage atama ve plan [FR-06, BR-12]", () => {
  it("Açık iş emrinde teknisyen atanır; iş emri Teşhis'e geçer ve geçmişte görünür", async () => {
    const fetchMock = page(DETAIL, {
      "POST /api/work-orders/7/assign": () => json(200, ASSIGNED),
    });

    await chooseTechnician();
    await userEvent.type(
      screen.getByLabelText("Söz verilen teslim zamanı"),
      "2026-10-22T17:30",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Teknisyen ata" }),
    );

    expect(
      await screen.findByText("Hasan Usta", { selector: "dd" }),
    ).toBeVisible();
    expect(sentJson(fetchMock, "POST", "/api/work-orders/7/assign")).toEqual({
      technician_id: 9,
      promised_at: "2026-10-22T17:30",
      needs_diagnosis: true,
    });
    expect(fact("Söz verilen teslim")).toHaveTextContent("22.10.2026 17:30");
    await openTab(/^Geçmiş/);
    expect(section("Durum geçmişi").getByText("Açık → Teşhis")).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Planı değiştir" }),
    ).toBeVisible();
  });

  it('"teşhis gerekmiyor" seçilince istek İşlemde için gider', async () => {
    const fetchMock = page(DETAIL, {
      "POST /api/work-orders/7/assign": () =>
        json(200, { ...ASSIGNED, status: "in_progress" }),
    });

    await chooseTechnician();
    await userEvent.type(
      screen.getByLabelText("Söz verilen teslim zamanı"),
      "2026-10-22T17:30",
    );
    await userEvent.click(screen.getByLabelText(/Teşhis gerekmiyor/));
    await userEvent.click(
      screen.getByRole("button", { name: "Teknisyen ata" }),
    );

    await findOnce("button", "Planı değiştir");
    expect(sentJson(fetchMock, "POST", "/api/work-orders/7/assign")).toEqual(
      expect.objectContaining({ needs_diagnosis: false }),
    );
  });

  it("teknisyen ve zaman seçilmeden istek atılmaz", async () => {
    const fetchMock = page(DETAIL);

    await userEvent.click(await findOnce("button", "Teknisyen ata"));

    expect(await screen.findByText("Teknisyen seçin.")).toBeVisible();
    expect(screen.getByText("Söz verilen zamanı girin.")).toBeVisible();
    expect(
      sentRequest(fetchMock, "POST", "/api/work-orders/7/assign"),
    ).toBeUndefined();
  });

  it("sunucunun alan hatası alanın altında görünür", async () => {
    page(DETAIL, {
      "POST /api/work-orders/7/assign": () =>
        json(400, {
          message: "Söz verilen teslim zamanı şu andan sonra olmalıdır.",
          field: "promised_at",
        }),
    });

    await chooseTechnician();
    await userEvent.type(
      screen.getByLabelText("Söz verilen teslim zamanı"),
      "2026-10-21T09:00",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Teknisyen ata" }),
    );

    expect(
      await screen.findByText(
        "Söz verilen teslim zamanı şu andan sonra olmalıdır.",
      ),
    ).toBeVisible();
    expect(screen.getByLabelText("Söz verilen teslim zamanı")).toHaveAttribute(
      "aria-invalid",
      "true",
    );
  });

  it("atanmış iş emrinde plan değişir; form eski değerlerle açılır", async () => {
    const fetchMock = page(ASSIGNED, {
      "PUT /api/work-orders/7/schedule": () =>
        json(200, { ...ASSIGNED, promised_at: "2026-10-23T06:00:00Z" }),
    });

    await userEvent.click(await findOnce("button", "Planı değiştir"));
    const when = screen.getByLabelText("Söz verilen teslim zamanı");
    expect(when).toHaveValue("2026-10-22T17:30");
    expect(screen.getByLabelText("Teknisyen")).toHaveValue("9");
    await userEvent.clear(when);
    await userEvent.type(when, "2026-10-23T09:00");
    await userEvent.click(screen.getByRole("button", { name: "Planı kaydet" }));

    expect(await screen.findByText(/23\.10\.2026 09:00/)).toBeVisible();
    expect(sentJson(fetchMock, "PUT", "/api/work-orders/7/schedule")).toEqual({
      technician_id: 9,
      promised_at: "2026-10-23T09:00",
    });
  });

  it('söz verilen zamanı geçen iş emri "gecikti" metniyle yazılır [BR-15, NFR-10]', async () => {
    page({ ...ASSIGNED, late: true });

    expect(await screen.findByText("Gecikti")).toBeVisible();
    expect(fact("Söz verilen teslim")).toHaveTextContent("gecikti");
  });
});

describe("WorkOrderPage kalemler [FR-06, BR-03, BR-09, BR-10]", () => {
  it("işçilik formu saat ücreti ve KDV varsayılanıyla açılır; virgüllü süre gider", async () => {
    const added = {
      ...DETAIL,
      lines: [{ ...LABOR_LINE, approval_status: "approved" as const }],
      totals: {
        ...DETAIL.totals,
        approved: LABOR_LINE.amounts!,
      },
    };
    const fetchMock = page(DETAIL, {
      "POST /api/work-orders/7/lines": () => json(201, added),
    });

    const rate = await screen.findByLabelText("Saat ücreti (TL)");
    expect(rate).toHaveValue("1500");
    expect(screen.getByLabelText("KDV oranı")).toHaveValue("20");
    await userEvent.type(
      screen.getByLabelText("Açıklama"),
      "Fren bakımı işçiliği",
    );
    await userEvent.type(screen.getByLabelText("Süre (saat)"), "1,5");
    await userEvent.click(screen.getByRole("button", { name: "Kalemi ekle" }));

    const list = within(
      await findOnce("table", "Kalem listesi", "Fren bakımı işçiliği"),
    );
    expect(list.getByText("Fren bakımı işçiliği")).toBeVisible();
    expect(list.getByText("1,5 saat")).toBeVisible();
    expect(list.getByText("1.500,00 ₺")).toBeVisible();
    expect(list.getByText("Onaylandı")).toBeVisible();
    expect(fact("İş emri toplamı")).toHaveTextContent("2.700,00 ₺");
    expect(sentJson(fetchMock, "POST", "/api/work-orders/7/lines")).toEqual({
      kind: "labor",
      description: "Fren bakımı işçiliği",
      quantity: "1.5",
      unit: null,
      unit_price_try: "1500",
      vat_rate: 20,
    });
  });

  it("parça kaleminde birim sorulur; sunucunun alan hatası alanın altında görünür", async () => {
    const fetchMock = page(DETAIL, {
      "POST /api/work-orders/7/lines": () =>
        json(400, {
          message: "Tutar 1–1.000.000 TL arası tam TL olmalıdır.",
          field: "unit_price_try",
        }),
    });

    await userEvent.click(await screen.findByLabelText("Parça"));
    await userEvent.type(screen.getByLabelText("Parça adı"), "Ön balata");
    await userEvent.type(screen.getByLabelText("Miktar"), "1");
    await userEvent.type(screen.getByLabelText("Birim"), "takım");
    await userEvent.type(screen.getByLabelText("Birim fiyat (TL)"), "0");
    await userEvent.click(screen.getByRole("button", { name: "Kalemi ekle" }));

    expect(
      await screen.findByText("Tutar 1–1.000.000 TL arası tam TL olmalıdır."),
    ).toBeVisible();
    expect(screen.getByLabelText("Birim fiyat (TL)")).toHaveAttribute(
      "aria-invalid",
      "true",
    );
    expect(sentJson(fetchMock, "POST", "/api/work-orders/7/lines")).toEqual(
      expect.objectContaining({ kind: "part", unit: "takım" }),
    );
  });

  // Türkçede nokta binlik, virgül ondalık ayırıcıdır. "1.000" bin TL'dir;
  // API'ye "1.000" giderse sunucu onu 1 TL okur [BR-02].
  async function partLine(price: string) {
    await userEvent.click(await screen.findByLabelText("Parça"));
    await userEvent.type(screen.getByLabelText("Parça adı"), "Ön balata");
    await userEvent.type(screen.getByLabelText("Miktar"), "2");
    await userEvent.type(screen.getByLabelText("Birim"), "takım");
    const field = screen.getByLabelText("Birim fiyat (TL)");
    await userEvent.clear(field);
    await userEvent.type(field, price);
  }

  it("noktalı tutar binlik okunur: 1.000 bin TL gider", async () => {
    const fetchMock = page(DETAIL, {
      "POST /api/work-orders/7/lines": () => json(201, DETAIL),
    });

    await partLine("1.000");
    await userEvent.click(screen.getByRole("button", { name: "Kalemi ekle" }));

    expect(sentJson(fetchMock, "POST", "/api/work-orders/7/lines")).toEqual(
      expect.objectContaining({ quantity: "2", unit_price_try: "1000" }),
    );
  });

  it("okunan tutar kaydetmeden önce alanın altında görünür", async () => {
    page(DETAIL);

    await partLine("1.000");

    expect(
      screen.getByLabelText("Birim fiyat (TL)"),
    ).toHaveAccessibleDescription("Okunan tutar: 1.000 TL");
  });

  it("okunan süre ve miktar kaydetmeden önce alanın altında görünür", async () => {
    page(DETAIL);

    await userEvent.type(await screen.findByLabelText("Süre (saat)"), "1,5");
    expect(screen.getByLabelText("Süre (saat)")).toHaveAccessibleDescription(
      "Okunan süre: 1,5 saat",
    );
    await userEvent.click(screen.getByLabelText("Parça"));
    const quantity = screen.getByLabelText("Miktar");
    await userEvent.clear(quantity);
    await userEvent.type(quantity, "1.500");
    expect(quantity).toHaveAccessibleDescription("Okunan miktar: 1.500");
  });

  it("belirsiz sayı gönderilmez; alanın altında Türkçe yazımı söyler", async () => {
    const fetchMock = page(DETAIL, {
      "POST /api/work-orders/7/lines": () => json(201, DETAIL),
    });

    await userEvent.type(
      await screen.findByLabelText("Açıklama"),
      "Fren bakımı işçiliği",
    );
    await userEvent.type(screen.getByLabelText("Süre (saat)"), "1.5");
    await userEvent.click(screen.getByRole("button", { name: "Kalemi ekle" }));

    expect(
      sentRequest(fetchMock, "POST", "/api/work-orders/7/lines"),
    ).toBeUndefined();
    expect(screen.getByLabelText("Süre (saat)")).toHaveAccessibleDescription(
      "Binlik için nokta (1.000), ondalık için virgül (1,5) kullanın.",
    );
  });

  // Parça fiyatı saat ücreti olarak kalırsa işçilik yanlış ücretle kaydedilir.
  it("tür değişince fiyat o türün varsayılanını alır; KDV seçimi kalır", async () => {
    page(DETAIL);

    await userEvent.click(await screen.findByLabelText("Parça"));
    const price = screen.getByLabelText("Birim fiyat (TL)");
    await userEvent.clear(price);
    await userEvent.type(price, "100");
    await userEvent.selectOptions(screen.getByLabelText("KDV oranı"), "10");
    await userEvent.click(screen.getByLabelText("İşçilik"));

    expect(screen.getByLabelText("Saat ücreti (TL)")).toHaveValue("1500");
    expect(screen.getByLabelText("KDV oranı")).toHaveValue("10");

    await userEvent.click(screen.getByLabelText("Parça"));
    expect(screen.getByLabelText("Birim fiyat (TL)")).toHaveValue("");
  });

  it("düzenlemede tür değişince fiyat varsayılana, geri dönünce kalemin fiyatına gelir", async () => {
    const line = { ...LABOR_LINE, unit_price_kurus: 180_000 };
    page({ ...ASSIGNED, lines: [line] });

    await userEvent.click(
      await findOnce(
        "button",
        "Düzenle: Fren bakımı işçiliği",
        "Fren bakımı işçiliği",
      ),
    );
    const form = within(screen.getByRole("form", { name: "Kalemi düzenle" }));
    await userEvent.click(form.getByLabelText("Parça"));
    expect(form.getByLabelText("Birim fiyat (TL)")).toHaveValue("");

    await userEvent.click(form.getByLabelText("İşçilik"));
    expect(form.getByLabelText("Saat ücreti (TL)")).toHaveValue("1800");
  });

  it("onaylı kalem kilitli; önerilen kalem düzenlenir ve silinir", async () => {
    const detail = {
      ...ASSIGNED,
      lines: [PART_LINE, LABOR_LINE],
      totals: {
        ...ASSIGNED.totals,
        approved: PART_LINE.amounts!,
        proposed: LABOR_LINE.amounts!,
      },
    };
    const fetchMock = page(detail, {
      "PUT /api/lines/32": () =>
        json(200, {
          ...detail,
          lines: [PART_LINE, { ...LABOR_LINE, description: "Disk tornalama" }],
        }),
      "DELETE /api/lines/32": () =>
        json(200, { ...detail, lines: [PART_LINE] }),
    });

    await findOnce("table", "Kalem listesi", "Fren bakımı işçiliği");
    expect(
      screen.queryByRole("button", { name: "Düzenle: Ön balata takımı" }),
    ).not.toBeInTheDocument();
    expect(fact("İş emri toplamı")).toHaveTextContent("2.880,00 ₺");
    expect(fact("Önerilen (onay bekliyor, toplama girmez)")).toHaveTextContent(
      "2.700,00 ₺",
    );

    await userEvent.click(
      screen.getByRole("button", { name: "Düzenle: Fren bakımı işçiliği" }),
    );
    const description = screen.getByLabelText("Açıklama");
    expect(screen.getByLabelText("Süre (saat)")).toHaveValue("1,5");
    await userEvent.clear(description);
    await userEvent.type(description, "Disk tornalama");
    await userEvent.click(screen.getByRole("button", { name: "Kaydet" }));
    expect(await screen.findByText("Disk tornalama")).toBeVisible();
    expect(sentJson(fetchMock, "PUT", "/api/lines/32")).toEqual(
      expect.objectContaining({
        description: "Disk tornalama",
        quantity: "1.5",
      }),
    );

    await userEvent.click(
      screen.getByRole("button", { name: "Sil: Disk tornalama" }),
    );
    await findOnce("button", "Kalemi ekle");
    expect(screen.queryByText("Disk tornalama")).not.toBeInTheDocument();
  });

  it("kapalı kalem durumunda form ve düğmeler görünmez", async () => {
    page({
      ...ASSIGNED,
      status: "awaiting_approval",
      lines: [LABOR_LINE],
      lines_open: false,
      transitions: ["cancelled"],
    });

    await findOnce("table", "Kalem listesi", "Fren bakımı işçiliği");
    expect(
      screen.queryByRole("button", { name: "Kalemi ekle" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /^Düzenle/ }),
    ).not.toBeInTheDocument();
  });
});

describe("WorkOrderPage durum [FR-07, BR-12]", () => {
  it("İşlemde iş emri Parça bekliyor'a alınır; geçmiş zaman ve yapanla görünür", async () => {
    const inProgress = {
      ...ASSIGNED,
      status: "in_progress" as const,
      transitions: ["awaiting_parts" as const],
    };
    const fetchMock = page(inProgress, {
      "POST /api/work-orders/7/transitions": () =>
        json(200, {
          ...inProgress,
          status: "awaiting_parts",
          transitions: ["in_progress"],
          history: [
            ...inProgress.history,
            {
              from_status: "in_progress",
              to_status: "awaiting_parts",
              changed_at: "2026-10-22T08:00:00Z",
              staff_name: "Murat Kaya",
              reason: null,
            },
          ],
        }),
    });

    await openStatusDialog();
    await userEvent.click(await findOnce("button", "Parça bekliyor"));

    // Geçiş sonrası pencere kapanır; yeniden açılınca yeni geçişler görünür.
    await openStatusDialog();
    expect(await findOnce("button", "Parça geldi")).toBeVisible();
    expect(
      sentJson(fetchMock, "POST", "/api/work-orders/7/transitions"),
    ).toEqual({ to_status: "awaiting_parts" });
    await openTab(/^Geçmiş/);
    const history = section("Durum geçmişi");
    expect(history.getByText("İşlemde → Parça bekliyor")).toBeVisible();
    expect(history.getByText("22.10.2026 11:00")).toBeVisible();
  });

  it("iptal gerekçeyle gönderilir; sunucu reddederse mesaj görünür", async () => {
    const fetchMock = page(DETAIL, {
      "POST /api/work-orders/7/transitions": () =>
        json(400, {
          message: "İptal için 1–200 karakter arası bir gerekçe yazın.",
        }),
    });

    await openStatusDialog();
    await userEvent.click(await findOnce("button", "İptal et"));
    await userEvent.type(
      screen.getByLabelText("İptal gerekçesi"),
      "Müşteri vazgeçti.",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "İptali onayla" }),
    );

    await screen.findAllByText(
      "İptal için 1–200 karakter arası bir gerekçe yazın.",
    );
    expect(screen.getByRole("alert")).toHaveTextContent(
      "İptal için 1–200 karakter arası bir gerekçe yazın.",
    );
    expect(
      sentJson(fetchMock, "POST", "/api/work-orders/7/transitions"),
    ).toEqual({ to_status: "cancelled", reason: "Müşteri vazgeçti." });
  });

  it("iptal edilen iş emrinde gerekçe yazar; plan ve kalem formu yoktur", async () => {
    page({
      ...DETAIL,
      status: "cancelled",
      cancel_reason: "Müşteri vazgeçti.",
      closed_at: "2026-10-22T08:00:00Z",
      transitions: [],
      lines_open: false,
    });

    expect(await screen.findByText("Müşteri vazgeçti.")).toBeVisible();
    expect(
      screen.queryByRole("region", { name: "Teknisyen ata" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("region", { name: "Durumu değiştir" }),
    ).not.toBeInTheDocument();
  });
});

describe("WorkOrderPage bulgular [FR-10, BR-13]", () => {
  it("teknisyenin bulgusu ve fiyatsız önerisi danışmanın iş emrinde görünür", async () => {
    const proposal = {
      ...LABOR_LINE,
      finding_id: URGENT.id,
      description: "Fren diski değişimi",
      unit_price_kurus: null,
      amounts: null,
    };
    page({ ...ASSIGNED, findings: [URGENT], lines: [proposal] });

    await screen.findByRole("heading", { name: "İş emri 2026-0001" });
    await openTab(/^Bulgular/);
    const finding = within(
      await findOnce("listitem", "Bulgu 1", "Kırmızı · hemen"),
    );
    expect(finding.getByText("Kırmızı · hemen")).toBeVisible();
    expect(finding.getByText("Ön balatalar 2 mm kaldı.")).toBeVisible();
    expect(finding.getByText("Fren diski değişimi")).toBeVisible();
    await openTab(/^Kalemler/);
    const lines = within(screen.getByRole("table", { name: "Kalem listesi" }));
    expect(lines.getByText("fiyatsız")).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Düzenle: Fren diski değişimi" }),
    ).toBeVisible();
  });
});
