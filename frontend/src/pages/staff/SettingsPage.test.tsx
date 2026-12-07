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
};
const ROW_ADVISOR = {
  id: 2,
  full_name: "Murat Örnek",
  username: "murat",
  role: "advisor",
  active: true,
  must_change_password: false,
};
const SETTINGS = {
  name: "Deneme Oto Servis",
  phone: "2125550000",
  address: "Deneme Mah. Örnek Sok. No: 1",
  hourly_rate_try: 1500,
  default_vat_rate: 10,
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

const openStaffTab = async () =>
  userEvent.click(await screen.findByRole("tab", { name: "Personel" }));

describe("SettingsPage [FR-02]", () => {
  it("danışman ayarları açamaz; sayfa ayar ve personel istemez", async () => {
    const fetchMock = mockApi({
      "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
    });
    renderAt("/ayarlar");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Bu sayfayı yalnız yönetici açabilir.",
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
  });

  it("kaydet formdaki değerleri gönderir ve sonucu bildirir", async () => {
    const fetchMock = managerApi({
      "GET /api/settings": () => json(200, null),
      "PUT /api/settings": () => json(200, SETTINGS),
    });
    renderAt("/ayarlar");

    await userEvent.type(await screen.findByLabelText("Servis adı"), "Yeni Ad");
    await userEvent.type(screen.getByLabelText("Telefon"), "0212 555 00 00");
    await userEvent.type(screen.getByLabelText("Adres"), "Deneme Sok. 1");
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

    const row = (await screen.findByRole("rowheader", { name: "Murat Örnek" }))
      .parentElement as HTMLElement;
    expect(within(row).getByText("murat")).toBeVisible();
    expect(
      within(row).getByRole("combobox", { name: "Rol: Murat Örnek" }),
    ).toHaveValue("advisor");
    expect(within(row).getByText("Aktif")).toBeVisible();
  });

  it("personel ekleme formu gönderir; yeni satır ve bildirim görünür", async () => {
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

    await userEvent.type(
      await screen.findByLabelText("Ad soyad"),
      "Hasan Örnek",
    );
    const form = screen.getByRole("form", { name: "Personel ekle" });
    await userEvent.type(within(form).getByLabelText("Kullanıcı adı"), "hasan");
    await userEvent.selectOptions(
      within(form).getByRole("combobox", { name: "Rol" }),
      "Teknisyen",
    );
    await userEvent.type(
      within(form).getByLabelText("Geçici parola"),
      "gecici-parola-1",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Personel ekle" }),
    );

    expect(await screen.findByRole("status")).toHaveTextContent(
      "Personel eklendi: Hasan Örnek.",
    );
    expect(
      screen.getByRole("rowheader", { name: "Hasan Örnek" }).parentElement,
    ).toHaveTextContent("Aktif, geçici parola");
    expect(bodyOf(fetchMock, "POST", "/api/staff")).toEqual({
      full_name: "Hasan Örnek",
      username: "hasan",
      role: "technician",
      temp_password: "gecici-parola-1",
    });
    expect(within(form).getByLabelText("Ad soyad")).toHaveValue("");
  });

  it("aynı kullanıcı adında sunucunun mesajı formda görünür", async () => {
    managerApi({
      "POST /api/staff": () =>
        json(409, { message: "Bu kullanıcı adı zaten kullanılıyor." }),
    });
    renderAt("/ayarlar");
    await openStaffTab();

    await userEvent.type(await screen.findByLabelText("Ad soyad"), "Murat");
    const form = screen.getByRole("form", { name: "Personel ekle" });
    await userEvent.type(within(form).getByLabelText("Kullanıcı adı"), "murat");
    await userEvent.type(
      within(form).getByLabelText("Geçici parola"),
      "gecici-parola-1",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Personel ekle" }),
    );

    expect(await within(form).findByRole("alert")).toHaveTextContent(
      "Bu kullanıcı adı zaten kullanılıyor.",
    );
  });

  it("rol seçimi PATCH gönderir ve satırı günceller", async () => {
    const fetchMock = managerApi({
      "PATCH /api/staff/2": () =>
        json(200, { ...ROW_ADVISOR, role: "technician" }),
    });
    renderAt("/ayarlar");
    await openStaffTab();

    const select = await screen.findByRole("combobox", {
      name: "Rol: Murat Örnek",
    });
    await userEvent.selectOptions(select, "Teknisyen");

    expect(await screen.findByRole("status")).toHaveTextContent(
      "Rol değişti: Murat Örnek, Teknisyen.",
    );
    expect(select).toHaveValue("technician");
    expect(bodyOf(fetchMock, "PATCH", "/api/staff/2")).toEqual({
      role: "technician",
    });
  });

  it("son yöneticinin rolü değişmezse mesaj görünür ve seçim eski değere döner (BR-16)", async () => {
    managerApi({
      "PATCH /api/staff/1": () =>
        json(409, { message: "Sistemde en az bir aktif yönetici kalmalıdır." }),
    });
    renderAt("/ayarlar");
    await openStaffTab();

    const select = await screen.findByRole("combobox", {
      name: "Rol: Deniz Örnek",
    });
    await userEvent.selectOptions(select, "Danışman");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Sistemde en az bir aktif yönetici kalmalıdır.",
    );
    expect(select).toHaveValue("manager");
  });

  it("pasifleştirme onay ister; vazgeçince istek gitmez", async () => {
    const fetchMock = managerApi();
    renderAt("/ayarlar");
    await openStaffTab();

    await userEvent.click(
      await screen.findByRole("button", { name: "Pasifleştir: Murat Örnek" }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Vazgeç" }));

    expect(
      screen.getByRole("button", { name: "Pasifleştir: Murat Örnek" }),
    ).toBeVisible();
    expect(
      sentRequest(fetchMock, "POST", "/api/staff/2/deactivate"),
    ).toBeUndefined();
  });

  it("onaylanan pasifleştirme satırı Pasif yapar ve düğmeyi kaldırır", async () => {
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

    expect(await screen.findByRole("status")).toHaveTextContent(
      "Pasifleştirildi: Murat Örnek.",
    );
    const row = screen.getByRole("rowheader", { name: "Murat Örnek" })
      .parentElement as HTMLElement;
    expect(within(row).getByText("Pasif")).toBeVisible();
    expect(within(row).queryByRole("button")).not.toBeInTheDocument();
    expect(
      within(row).getByRole("combobox", { name: "Rol: Murat Örnek" }),
    ).toBeDisabled();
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
