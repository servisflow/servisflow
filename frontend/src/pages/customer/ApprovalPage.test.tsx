import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { CustomerLine, CustomerView } from "../../api/approvals";
import { json, mockApi, renderAt, sentRequest } from "../../test/api";
import { drawStroke, stubCanvas } from "../../test/canvas";
import { DECLARATION } from "./SignatureSheet";

// Sentetik müşteri sayfası verisi; kişi, plaka ve servis uydurmadır (NFR-12).

const VIEW_PATH = "/api/public/links/tok-1";
const DECISION_PATH = "/api/public/links/tok-1/decision";

const FRONT: CustomerLine = {
  id: 41,
  kind: "part",
  description: "Ön fren balatalarının değişimi",
  quantity_x100: 100,
  unit: "takım",
  total_kurus: 258_000,
  approval_status: "proposed",
};

const REAR: CustomerLine = {
  ...FRONT,
  id: 42,
  description: "Arka fren balatalarının değişimi",
  total_kurus: 204_000,
};

const VIEW: CustomerView = {
  shop_name: "Örnek Oto Servis",
  shop_phone: "0212 555 00 00",
  shop_district: "Kadıköy",
  owner_first_name: "Elif",
  plate: "34 ABC 123",
  plate_foreign: false,
  vehicle: "Fiat Egea",
  complaint: "Frenlerden ses geliyor.",
  accepted: [
    {
      ...FRONT,
      id: 40,
      kind: "labor",
      description: "fren kontrolü ve teşhis",
      total_kurus: 54_000,
      approval_status: "approved",
    },
  ],
  findings: [
    {
      id: 1,
      color: "urgent",
      note: "Balatalar 2 mm'ye inmiş.",
      photo_ids: [101, 102],
      lines: [FRONT],
    },
    {
      id: 2,
      color: "soon",
      note: "Arka balatalar yaklaşık %30.",
      photo_ids: [],
      lines: [REAR],
    },
    {
      id: 3,
      color: "ok",
      note: "Hidrolik seviyesi normal.",
      photo_ids: [],
      lines: [],
    },
  ],
  other_lines: [],
  decision_open: true,
  approved_total_kurus: 54_000,
  offer_round: 3,
  status: "awaiting_approval",
  promised_at: "2026-12-10T13:00:00Z",
  delivered_at: null,
  next_service_km: null,
  next_service_date: null,
  paid_kurus: 0,
  balance_kurus: 54_000,
  payment_status: "unpaid",
  invoice_ready: false,
};

/** Kararlardan sonraki görünüm: ön balata onaylı, arka ertelendi. */
const DECIDED: CustomerView = {
  ...VIEW,
  findings: VIEW.findings.map((finding) => ({
    ...finding,
    lines: finding.lines.map((line) => ({
      ...line,
      approval_status: line.id === FRONT.id ? "approved" : "deferred",
    })),
  })),
  decision_open: false,
  approved_total_kurus: 312_000,
};

const card = (name: string) => within(screen.getByRole("region", { name }));
const total = () => screen.getByRole("status", { name: "Onaylanan toplam" });
const signButton = () =>
  screen.getByRole("button", { name: "Onayla ve imzala" });

async function openPage() {
  renderAt("/l/tok-1");
  await screen.findByRole("heading", { name: "Merhaba Elif," });
}

async function decideAll() {
  await userEvent.click(
    card("Bulgu 1").getByRole("button", { name: /^Onayla:/ }),
  );
  await userEvent.click(
    card("Bulgu 2").getByRole("button", { name: /^Şimdilik değil:/ }),
  );
}

/** İmza sayfasını açıp adı, imzayı ve beyanı doldurur. */
async function signSheet() {
  await userEvent.click(signButton());
  const sheet = within(
    screen.getByRole("dialog", { name: "Onayınızı imzalayın" }),
  );
  await userEvent.type(sheet.getByLabelText(/Adınız soyadınız/), "Elif Örnek");
  drawStroke(sheet.getByRole("img", { name: /^İmza alanı/ }));
  await userEvent.click(sheet.getByRole("checkbox", { name: DECLARATION }));
  return sheet;
}

describe("Müşteri onay sayfası [UC-06, FR-12]", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("servisi, aracı, şikâyeti, kabulde onaylananları ve bulguları gösterir", async () => {
    mockApi({ [`GET ${VIEW_PATH}`]: () => json(200, VIEW) });
    await openPage();

    const header = within(screen.getByRole("banner"));
    expect(header.getByText("Örnek Oto Servis")).toBeVisible();
    expect(header.getByText("Kadıköy · ServisFlow ile")).toBeVisible();
    expect(header.getByRole("link", { name: "Servisi ara" })).toHaveAttribute(
      "href",
      "tel:02125550000",
    );
    expect(screen.getByText("34 ABC 123")).toBeVisible();
    expect(screen.getByText("Fiat Egea")).toBeVisible();
    expect(screen.getByText("“Frenlerden ses geliyor.”")).toBeVisible();
    expect(
      screen.getByText("Kabulde onayladığınız: fren kontrolü ve teşhis"),
    ).toBeVisible();

    const urgent = card("Bulgu 1");
    expect(urgent.getByText("Kırmızı · hemen")).toBeVisible();
    expect(
      urgent.getByRole("heading", { name: "Ön fren balatalarının değişimi" }),
    ).toBeVisible();
    expect(urgent.getByText("Balatalar 2 mm'ye inmiş.")).toBeVisible();
    expect(
      urgent.getByRole("img", { name: "Bulgu 1 fotoğraf 2" }),
    ).toHaveAttribute("src", "/api/public/links/tok-1/photos/102");
    expect(card("Bulgu 3").queryByRole("button")).not.toBeInTheDocument();

    expect(total()).toHaveTextContent("540,00 ₺");
    expect(signButton()).toBeDisabled();
    expect(signButton()).toHaveAccessibleDescription(
      "Karar bekleyen 2 kalem var. Her kalem için Onayla ya da Şimdilik değil seçin.",
    );
  });

  it("Onayla ve Şimdilik değil toplamı ve sayıları günceller; hepsi seçilince imzalanır [5a]", async () => {
    mockApi({ [`GET ${VIEW_PATH}`]: () => json(200, VIEW) });
    await openPage();

    const approve = card("Bulgu 1").getByRole("button", { name: /^Onayla:/ });
    await userEvent.click(approve);
    expect(approve).toHaveAttribute("aria-pressed", "true");
    // 540,00 kabulde onaylanan + 2.580,00 ön balata.
    expect(total()).toHaveTextContent("3.120,00 ₺");
    expect(screen.getByText("1 onaylı · 0 ertelendi")).toBeVisible();
    expect(signButton()).toBeDisabled();

    await userEvent.click(
      card("Bulgu 2").getByRole("button", { name: /^Şimdilik değil:/ }),
    );
    expect(screen.getByText("1 onaylı · 1 ertelendi")).toBeVisible();
    expect(total()).toHaveTextContent("3.120,00 ₺");
    expect(signButton()).toBeEnabled();

    await userEvent.click(
      card("Bulgu 1").getByRole("button", { name: /^Şimdilik değil:/ }),
    );
    expect(total()).toHaveTextContent("540,00 ₺");
    expect(screen.getByText("0 onaylı · 2 ertelendi")).toBeVisible();
  });

  it("imza sayfası ad, imza ya da beyan eksikken göndermez [6b]", async () => {
    stubCanvas();
    mockApi({ [`GET ${VIEW_PATH}`]: () => json(200, VIEW) });
    await openPage();
    await decideAll();
    await userEvent.click(signButton());

    const sheet = within(
      screen.getByRole("dialog", { name: "Onayınızı imzalayın" }),
    );
    const send = sheet.getByRole("button", { name: "Onayla ve gönder" });
    expect(send).toBeDisabled();
    expect(
      sheet.getByText(
        "Göndermek için adınızı yazın, imzanızı atın, beyanı onaylayın.",
      ),
    ).toBeVisible();

    await userEvent.type(sheet.getByLabelText(/Adınız soyadınız/), "Elif");
    expect(sheet.getByText("İmzalayan: Elif")).toBeVisible();
    expect(send).toBeDisabled();
    drawStroke(sheet.getByRole("img", { name: /^İmza alanı/ }));
    expect(send).toBeDisabled();
    await userEvent.click(sheet.getByRole("checkbox", { name: DECLARATION }));
    expect(send).toBeEnabled();

    await userEvent.click(sheet.getByRole("button", { name: "Temizle" }));
    expect(send).toBeDisabled();
    expect(sheet.getByText("Göndermek için imzanızı atın.")).toBeVisible();
  });

  it("gönderilen kararlar kaydedilince 'Kararınız alındı' görünür", async () => {
    stubCanvas();
    const fetchMock = mockApi({
      [`GET ${VIEW_PATH}`]: () => json(200, VIEW),
      [`POST ${DECISION_PATH}`]: () =>
        json(200, { outcome: "recorded", view: DECIDED }),
    });
    await openPage();
    await decideAll();
    const sheet = await signSheet();
    await userEvent.click(
      sheet.getByRole("button", { name: "Onayla ve gönder" }),
    );

    expect(await screen.findByText("Kararınız alındı")).toBeVisible();
    const sent = sentRequest(fetchMock, "POST", DECISION_PATH);
    expect(JSON.parse(String(sent?.body))).toEqual({
      decisions: [
        { line_id: 41, decision: "approved" },
        { line_id: 42, decision: "deferred" },
      ],
      // Sayfanın gösterdiği tur; geri çekilen isteğin kararı yazılmaz (D6).
      offer_round: 3,
      approver_name: "Elif Örnek",
      declaration_accepted: true,
      // "data:image/png;base64," öneki gönderilmez.
      signature_png_base64: "iVBORw0KGgoAAAANSUhEUg==",
    });
    expect(
      screen.queryByRole("button", { name: "Onayla ve imzala" }),
    ).not.toBeInTheDocument();
    expect(card("Bulgu 1").getByText("Onaylandı")).toBeVisible();
    expect(card("Bulgu 2").getByText("Ertelendi")).toBeVisible();
  });

  it("aynı karar zaten kayıtlıysa da 'Kararınız alındı' görünür [6a]", async () => {
    stubCanvas();
    mockApi({
      [`GET ${VIEW_PATH}`]: () => json(200, VIEW),
      [`POST ${DECISION_PATH}`]: () =>
        json(200, { outcome: "already_recorded", view: DECIDED }),
    });
    await openPage();
    await decideAll();
    const sheet = await signSheet();
    await userEvent.click(
      sheet.getByRole("button", { name: "Onayla ve gönder" }),
    );

    expect(await screen.findByText("Kararınız alındı")).toBeVisible();
  });

  it("başka kanal önce karar verdiyse mesaj ve kayıtlı kararlar görünür (409)", async () => {
    stubCanvas();
    const conflict =
      "Bu kalemler için karar daha önce verildi. Kayıtlı kararlar gösteriliyor.";
    let loads = 0;
    mockApi({
      [`GET ${VIEW_PATH}`]: () => {
        loads += 1;
        return json(200, loads === 1 ? VIEW : DECIDED);
      },
      [`POST ${DECISION_PATH}`]: () => json(409, { message: conflict }),
    });
    await openPage();
    await decideAll();
    const sheet = await signSheet();
    await userEvent.click(
      sheet.getByRole("button", { name: "Onayla ve gönder" }),
    );

    expect(await screen.findByText(conflict)).toBeVisible();
    expect(loads).toBe(2);
    expect(card("Bulgu 1").getByText("Onaylandı")).toBeVisible();
    expect(
      screen.queryByRole("dialog", { name: "Onayınızı imzalayın" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Kararınız alındı")).not.toBeInTheDocument();
  });

  it("doğrulama hatası imza sayfasında kalır ve yeniden gönderilebilir", async () => {
    stubCanvas();
    mockApi({
      [`GET ${VIEW_PATH}`]: () => json(200, VIEW),
      [`POST ${DECISION_PATH}`]: () =>
        json(400, { message: "İmza okunamadı. Yeniden imzalayın." }),
    });
    await openPage();
    await decideAll();
    const sheet = await signSheet();
    const send = sheet.getByRole("button", { name: "Onayla ve gönder" });
    await userEvent.click(send);

    expect(await sheet.findByRole("alert")).toHaveTextContent(
      "İmza okunamadı. Yeniden imzalayın.",
    );
    expect(send).toBeEnabled();
  });

  it("karar bekleyen iş yoksa durum sayfası gelir [UC-13, FR-29]", async () => {
    mockApi({
      [`GET ${VIEW_PATH}`]: () =>
        json(200, { ...DECIDED, status: "in_progress" }),
    });
    renderAt("/l/tok-1");
    await screen.findByRole("heading", { name: "Aracınız işlemde" });

    expect(
      screen.getByRole("heading", { name: "Aracınız işlemde" }),
    ).toBeVisible();
    expect(screen.getByText(/Tahmini teslim:/)).toBeVisible();
    expect(
      screen.getByRole("group", { name: "Aracınızın durumu" }),
    ).toBeVisible();
    expect(screen.getByText("Ertelediğiniz işler")).toBeVisible();
    expect(
      screen.queryByRole("button", { name: /^Onayla:/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Onayla ve imzala" }),
    ).not.toBeInTheDocument();
  });

  it("teslimden sonra özet gelir; onay düğmesi yok [UC-13, FR-30]", async () => {
    mockApi({
      [`GET ${VIEW_PATH}`]: () =>
        json(200, {
          ...DECIDED,
          status: "delivered",
          delivered_at: "2026-12-10T15:00:00Z",
          next_service_km: 99_200,
          next_service_date: "2027-03-12",
          paid_kurus: 54_000,
          balance_kurus: 0,
          payment_status: "paid",
        }),
    });
    renderAt("/l/tok-1");
    await screen.findByRole("heading", { name: "Aracınız teslim edildi" });

    expect(
      screen.getByRole("heading", { name: "Aracınız teslim edildi" }),
    ).toBeVisible();
    expect(screen.getByText("Yapılan işler")).toBeVisible();
    expect(screen.getByText("Ödendi")).toBeVisible();
    expect(
      screen.getByText(
        "Sonraki bakım: 99.200 km ya da 12.03.2027, hangisi önce gelirse.",
      ),
    ).toBeVisible();
    expect(screen.getByText(/Faturanız hazırlanıyor/)).toBeVisible();
    expect(
      screen.queryByRole("button", { name: /^Onayla/ }),
    ).not.toBeInTheDocument();
  });

  it("gönderilmiş fatura özetten PDF olarak açılır [UC-13, FR-30]", async () => {
    mockApi({
      [`GET ${VIEW_PATH}`]: () =>
        json(200, {
          ...DECIDED,
          status: "delivered",
          delivered_at: "2026-12-10T15:00:00Z",
          invoice_ready: true,
        }),
    });
    renderAt("/l/tok-1");
    const link = await screen.findByRole("link", { name: "Faturayı aç (PDF)" });

    expect(link).toHaveAttribute("href", "/api/public/links/tok-1/invoice");
    expect(
      screen.queryByText(/Faturanız hazırlanıyor/),
    ).not.toBeInTheDocument();
  });
});

describe("Geçersiz link [UC-06 4a]", () => {
  it("yalnız genel mesaj, servisin adı ve telefonu görünür; iş emri bilgisi yok", async () => {
    const message =
      "Bu bağlantı geçerli değil ya da süresi doldu. Bilgi için servisi arayın.";
    mockApi({
      [`GET /api/public/links/eski`]: () => json(404, { message }),
      "GET /api/public/shop": () =>
        json(200, { name: "Örnek Oto Servis", phone: "0212 555 00 00" }),
    });
    renderAt("/l/eski");

    expect(await screen.findByRole("alert")).toHaveTextContent(message);
    expect(await screen.findByText("Örnek Oto Servis")).toBeVisible();
    expect(
      screen.getByRole("link", { name: "0212 555 00 00" }),
    ).toHaveAttribute("href", "tel:02125550000");
    expect(screen.queryByText(/Merhaba/)).not.toBeInTheDocument();
    expect(screen.queryByText("34 ABC 123")).not.toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("servis bilgisi de alınamazsa genel adla yalnız mesaj görünür", async () => {
    mockApi({
      [`GET /api/public/links/eski`]: () =>
        json(404, { message: "Bu bağlantı geçerli değil." }),
    });
    renderAt("/l/eski");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Bu bağlantı geçerli değil.",
    );
    expect(screen.getByText("Servisimiz")).toBeVisible();
    expect(
      screen.queryByRole("link", { name: "Servisi ara" }),
    ).not.toBeInTheDocument();
  });
});
