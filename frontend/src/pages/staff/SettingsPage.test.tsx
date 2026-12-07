import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_ME,
} from "../../test/api";

/** Sentetik yönetici ve personel; gerçek kişi verisi değildir. */
const MANAGER = {
  ...SYNTHETIC_ME,
  id: 1,
  full_name: "Deniz Örnek",
  username: "yonetici",
  role: "manager",
  permissions: ["manage_staff", "manage_settings"],
};
const ROW_MANAGER = {
  id: 1,
  full_name: "Deniz Örnek",
  username: "yonetici",
  role: "manager",
  active: true,
  must_change_password: false,
  specialty: null,
  last_login_at: "2026-10-22T05:12:00Z",
};
const ROW_ADVISOR = {
  id: 2,
  full_name: "Murat Örnek",
  username: "murat",
  role: "advisor",
  active: true,
  must_change_password: false,
  specialty: null,
  last_login_at: null,
};
const ROW_INACTIVE_TECHNICIAN = {
  id: 4,
  full_name: "Seda Örnek",
  username: "seda",
  role: "technician",
  active: false,
  must_change_password: false,
  specialty: "Fren ve süspansiyon",
  last_login_at: "2026-10-14T14:30:00Z",
};
const SETTINGS = {
  name: "Deneme Oto Servis",
  phone: "2125550000",
  address: "Deneme Mah. Örnek Sok. No: 1",
  hourly_rate_try: 1500,
  default_vat_rate: 10,
  city_district: "İstanbul / Kadıköy",
  legal_name: "Deneme Otomotiv Ltd. Şti.",
  tax_office: "Kadıköy",
  vkn_masked: "4•••••••20",
  invoice_prefix: "SFA",
  promise_default: "same_day_18",
  updated_by_name: "Deniz Örnek",
  updated_at: "2026-10-22T06:00:00Z",
  next_work_order_number: "2026-0004",
};

type Handlers = Parameters<typeof mockApi>[0];

function managerApi(extra: Handlers = {}) {
  return mockApi({
    "GET /api/auth/me": () => json(200, MANAGER),
    "GET /api/settings": () => json(200, SETTINGS),
    "GET /api/staff": () => json(200, [ROW_MANAGER, ROW_ADVISOR]),
    ...extra,
  });
}

const bodyOf = (
  fetchMock: ReturnType<typeof mockApi>,
  method: string,
  path: string,
) => JSON.parse(String(sentRequest(fetchMock, method, path)?.body));

/** Sayfada birden çok durum bölgesi olabilir (bilgi bandı); metni birinde arar. */
const expectStatus = (text: string) =>
  waitFor(() =>
    expect(
      screen.getAllByRole("status").map((status) => status.textContent),
    ).toContainEqual(expect.stringContaining(text)),
  );

const rowOf = (header: HTMLElement) => header.closest("tr") as HTMLElement;

const openStaffTab = async () =>
  userEvent.click(await screen.findByRole("tab", { name: "Personel" }));

describe("SettingsPage [FR-02]", () => {
  it("danışman ayarları açamaz; sayfa ayar ve personel istemez", async () => {
    const fetchMock = mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
    });
    renderAt("/ayarlar");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Bu sayfayı yalnız servis sahibi açabilir.",
    );
    expect(sentRequest(fetchMock, "GET", "/api/staff")).toBeUndefined();
  });

  it("oturum yoksa giriş ekranına yönlendirir", async () => {
    mockApi({
      "GET /api/auth/me": () => json(401, { message: "Oturum bulunamadı." }),
    });
    const router = renderAt("/ayarlar");

    expect(
      await screen.findByRole("button", { name: "Giriş yap" }),
    ).toBeVisible();
    expect(router.state.location.pathname).toBe("/giris");
  });

  it("kayıtlı servis bilgileri forma gelir; telefon okunur biçimde yazılır", async () => {
    managerApi();
    renderAt("/ayarlar");

    expect(await screen.findByLabelText("Servis adı")).toHaveValue(
      "Deneme Oto Servis",
    );
    expect(screen.getByLabelText("Telefon")).toHaveValue("0212 555 00 00");
    expect(screen.getByRole("combobox", { name: "KDV oranı" })).toHaveValue(
      "10",
    );
    expect(screen.getByLabelText("İl / ilçe")).toHaveValue(
      "İstanbul / Kadıköy",
    );
    expect(screen.getByLabelText("Ticari unvan")).toHaveValue(
      "Deneme Otomotiv Ltd. Şti.",
    );
    expect(screen.getByLabelText("Vergi dairesi")).toHaveValue("Kadıköy");
    expect(screen.getByLabelText("VKN")).toHaveValue("4•••••••20");
    expect(screen.getByLabelText("Fatura seri öneki")).toHaveValue("SFA");
    expect(
      screen.getByRole("combobox", { name: "Teslim sözü varsayılanı" }),
    ).toHaveValue("same_day_18");
    const number = screen.getByLabelText("İş emri numarası");
    expect(number).toHaveValue("2026-0004");
    expect(number).toHaveAttribute("readonly");
    await expectStatus("Son kayıt: Deniz Örnek · 22.10.2026 09:00");
  });

  it("VKN değişmezse null gider; yeni VKN yazılırsa rakamlarıyla gider", async () => {
    const fetchMock = managerApi({
      "PUT /api/settings": () => json(200, SETTINGS),
    });
    renderAt("/ayarlar");
    const save = async () =>
      userEvent.click(
        await screen.findByRole("button", { name: "Değişiklikleri kaydet" }),
      );

    await save();
    await expectStatus("Servis bilgileri kaydedildi.");
    expect(bodyOf(fetchMock, "PUT", "/api/settings")).toMatchObject({
      vkn: null,
      legal_name: "Deneme Otomotiv Ltd. Şti.",
      invoice_prefix: "SFA",
      promise_default: "same_day_18",
    });

    const vkn = screen.getByLabelText("VKN");
    await userEvent.clear(vkn);
    await userEvent.type(vkn, "4540536920");
    await save();
    await waitFor(() =>
      expect(
        fetchMock.mock.calls.filter(([input]) =>
          String(input).endsWith("/api/settings"),
        ),
      ).toHaveLength(3),
    );
    const puts = fetchMock.mock.calls.filter(
      ([, init]) => init?.method === "PUT",
    );
    expect(JSON.parse(String(puts[1]?.[1]?.body))).toMatchObject({
      vkn: "4540536920",
    });
  });

  it("kaydet formdaki değerleri gönderir ve sonucu bildirir", async () => {
    const fetchMock = managerApi({
      "GET /api/settings": () => json(200, null),
      "PUT /api/settings": () => json(200, SETTINGS),
    });
    renderAt("/ayarlar");

    await userEvent.type(await screen.findByLabelText("Servis adı"), "Yeni Ad");
    await userEvent.type(screen.getByLabelText("Telefon"), "0212 555 00 00");
    await userEvent.type(screen.getByLabelText("Açık adres"), "Deneme Sok. 1");
    await userEvent.type(screen.getByLabelText("Saat ücreti"), "1750");
    await userEvent.click(
      screen.getByRole("button", { name: "Değişiklikleri kaydet" }),
    );

    await expectStatus("Servis bilgileri kaydedildi.");
    expect(bodyOf(fetchMock, "PUT", "/api/settings")).toEqual({
      name: "Yeni Ad",
      phone: "0212 555 00 00",
      address: "Deneme Sok. 1",
      hourly_rate_try: "1750",
      default_vat_rate: 20,
      city_district: "",
      legal_name: "",
      tax_office: "",
      vkn: "",
      invoice_prefix: "",
      promise_default: "none",
    });
  });

  it("geçersiz ayarda sunucunun mesajı uyarıda görünür", async () => {
    managerApi({
      "PUT /api/settings": () =>
        json(400, { message: "Tutar 1–1.000.000 TL arası tam TL olmalıdır." }),
    });
    renderAt("/ayarlar");

    await userEvent.click(
      await screen.findByRole("button", { name: "Değişiklikleri kaydet" }),
    );

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Tutar 1–1.000.000 TL arası tam TL olmalıdır.",
    );
  });

  it("personel listesi ad, kullanıcı adı, rol ve durumu gösterir", async () => {
    managerApi();
    renderAt("/ayarlar");
    await openStaffTab();

    const row = rowOf(
      await screen.findByRole("rowheader", { name: /Murat Örnek/ }),
    );
    expect(within(row).getByText("murat")).toBeVisible();
    expect(within(row).getByText("Danışman")).toBeVisible();
    expect(within(row).getByText("Aktif")).toBeVisible();
    expect(screen.getByText("2 personel · 2 aktif")).toBeVisible();
    expect(within(row).getByText("Hiç giriş yapmadı")).toBeVisible();
    const manager = rowOf(
      screen.getByRole("rowheader", { name: /Deniz Örnek/ }),
    );
    expect(within(manager).getByText("22.10.2026 08:12")).toBeVisible();
  });

  it("pasif personel etkinleştirilir; satır Aktif olur ve uzmanlık görünür (BR-16)", async () => {
    const fetchMock = managerApi({
      "GET /api/staff": () =>
        json(200, [ROW_MANAGER, ROW_ADVISOR, ROW_INACTIVE_TECHNICIAN]),
      "POST /api/staff/4/activate": () =>
        json(200, { ...ROW_INACTIVE_TECHNICIAN, active: true }),
    });
    renderAt("/ayarlar");
    await openStaffTab();

    const row = rowOf(
      await screen.findByRole("rowheader", { name: /Seda Örnek/ }),
    );
    expect(within(row).getByText("seda · Fren ve süspansiyon")).toBeVisible();
    expect(screen.getByText("3 personel · 2 aktif")).toBeVisible();
    await userEvent.click(
      within(row).getByRole("button", { name: "Etkinleştir: Seda Örnek" }),
    );

    await expectStatus("Etkinleştirildi: Seda Örnek.");
    expect(within(row).getByText("Aktif")).toBeVisible();
    expect(screen.getByText("3 personel · 3 aktif")).toBeVisible();
    expect(
      sentRequest(fetchMock, "POST", "/api/staff/4/activate"),
    ).toBeDefined();
  });

  it("teknisyen eklenirken uzmanlık girilir; başka rolde alan yoktur", async () => {
    const fetchMock = managerApi({
      "POST /api/staff": () =>
        json(201, { ...ROW_INACTIVE_TECHNICIAN, id: 5, active: true }),
    });
    renderAt("/ayarlar");
    await openStaffTab();

    await userEvent.click(
      await screen.findByRole("button", { name: "Personel ekle" }),
    );
    const form = screen.getByRole("form", { name: "Personel ekle" });
    expect(
      within(form).queryByLabelText("Uzmanlık (teknisyende)"),
    ).not.toBeInTheDocument();
    await userEvent.type(within(form).getByLabelText("Ad soyad"), "Seda Örnek");
    await userEvent.type(within(form).getByLabelText("Kullanıcı adı"), "seda");
    await userEvent.click(
      within(form).getByRole("radio", { name: "Teknisyen" }),
    );
    await userEvent.type(
      within(form).getByLabelText("Uzmanlık (teknisyende)"),
      "Fren ve süspansiyon",
    );
    await userEvent.type(
      within(form).getByLabelText("Geçici parola"),
      "gecici-parola-1",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Personeli ekle" }),
    );

    await expectStatus("Personel eklendi: Seda Örnek.");
    expect(bodyOf(fetchMock, "POST", "/api/staff")).toMatchObject({
      role: "technician",
      specialty: "Fren ve süspansiyon",
    });
  });

  it("tek aktif yöneticide pasifleştirme yerine açıklama görünür (BR-16)", async () => {
    managerApi();
    renderAt("/ayarlar");
    await openStaffTab();

    const row = rowOf(
      await screen.findByRole("rowheader", { name: /Deniz Örnek/ }),
    );
    expect(within(row).getByText("Son aktif servis sahibi")).toBeVisible();
    expect(
      within(row).queryByRole("button", { name: /Pasifleştir/ }),
    ).not.toBeInTheDocument();
    expect(
      within(row).getByRole("button", { name: "Rol değiştir: Deniz Örnek" }),
    ).toBeVisible();
  });

  it("personel ekleme penceresi formu gönderir; yeni satır ve bildirim görünür", async () => {
    const added = {
      ...ROW_ADVISOR,
      id: 3,
      full_name: "Hasan Örnek",
      username: "hasan",
      role: "technician",
      must_change_password: true,
    };
    const fetchMock = managerApi({
      "POST /api/staff": () => json(201, added),
    });
    renderAt("/ayarlar");
    await openStaffTab();

    await userEvent.click(
      await screen.findByRole("button", { name: "Personel ekle" }),
    );
    const dialog = screen.getByRole("dialog", { name: "Personel ekle" });
    const form = within(dialog).getByRole("form", { name: "Personel ekle" });
    await userEvent.type(
      within(form).getByLabelText("Ad soyad"),
      "Hasan Örnek",
    );
    await userEvent.type(within(form).getByLabelText("Kullanıcı adı"), "hasan");
    await userEvent.click(
      within(form).getByRole("radio", { name: "Teknisyen" }),
    );
    await userEvent.type(
      within(form).getByLabelText("Geçici parola"),
      "gecici-parola-1",
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Personeli ekle" }),
    );

    await expectStatus("Personel eklendi: Hasan Örnek.");
    expect(
      rowOf(screen.getByRole("rowheader", { name: /Hasan Örnek/ })),
    ).toHaveTextContent("Parola değişmeli");
    expect(bodyOf(fetchMock, "POST", "/api/staff")).toEqual({
      full_name: "Hasan Örnek",
      username: "hasan",
      role: "technician",
      temp_password: "gecici-parola-1",
      specialty: "",
    });
    expect(dialog).not.toHaveAttribute("open");
    expect(within(form).getByLabelText("Ad soyad")).toHaveValue("");
  });

  it("aynı kullanıcı adında sunucunun mesajı formda görünür", async () => {
    managerApi({
      "POST /api/staff": () =>
        json(409, { message: "Bu kullanıcı adı zaten kullanılıyor." }),
    });
    renderAt("/ayarlar");
    await openStaffTab();

    await userEvent.click(
      await screen.findByRole("button", { name: "Personel ekle" }),
    );
    const dialog = screen.getByRole("dialog", { name: "Personel ekle" });
    const form = within(dialog).getByRole("form", { name: "Personel ekle" });
    await userEvent.type(within(form).getByLabelText("Ad soyad"), "Murat");
    await userEvent.type(within(form).getByLabelText("Kullanıcı adı"), "murat");
    await userEvent.type(
      within(form).getByLabelText("Geçici parola"),
      "gecici-parola-1",
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Personeli ekle" }),
    );

    expect(await within(form).findByRole("alert")).toHaveTextContent(
      "Bu kullanıcı adı zaten kullanılıyor.",
    );
    expect(dialog).toHaveAttribute("open");
  });

  it("rol değiştirme penceresi PATCH gönderir ve satırı günceller", async () => {
    const fetchMock = managerApi({
      "PATCH /api/staff/2": () =>
        json(200, { ...ROW_ADVISOR, role: "technician" }),
    });
    renderAt("/ayarlar");
    await openStaffTab();

    await userEvent.click(
      await screen.findByRole("button", { name: "Rol değiştir: Murat Örnek" }),
    );
    const dialog = screen.getByRole("dialog", {
      name: "Rol değiştir: Murat Örnek",
    });
    expect(
      within(dialog).getByRole("radio", { name: "Danışman" }),
    ).toBeChecked();
    await userEvent.click(
      within(dialog).getByRole("radio", { name: "Teknisyen" }),
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Kaydet" }),
    );

    await expectStatus("Rol değişti: Murat Örnek, Teknisyen.");
    const row = rowOf(screen.getByRole("rowheader", { name: /Murat Örnek/ }));
    expect(within(row).getByText("Teknisyen")).toBeVisible();
    expect(bodyOf(fetchMock, "PATCH", "/api/staff/2")).toEqual({
      role: "technician",
      specialty: "",
    });
  });

  it("son yöneticinin rolü değişmezse mesaj görünür ve satır eski rolde kalır (BR-16)", async () => {
    managerApi({
      "PATCH /api/staff/1": () =>
        json(409, {
          message: "Sistemde en az bir aktif servis sahibi kalmalıdır.",
        }),
    });
    renderAt("/ayarlar");
    await openStaffTab();

    await userEvent.click(
      await screen.findByRole("button", { name: "Rol değiştir: Deniz Örnek" }),
    );
    const dialog = screen.getByRole("dialog", {
      name: "Rol değiştir: Deniz Örnek",
    });
    await userEvent.click(
      within(dialog).getByRole("radio", { name: "Danışman" }),
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Kaydet" }),
    );

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Sistemde en az bir aktif servis sahibi kalmalıdır.",
    );
    const row = rowOf(screen.getByRole("rowheader", { name: /Deniz Örnek/ }));
    expect(within(row).getByText("Servis sahibi")).toBeVisible();
  });

  it("rol penceresinde vazgeçince istek gitmez", async () => {
    const fetchMock = managerApi();
    renderAt("/ayarlar");
    await openStaffTab();

    await userEvent.click(
      await screen.findByRole("button", { name: "Rol değiştir: Murat Örnek" }),
    );
    const dialog = screen.getByRole("dialog", {
      name: "Rol değiştir: Murat Örnek",
    });
    await userEvent.click(
      within(dialog).getByRole("radio", { name: "Teknisyen" }),
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Vazgeç" }),
    );

    expect(dialog).not.toHaveAttribute("open");
    expect(sentRequest(fetchMock, "PATCH", "/api/staff/2")).toBeUndefined();
  });

  it("pasifleştirme onay ister; vazgeçince istek gitmez", async () => {
    const fetchMock = managerApi();
    renderAt("/ayarlar");
    await openStaffTab();

    await userEvent.click(
      await screen.findByRole("button", { name: "Pasifleştir: Murat Örnek" }),
    );
    const row = rowOf(screen.getByRole("rowheader", { name: /Murat Örnek/ }));
    await userEvent.click(within(row).getByRole("button", { name: "Vazgeç" }));

    expect(
      screen.getByRole("button", { name: "Pasifleştir: Murat Örnek" }),
    ).toBeVisible();
    expect(
      sentRequest(fetchMock, "POST", "/api/staff/2/deactivate"),
    ).toBeUndefined();
  });

  it("onaylanan pasifleştirme satırı Pasif yapar; yalnız Etkinleştir kalır", async () => {
    managerApi({
      "POST /api/staff/2/deactivate": () =>
        json(200, { ...ROW_ADVISOR, active: false }),
    });
    renderAt("/ayarlar");
    await openStaffTab();

    await userEvent.click(
      await screen.findByRole("button", { name: "Pasifleştir: Murat Örnek" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Evet, pasifleştir: Murat Örnek" }),
    );

    await expectStatus("Pasifleştirildi: Murat Örnek.");
    const row = rowOf(screen.getByRole("rowheader", { name: /Murat Örnek/ }));
    expect(within(row).getByText("Pasif")).toBeVisible();
    expect(
      within(row)
        .getAllByRole("button")
        .map((button) => button.getAttribute("aria-label")),
    ).toEqual(["Etkinleştir: Murat Örnek"]);
    expect(screen.getByText("2 personel · 1 aktif")).toBeVisible();
  });

  it("liste ya da ayar okunamazsa mesaj uyarıda görünür", async () => {
    managerApi({
      "GET /api/settings": () =>
        json(500, { message: "Beklenmeyen bir hata oluştu." }),
      "GET /api/staff": () =>
        json(500, { message: "Beklenmeyen bir hata oluştu." }),
    });
    renderAt("/ayarlar");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Beklenmeyen bir hata oluştu.",
    );
    await openStaffTab();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Beklenmeyen bir hata oluştu.",
    );
  });

  it("Vazgeç kaydedilmemiş değişikliği siler; kayıtlı değerler geri gelir", async () => {
    const fetchMock = managerApi();
    renderAt("/ayarlar");

    const name = await screen.findByLabelText("Servis adı");
    await userEvent.clear(name);
    await userEvent.type(name, "Başka Ad");
    await userEvent.click(screen.getByRole("button", { name: "Vazgeç" }));

    expect(name).toHaveValue("Deneme Oto Servis");
    expect(sentRequest(fetchMock, "PUT", "/api/settings")).toBeUndefined();
  });

  it("sayfanın h1 başlığı var; sekmeler ayarları böler", async () => {
    managerApi();
    renderAt("/ayarlar");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Ayarlar" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("tab", { name: "Servis ve fatura", selected: true }),
    ).toBeVisible();
    expect(
      screen.getByRole("tabpanel", { name: "Servis ve fatura" }),
    ).toContainElement(await screen.findByLabelText("Servis adı"));
  });
});
