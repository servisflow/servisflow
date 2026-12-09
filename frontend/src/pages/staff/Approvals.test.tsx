import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { IntakeOut } from "../../api/intake";
import type { WorkOrderOut } from "../../api/workorders";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_ME,
} from "../../test/api";
import { ASSIGNED, LABOR_LINE, PART_LINE } from "../../test/workOrders";

// Sentetik iş emri ve onay verisi; kişi, plaka ve telefon uydurmadır (NFR-12).

const ME = {
  ...SYNTHETIC_ME,
  permissions: [...SYNTHETIC_ME.permissions, "request_approval"],
};

const RECORD: IntakeOut = {
  work_order_id: 7,
  number: "2026-0001",
  status: "diagnosis",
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

const DIAGNOSIS: WorkOrderOut = {
  ...ASSIGNED,
  lines: [PART_LINE, LABOR_LINE],
  transitions: ["cancelled"],
};

const AWAITING: WorkOrderOut = {
  ...DIAGNOSIS,
  status: "awaiting_approval",
  offer_round: 5,
};

const MESSAGE =
  "Merhaba, Örnek Oto Servis olarak 34 ABC 123 plakalı aracınızı inceledik. Ek iş önerilerimizi fotoğraflarıyla görüp karar vermek için: http://servis.test/l/tok-1";
const WHATSAPP = `https://wa.me/905550000001?text=${encodeURIComponent(MESSAGE)}`;
const REQUEST_PATH = "/api/work-orders/7/approval-request";
const PHONE_PATH = "/api/work-orders/7/phone-decision";

function api(
  detail: WorkOrderOut,
  extra: Record<string, () => Promise<Response>> = {},
  me = ME,
) {
  return mockApi({
    "GET /api/auth/me": () => json(200, me),
    "GET /api/work-orders/7": () => json(200, detail),
    "GET /api/work-orders/7/intake": () => json(200, RECORD),
    ...extra,
  });
}

const summary = () => within(screen.getByRole("region", { name: "Özet" }));
const requestButton = () =>
  summary().getByRole("button", { name: "Onay iste (WhatsApp)" });

async function openOrder() {
  renderAt("/is-emirleri/7");
  await screen.findByRole("heading", { name: "İş emri 2026-0001" });
}

async function requestAndOpenDialog() {
  const fetchMock = api(DIAGNOSIS, {
    [`POST ${REQUEST_PATH}`]: () =>
      json(200, {
        url: "http://servis.test/l/tok-1",
        message: MESSAGE,
        whatsapp_url: WHATSAPP,
        work_order: AWAITING,
      }),
  });
  await openOrder();
  await userEvent.click(requestButton());
  const dialog = within(
    await screen.findByRole("dialog", { name: "Onay iste" }),
  );
  return { fetchMock, dialog };
}

describe("Linki göster [BR-11, ADR-011]", () => {
  const LINK_PATH = "/api/work-orders/7/approval-link";
  const DECIDED: WorkOrderOut = {
    ...AWAITING,
    status: "in_progress",
    lines: [{ ...PART_LINE, approval_status: "approved" }],
    has_approval_link: true,
  };

  it("linki olan açık iş emrinde güncel linki ve hazır mesajı gösterir", async () => {
    const fetchMock = api(DECIDED, {
      [`POST ${LINK_PATH}`]: () =>
        json(200, {
          url: "http://servis.test/l/tok-2",
          message: MESSAGE,
          whatsapp_url: WHATSAPP,
          work_order: DECIDED,
        }),
    });
    await openOrder();
    expect(
      summary().queryByRole("button", { name: "Onay iste (WhatsApp)" }),
    ).not.toBeInTheDocument();
    await userEvent.click(
      summary().getByRole("button", { name: "Linki göster" }),
    );

    const dialog = within(
      await screen.findByRole("dialog", { name: "Müşteri linki" }),
    );
    expect(sentRequest(fetchMock, "POST", LINK_PATH)).toBeDefined();
    expect(dialog.getByText("http://servis.test/l/tok-2")).toBeVisible();
  });

  it("linki olmayan açık iş emrinde Durum linki üretilir [FR-29]", async () => {
    const fetchMock = api(
      { ...DECIDED, has_approval_link: false },
      {
        [`POST ${LINK_PATH}`]: () =>
          json(200, {
            url: "http://servis.test/l/tok-3",
            message: MESSAGE,
            whatsapp_url: WHATSAPP,
            work_order: DECIDED,
          }),
      },
    );
    await openOrder();
    await userEvent.click(
      summary().getByRole("button", { name: "Durum linki" }),
    );
    expect(
      await screen.findByRole("dialog", { name: "Müşteri linki" }),
    ).toBeVisible();
    expect(sentRequest(fetchMock, "POST", LINK_PATH)).toBeDefined();
  });
});

describe("Onay iste (WhatsApp) [UC-06 2, FR-11]", () => {
  it("fiyatı girilmemiş kalem varken düğme kilitli ve nedeni yazar [2a]", async () => {
    api({
      ...DIAGNOSIS,
      totals: { ...DIAGNOSIS.totals, unpriced: 1 },
    });
    await openOrder();

    expect(requestButton()).toBeDisabled();
    expect(requestButton()).toHaveAccessibleDescription(
      /Fiyatı girilmemiş 1 kalem var\. Önce fiyatları girin\./,
    );
  });

  it("izni olmayan personel ve önerilen kalemi olmayan iş emri düğmeyi görmez", async () => {
    api(DIAGNOSIS, {}, SYNTHETIC_ME);
    await openOrder();
    expect(
      summary().queryByRole("button", { name: "Onay iste (WhatsApp)" }),
    ).not.toBeInTheDocument();
  });

  it("hazır mesajı, linki ve WhatsApp bağlantısını gösterir; metni kopyalar", async () => {
    const { fetchMock, dialog } = await requestAndOpenDialog();

    expect(sentRequest(fetchMock, "POST", REQUEST_PATH)).toBeDefined();
    expect(dialog.getByText(MESSAGE)).toBeVisible();
    expect(dialog.getByText("http://servis.test/l/tok-1")).toBeVisible();
    const whatsapp = dialog.getByRole("link", { name: "WhatsApp'ta aç" });
    expect(whatsapp).toHaveAttribute("href", WHATSAPP);
    expect(whatsapp).toHaveAttribute("target", "_blank");
    expect(whatsapp).toHaveAttribute("rel", "noopener noreferrer");
    // Yanıttaki iş emri uygulanır: durum Onay bekliyor.
    expect(
      within(
        screen.getByRole("region", { name: "İş emri 2026-0001" }),
      ).getByText("Onay bekliyor"),
    ).toBeVisible();

    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });
    await userEvent.click(
      dialog.getByRole("button", { name: "Metni kopyala" }),
    );
    expect(writeText).toHaveBeenCalledWith(MESSAGE);
    const toasts = within(screen.getByRole("region", { name: "Bildirimler" }));
    expect(toasts.getByText("Mesaj metni kopyalandı.")).toBeVisible();
    expect(
      screen.queryByRole("dialog", { name: "Onay iste" }),
    ).not.toBeInTheDocument();
  });

  it("WhatsApp'ta açınca göndermenin danışmanda olduğunu bildirir [K2]", async () => {
    const { dialog } = await requestAndOpenDialog();
    const whatsapp = dialog.getByRole("link", { name: "WhatsApp'ta aç" });
    // jsdom yeni sekme açmaz; tıklamanın yalnız bildirimi denetlenir.
    whatsapp.addEventListener("click", (event) => event.preventDefault());
    await userEvent.click(whatsapp);

    const toasts = within(screen.getByRole("region", { name: "Bildirimler" }));
    expect(
      toasts.getByText("Onay mesajı WhatsApp'ta açıldı. Göndermeyi siz yapın."),
    ).toBeVisible();
  });

  it("sunucunun reddi mesajıyla görünür", async () => {
    api(DIAGNOSIS, {
      [`POST ${REQUEST_PATH}`]: () =>
        json(409, { message: "Fiyatı girilmemiş önerilen kalem var." }),
    });
    await openOrder();
    await userEvent.click(requestButton());

    expect(await summary().findByRole("alert")).toHaveTextContent(
      "Fiyatı girilmemiş önerilen kalem var.",
    );
    expect(
      screen.queryByRole("dialog", { name: "Onay iste" }),
    ).not.toBeInTheDocument();
  });
});

describe("Telefonla karar [UC-06 3a, FR-13]", () => {
  it("her kalemin kararı ve adla kaydeder; onay kaydı geçmişte görünür", async () => {
    const saved: WorkOrderOut = {
      ...AWAITING,
      status: "in_progress",
      lines: [PART_LINE, { ...LABOR_LINE, approval_status: "approved" }],
      approvals: [
        {
          id: 3,
          channel: "phone",
          approver_name: "Elif Örnek",
          approved_total_kurus: 558_000,
          recorded_by_name: "Murat Kaya",
          signed: false,
          decided_at: "2026-10-22T09:00:00Z",
        },
        {
          id: 2,
          channel: "link",
          approver_name: "Elif Örnek",
          approved_total_kurus: 288_000,
          recorded_by_name: null,
          signed: true,
          decided_at: "2026-10-22T08:00:00Z",
        },
      ],
    };
    const fetchMock = api(AWAITING, {
      [`POST ${PHONE_PATH}`]: () => json(200, saved),
    });
    await openOrder();
    await userEvent.click(
      summary().getByRole("button", { name: "Telefonla karar gir" }),
    );

    const dialog = within(
      screen.getByRole("dialog", { name: "Telefonla karar gir" }),
    );
    const save = dialog.getByRole("button", { name: "Kararları kaydet" });
    expect(save).toBeDisabled();
    expect(dialog.getByLabelText(/Kararı veren/)).toHaveValue("Elif Örnek");
    const line = within(
      dialog.getByRole("group", { name: "Fren bakımı işçiliği · 2.700,00 ₺" }),
    );
    await userEvent.click(line.getByRole("radio", { name: "Onayla" }));
    expect(save).toBeEnabled();
    await userEvent.click(save);

    const toasts = within(screen.getByRole("region", { name: "Bildirimler" }));
    expect(await toasts.findByText("Telefon kararı kaydedildi.")).toBeVisible();
    expect(
      JSON.parse(String(sentRequest(fetchMock, "POST", PHONE_PATH)?.body)),
    ).toEqual({
      decisions: [{ line_id: 32, decision: "approved" }],
      approver_name: "Elif Örnek",
      // Pencerenin gösterdiği tur; geri çekilen isteğin kararı yazılmaz (D6).
      offer_round: 5,
    });

    await userEvent.click(screen.getByRole("tab", { name: /^Geçmiş/ }));
    const records = within(
      screen.getByRole("region", { name: "Onay kayıtları" }),
    );
    const [phone, link] = records.getAllByRole("listitem");
    expect(phone).toHaveTextContent("22.10.2026 12:00");
    expect(phone).toHaveTextContent("Telefon · Elif Örnek");
    expect(phone).toHaveTextContent("Onaylanan: 5.580,00 ₺");
    expect(phone).toHaveTextContent("Kaydeden: Murat Kaya");
    expect(link).toHaveTextContent("Link · Elif Örnek");
    expect(link).toHaveTextContent("İmzalı");
  });

  it("ad boşken kaydedilmez; sunucu hatası pencerede kalır", async () => {
    api(AWAITING, {
      [`POST ${PHONE_PATH}`]: () =>
        json(400, {
          message: "Her kalem için Onayla ya da Şimdilik değil seçin.",
        }),
    });
    await openOrder();
    await userEvent.click(
      summary().getByRole("button", { name: "Telefonla karar gir" }),
    );
    const dialog = within(
      screen.getByRole("dialog", { name: "Telefonla karar gir" }),
    );
    await userEvent.click(
      dialog.getByRole("radio", { name: "Şimdilik değil" }),
    );
    const name = dialog.getByLabelText(/Kararı veren/);
    await userEvent.clear(name);
    const save = dialog.getByRole("button", { name: "Kararları kaydet" });
    expect(save).toBeDisabled();

    await userEvent.type(name, "Ali Örnek");
    await userEvent.click(save);
    expect(await dialog.findByRole("alert")).toHaveTextContent(
      "Her kalem için Onayla ya da Şimdilik değil seçin.",
    );
  });

  it("onay kaydı yoksa geçmişte bunu yazar", async () => {
    api(DIAGNOSIS);
    await openOrder();
    await userEvent.click(screen.getByRole("tab", { name: /^Geçmiş/ }));
    expect(
      within(screen.getByRole("region", { name: "Onay kayıtları" })).getByText(
        "Henüz onay kaydı yok.",
      ),
    ).toBeVisible();
  });
});
