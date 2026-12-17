import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import {
  json,
  mockApi,
  renderAt,
  SEARCH_BUTTON,
  sentRequest,
  SYNTHETIC_CARD,
  SYNTHETIC_ME,
  SYNTHETIC_TECHNICIAN,
} from "../../test/api";

const ME = { "GET /api/auth/me": () => json(200, SYNTHETIC_ME) };
const CARD_5 = { "GET /api/vehicles/5": () => json(200, SYNTHETIC_CARD) };

const field = (name: string) => screen.getByRole("textbox", { name });

async function fillVehicle() {
  await userEvent.type(
    await screen.findByRole("textbox", { name: "Plaka" }),
    "34 abc 123",
  );
  await userEvent.type(field("Marka"), "Fiat");
  await userEvent.type(field("Model"), "Egea");
}

async function fillNewOwner() {
  await userEvent.type(field("Ad soyad"), "Elif Örnek");
  await userEvent.type(field("Telefon"), "0555 000 00 01");
}

const save = () =>
  userEvent.click(screen.getByRole("button", { name: "Kaydet" }));

function sentBody(fetchMock: ReturnType<typeof mockApi>) {
  return JSON.parse(
    String(sentRequest(fetchMock, "POST", "/api/vehicles")?.body),
  );
}

describe("NewVehiclePage [FR-04]", () => {
  it("aramadan gelen plaka alanı dolu açılır", async () => {
    mockApi(ME);
    renderAt("/araclar/yeni?plaka=35+XYZ+99");

    expect(await screen.findByRole("textbox", { name: "Plaka" })).toHaveValue(
      "35 XYZ 99",
    );
  });

  it("form açıkken aramadan gelen plaka, yazılmış değerin yerine geçer [FR-03]", async () => {
    mockApi({
      ...ME,
      "GET /api/search?q=35xyz99": () =>
        json(200, {
          hits: [],
          plate_candidate: "35 XYZ 99",
          plate_candidate_foreign: false,
          truncated: false,
        }),
    });
    renderAt("/araclar/yeni");
    await userEvent.type(
      await screen.findByRole("textbox", { name: "Plaka" }),
      "34",
    );

    await userEvent.click(screen.getByRole("button", { name: SEARCH_BUTTON }));
    await userEvent.type(
      screen.getByRole("searchbox", { name: "Araç ara" }),
      "35xyz99",
    );
    await screen.findByText(/için kayıtlı araç yok/);
    await userEvent.click(
      screen.getByRole("link", { name: "Yeni araç olarak kaydet" }),
    );

    expect(field("Plaka")).toHaveValue("35 XYZ 99");
  });

  it("aramadan gelen yabancı plaka işaretli açılır", async () => {
    mockApi(ME);
    renderAt("/araclar/yeni?plaka=AB123&yabanci=1");

    expect(await screen.findByRole("textbox", { name: "Plaka" })).toHaveValue(
      "AB123",
    );
    expect(
      screen.getByRole("checkbox", { name: "Yabancı plaka" }),
    ).toBeChecked();
  });

  it("yeni müşteriyle kayıt istek gövdesini gönderir ve bu araçla kabul formunu açar", async () => {
    const fetchMock = mockApi({
      ...ME,
      ...CARD_5,
      "POST /api/vehicles": () => json(201, { id: 5 }),
    });
    const router = renderAt("/araclar/yeni");
    await fillVehicle();
    await userEvent.type(
      field("Şasi numarası (isteğe bağlı)"),
      "VF1RFB00X56123456",
    );
    await userEvent.type(
      screen.getByRole("spinbutton", { name: "Model yılı (isteğe bağlı)" }),
      "2019",
    );
    await fillNewOwner();
    await userEvent.click(screen.getByRole("radio", { name: "Şirket" }));
    await userEvent.click(
      screen.getByRole("checkbox", { name: "İletişim izni var" }),
    );

    await save();

    expect(
      await screen.findByRole("heading", { name: "Araç kabulü" }),
    ).toBeVisible();
    expect(router.state.location.pathname).toBe("/araclar/5/kabul");
    expect(sentBody(fetchMock)).toEqual({
      plate: "34 abc 123",
      plate_foreign: false,
      brand: "Fiat",
      model: "Egea",
      vin: "VF1RFB00X56123456",
      model_year: 2019,
      color: null,
      owner: {
        full_name: "Elif Örnek",
        phone: "0555 000 00 01",
        kind: "company",
        contact_consent: true,
      },
    });
  });

  it("yabancı plaka işareti gövdeye girer", async () => {
    const fetchMock = mockApi({
      ...ME,
      ...CARD_5,
      "POST /api/vehicles": () => json(201, { id: 5 }),
    });
    renderAt("/araclar/yeni");
    await fillVehicle();
    await userEvent.click(
      screen.getByRole("checkbox", { name: "Yabancı plaka" }),
    );
    await fillNewOwner();

    await save();

    await screen.findByRole("heading", { name: "Araç kabulü" });
    expect(sentBody(fetchMock).plate_foreign).toBe(true);
  });

  it.each([
    ["plate", "Plaka", "Plaka biçimi geçersiz."],
    [
      "vin",
      "Şasi numarası (isteğe bağlı)",
      "Şasi numarası 17 karakter olmalı.",
    ],
    ["owner.phone", "Telefon", "Telefon 5 ile başlayan 10 haneli olmalıdır."],
  ])(
    "sunucunun %s alan hatası o alanın altında ve uyarıda görünür",
    async (name, label, message) => {
      mockApi({
        ...ME,
        "POST /api/vehicles": () => json(400, { message, field: name }),
      });
      renderAt("/araclar/yeni");
      await fillVehicle();
      await fillNewOwner();

      await save();

      expect(await screen.findByRole("alert")).toHaveTextContent(message);
      expect(field(label)).toHaveAttribute("aria-invalid", "true");
      expect(field(label)).toHaveAccessibleDescription(message);
      expect(field("Marka")).not.toHaveAttribute("aria-invalid");
    },
  );

  it("aynı plaka var olan araç kartına bağlantıyla reddedilir", async () => {
    mockApi({
      ...ME,
      "POST /api/vehicles": () =>
        json(409, {
          message: "34 ABC 123 plakası zaten kayıtlı.",
          field: "plate",
          existing_id: 3,
        }),
    });
    renderAt("/araclar/yeni");
    await fillVehicle();
    await fillNewOwner();

    await save();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "34 ABC 123 plakası zaten kayıtlı.",
    );
    expect(
      screen.getByRole("link", { name: "Mevcut araç kartını aç" }),
    ).toHaveAttribute("href", "/araclar/3");
    expect(field("Plaka")).toHaveAttribute("aria-invalid", "true");
  });

  it("kayıtlı müşteri aranıp seçilince gövdede yalnız kimliği gider", async () => {
    const fetchMock = mockApi({
      ...ME,
      ...CARD_5,
      "GET /api/customers?q=elif": () =>
        json(200, [
          {
            id: 12,
            full_name: "Elif Örnek",
            phone_masked: "0555 *** ** 01",
            kind: "person",
          },
        ]),
      "POST /api/vehicles": () => json(201, { id: 5 }),
    });
    renderAt("/araclar/yeni");
    await fillVehicle();
    await userEvent.click(
      screen.getByRole("radio", { name: "Kayıtlı müşteri" }),
    );
    await userEvent.type(field("Müşteri ara"), "elif");
    await userEvent.click(
      await screen.findByRole("radio", {
        name: "Elif Örnek · 0555 *** ** 01 · Kişi",
      }),
    );

    await save();

    await screen.findByRole("heading", { name: "Araç kabulü" });
    expect(sentBody(fetchMock).owner).toEqual({ customer_id: 12 });
  });

  it("kayıtlı müşteri seçilmeden kaydedilmez ve istek gitmez", async () => {
    const fetchMock = mockApi(ME);
    renderAt("/araclar/yeni");
    await fillVehicle();
    await userEvent.click(
      screen.getByRole("radio", { name: "Kayıtlı müşteri" }),
    );

    await save();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Sahip olarak kayıtlı bir müşteri seçin.",
    );
    expect(sentRequest(fetchMock, "POST", "/api/vehicles")).toBeUndefined();
  });

  it("aramada müşteri yoksa bunu söyler", async () => {
    mockApi({ ...ME, "GET /api/customers?q=zeynep": () => json(200, []) });
    renderAt("/araclar/yeni");
    await userEvent.click(
      await screen.findByRole("radio", { name: "Kayıtlı müşteri" }),
    );

    await userEvent.type(field("Müşteri ara"), "zeynep");

    expect(
      await screen.findByText("Bu aramayla kayıtlı müşteri yok."),
    ).toBeVisible();
  });

  it("formda TCKN ya da VKN alanı yoktur [BR-07]", async () => {
    mockApi(ME);
    renderAt("/araclar/yeni");
    await screen.findByRole("textbox", { name: "Plaka" });

    const names = screen
      .getAllByRole("textbox")
      .map((box) => box.getAttribute("name"));
    expect(names.join(" ")).not.toMatch(/tc|kimlik|vergi|vkn|tax/i);
    expect(screen.queryByText(/TC Kimlik|Vergi/i)).not.toBeInTheDocument();
  });

  it("teknisyen formu görmez; yetki yok durumu görünür [ADR-009]", async () => {
    mockApi({ "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN) });
    renderAt("/araclar/yeni");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Araç kaydını yalnız danışman ve servis sahibi açabilir.",
    );
    expect(screen.queryByRole("textbox", { name: "Plaka" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Kaydet" })).toBeNull();
  });
});
