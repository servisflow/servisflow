import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { AppointmentOut } from "../../api/appointments";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_ME,
} from "../../test/api";

// Sentetik randevular; plaka, kişi ve telefon uydurmadır (NFR-12). Saat
// 07.12.2026 11:40 İstanbul'dur (08:40 UTC).

const DAY = "/api/appointments?start=2026-12-07&days=1";
const WEEK = "/api/appointments?start=2026-12-07&days=7";
const ME = {
  "GET /api/auth/me": () =>
    json(200, {
      ...SYNTHETIC_ME,
      permissions: [...SYNTHETIC_ME.permissions, "manage_appointments"],
    }),
};

const base: AppointmentOut = {
  id: 1,
  vehicle_id: 5,
  plate: "34 FRT 482",
  plate_foreign: false,
  vehicle: "Renault Clio",
  customer_name: "Ahmet Örnek",
  phone_masked: "0533 *** ** 18",
  starts_at: "2026-12-07T05:30:00Z",
  note: "Periyodik bakım",
  status: "arrived",
  late: false,
  created_by_name: "Murat Örnek",
  created_at: "2026-12-04T13:10:00Z",
  work_order_id: 9,
  work_order_number: "2026-0009",
  message:
    "Merhaba Ahmet, Örnek Oto Servis randevunuz 07.12.2026 08:30 için alındı.",
  whatsapp_url: "https://wa.me/905330000018?text=x",
};
const ITEMS: AppointmentOut[] = [
  base,
  {
    ...base,
    id: 2,
    plate: "16 TNS 554",
    starts_at: "2026-12-07T07:00:00Z",
    status: "no_show",
    work_order_id: null,
    work_order_number: null,
  },
  {
    ...base,
    id: 3,
    vehicle_id: 6,
    plate: "06 KLM 913",
    vehicle: "Toyota Auris 2016",
    customer_name: "Aylin Örnek",
    starts_at: "2026-12-07T08:00:00Z",
    note: "Klima gazı",
    status: "expected",
    late: true,
    work_order_id: null,
    work_order_number: null,
  },
  {
    ...base,
    id: 4,
    plate: "16 PLN 935",
    starts_at: "2026-12-07T12:00:00Z",
    status: "expected",
    work_order_id: null,
    work_order_number: null,
  },
];

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date("2026-12-07T08:40:00Z"));
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe("Randevular [FR-16, BR-19]", () => {
  it("gün görünümü durumları ve özeti gösterir; randevu seçilince panel açılır", async () => {
    const user = userEvent.setup();
    mockApi({ ...ME, [`GET ${DAY}`]: () => json(200, ITEMS) });
    renderAt("/randevular");

    expect(
      await screen.findByText("4 randevu · 1 geldi · 1 gelmedi"),
    ).toBeVisible();
    expect(screen.getByText("Pazartesi · 07.12.2026")).toBeVisible();
    expect(screen.getByText("Geldi · kabul açıldı")).toBeVisible();
    expect(screen.getByText("Gelmedi")).toBeVisible();
    expect(screen.getByText("Bekleniyor · 40 dk gecikti")).toBeVisible();
    expect(screen.getByText("Bekleniyor")).toBeVisible();
    expect(screen.getByText("Şimdi 11:40")).toBeVisible();

    await user.click(screen.getByRole("button", { name: /06 KLM 913/ }));

    expect(screen.getByRole("button", { name: /06 KLM 913/ })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(screen.getByText("Randevu · 11:00")).toBeVisible();
    expect(screen.getByText("Klima gazı")).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Geldi · Kabul başlat" }),
    ).toBeVisible();
    expect(screen.getByRole("button", { name: "Gelmedi" })).toBeVisible();
    expect(
      screen.getByRole("link", { name: "WhatsApp'ta aç" }),
    ).toHaveAttribute("href", base.whatsapp_url);
  });

  it("başlamamış randevuda Gelmedi yoktur; gelen randevu iş emrine bağlanır", async () => {
    const user = userEvent.setup();
    mockApi({ ...ME, [`GET ${DAY}`]: () => json(200, ITEMS) });
    renderAt("/randevular");

    await user.click(await screen.findByRole("button", { name: /16 PLN 935/ }));
    expect(
      screen.queryByRole("button", { name: "Gelmedi" }),
    ).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /34 FRT 482/ }));
    expect(
      screen.getByRole("link", { name: "İş emri 2026-0009" }),
    ).toBeVisible();
    expect(
      screen.queryByRole("button", { name: /Kabul başlat/ }),
    ).not.toBeInTheDocument();
  });

  it("Geldi · Kabul başlat randevuyu Geldi yapar ve kabul formunu randevuyla açar", async () => {
    const user = userEvent.setup();
    const fetchMock = mockApi({
      ...ME,
      [`GET ${DAY}`]: () => json(200, ITEMS),
      "POST /api/appointments/3/arrive": () =>
        json(200, { ...ITEMS[2], status: "arrived" }),
      "GET /api/vehicles/6": () => json(404, { message: "Araç bulunamadı." }),
    });
    const router = renderAt("/randevular");

    await user.click(await screen.findByRole("button", { name: /06 KLM 913/ }));
    await user.click(
      screen.getByRole("button", { name: "Geldi · Kabul başlat" }),
    );

    await screen.findByText("Araç bulunamadı.");
    expect(
      sentRequest(fetchMock, "POST", "/api/appointments/3/arrive"),
    ).toBeDefined();
    expect(router.state.location.pathname).toBe("/araclar/6/kabul");
    expect(router.state.location.search).toBe("?randevu=3");
  });

  it("yeni randevu: araç aranır, saat seçilir ve kaydedilir", async () => {
    const user = userEvent.setup();
    const created = { ...ITEMS[3], id: 7, starts_at: "2026-12-07T12:30:00Z" };
    const fetchMock = mockApi({
      ...ME,
      [`GET ${DAY}`]: () => json(200, []),
      "GET /api/search?q=16+PLN": () =>
        json(200, {
          hits: [
            {
              vehicle_id: 5,
              plate: "16 PLN 935",
              plate_foreign: false,
              brand: "Ford",
              model: "Fiesta",
              model_year: 2018,
              owner_name: "Zeynep Örnek",
              owner_phone_masked: "0532 *** ** 11",
              reasons: ["plate"],
            },
          ],
          plate_candidate: null,
          plate_candidate_foreign: false,
          truncated: false,
        }),
      "POST /api/appointments": () => json(201, created),
    });
    renderAt("/randevular");

    expect(await screen.findByText("Bu gün randevu yok")).toBeVisible();
    const [newButton] = screen.getAllByRole("button", { name: "Yeni randevu" });
    await user.click(newButton!);
    const dialog = screen.getByRole("dialog", { name: "Yeni randevu" });
    await user.type(within(dialog).getByLabelText(/^Araç/), "16 PLN");
    await user.click(
      await within(dialog).findByRole("button", { name: /16 PLN 935 · Ford/ }),
    );
    await user.selectOptions(within(dialog).getByLabelText(/^Saat/), "15:30");
    await user.type(within(dialog).getByLabelText(/^Talep/), "Lastik değişimi");
    await user.click(within(dialog).getByRole("button", { name: "Kaydet" }));

    expect(
      JSON.parse(
        String(sentRequest(fetchMock, "POST", "/api/appointments")?.body),
      ),
    ).toEqual({
      vehicle_id: 5,
      starts_at: "2026-12-07T15:30",
      note: "Lastik değişimi",
    });
  });

  it("aynı gün ikinci randevu uyarısı mevcut randevuyu açar", async () => {
    const user = userEvent.setup();
    const message =
      "Bu araç için o gün randevu var: 06 KLM 913 için 07.12.2026 11:00 randevusu kayıtlı. Saati değiştirin ya da mevcut randevuyu açın.";
    mockApi({
      ...ME,
      [`GET ${DAY}`]: () => json(200, ITEMS),
      "PUT /api/appointments/4": () =>
        json(409, { message, field: "starts_at", existing_id: 3 }),
    });
    renderAt("/randevular");

    await user.click(await screen.findByRole("button", { name: /16 PLN 935/ }));
    await user.click(screen.getByRole("button", { name: "Değiştir" }));
    const dialog = screen.getByRole("dialog", { name: "Randevuyu değiştir" });
    await user.click(within(dialog).getByRole("button", { name: "Kaydet" }));
    expect(await within(dialog).findByText(message)).toBeVisible();
    await user.click(
      within(dialog).getByRole("button", { name: "Randevuyu aç" }),
    );

    expect(screen.getByText("Randevu · 11:00")).toBeVisible();
  });

  it("hafta görünümü pazartesiden başlar ve günlerin sayısını yazar", async () => {
    const user = userEvent.setup();
    const fetchMock = mockApi({
      ...ME,
      [`GET ${DAY}`]: () => json(200, ITEMS),
      [`GET ${WEEK}`]: () => json(200, ITEMS),
    });
    renderAt("/randevular");

    await user.click(await screen.findByRole("radio", { name: "Hafta" }));

    expect(await screen.findByText("07.12.2026 – 12.12.2026")).toBeVisible();
    expect(sentRequest(fetchMock, "GET", WEEK)).toBeDefined();
    const table = screen.getByRole("table", { name: "Haftanın randevuları" });
    expect(within(table).getByText("Pzt 07.12")).toBeVisible();
    expect(within(table).getByText("4 randevu · bugün")).toBeVisible();
    expect(within(table).getByText("Cmt 12.12")).toBeVisible();
    expect(within(table).queryByText(/Paz 13.12/)).not.toBeInTheDocument();
    expect(within(table).getByText("Gecikti")).toBeVisible();
  });

  it("takvim yüklenemezse Yeniden dene ile tekrar ister", async () => {
    const user = userEvent.setup();
    let calls = 0;
    mockApi({
      ...ME,
      [`GET ${DAY}`]: () => {
        calls += 1;
        return calls === 1
          ? json(500, { message: "Beklenmeyen bir hata oluştu." })
          : json(200, []);
      },
    });
    renderAt("/randevular");

    expect(await screen.findByText("Takvim yüklenemedi")).toBeVisible();
    await user.click(screen.getByRole("button", { name: "Yeniden dene" }));
    expect(await screen.findByText("Bu gün randevu yok")).toBeVisible();
  });
});
