import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_CARD as CARD,
  SYNTHETIC_ME,
  SYNTHETIC_TECHNICIAN,
} from "../../test/api";

const ME = { "GET /api/auth/me": () => json(200, SYNTHETIC_ME) };
const LAST = { km: 84260, read_at: "2026-06-12T07:00:00Z" };
const CARD_5 = (card = {}) => ({
  "GET /api/vehicles/5": () => json(200, { ...CARD, ...card }),
});
const POST = "/api/vehicles/5/intakes";
const REQUIRED = ["Ön", "Arka", "Sol", "Sağ"];

/** Sentetik fotoğraf dosyası; içerik denetimi sunucudadır. */
const photo = (name: string) =>
  new File(["jpeg"], `${name}.jpg`, { type: "image/jpeg" });

async function upload(label: string, ...names: string[]) {
  await userEvent.upload(
    screen.getByLabelText(label),
    names.map((name) => photo(name)),
  );
}

async function fillForm({ km = "84300", angles = REQUIRED } = {}) {
  await userEvent.type(
    await screen.findByRole("spinbutton", { name: "Giriş km" }),
    km,
  );
  await userEvent.type(
    screen.getByRole("textbox", { name: "Şikâyet" }),
    "Fren sesi.",
  );
  for (const angle of angles) {
    await upload(`${angle} fotoğrafı`, angle);
  }
  await userEvent.click(
    screen.getByRole("checkbox", { name: "Beyanı okudum, onaylıyorum" }),
  );
}

const submit = () =>
  userEvent.click(
    screen.getByRole("button", { name: "Kabul et ve iş emri aç" }),
  );

function sentForm(fetchMock: ReturnType<typeof mockApi>) {
  return sentRequest(fetchMock, "POST", POST)?.body as FormData | undefined;
}

describe("IntakePage [FR-05]", () => {
  it("son okumayı gösterir; teslim eden araç sahibinin adıyla dolu gelir", async () => {
    mockApi({ ...ME, ...CARD_5({ last_reading: LAST }) });
    renderAt("/araclar/5/kabul");

    const km = await screen.findByRole("spinbutton", { name: "Giriş km" });
    expect(km).toHaveAccessibleDescription("Son okuma 84.260 km (12.06.2026)");
    expect(
      screen.getByRole("textbox", { name: "Teslim edenin adı" }),
    ).toHaveValue("Elif Örnek");
    expect(screen.getByText("34 ABC 123")).toBeVisible();
    expect(screen.getByLabelText("Ön fotoğrafı")).toHaveAttribute(
      "capture",
      "environment",
    );
  });

  it("formu multipart gönderir ve açılan iş emrine geçer", async () => {
    const fetchMock = mockApi({
      ...ME,
      ...CARD_5({ last_reading: LAST }),
      [`POST ${POST}`]: () =>
        json(201, { work_order_id: 7, number: "2026-0001" }),
      "GET /api/work-orders/7": () =>
        json(404, { message: "İş emri bulunamadı." }),
      "GET /api/work-orders/7/intake": () =>
        json(404, { message: "İş emri bulunamadı." }),
    });
    const router = renderAt("/araclar/5/kabul");
    await fillForm();
    await upload("Hasar fotoğrafları", "hasar-1", "hasar-2");

    await submit();

    await screen.findByText("İş emri bulunamadı.");
    expect(router.state.location.pathname).toBe("/is-emirleri/7");
    const form = sentForm(fetchMock);
    expect(form?.get("km_in")).toBe("84300");
    expect(form?.get("complaint")).toBe("Fren sesi.");
    expect(form?.get("handed_over_by")).toBe("Elif Örnek");
    expect(form?.get("declaration_accepted")).toBe("true");
    expect(form?.has("km_reason")).toBe(false);
    expect((form?.get("photo_left") as File).name).toBe("Sol.jpg");
    expect(
      form?.getAll("photo_damage").map((file) => (file as File).name),
    ).toEqual(["hasar-1.jpg", "hasar-2.jpg"]);
  });

  it("randevudan açılan kabul randevu kimliğini gönderir [FR-05, FR-16]", async () => {
    const fetchMock = mockApi({
      ...ME,
      ...CARD_5({ last_reading: LAST }),
      [`POST ${POST}`]: () =>
        json(201, { work_order_id: 7, number: "2026-0001" }),
      "GET /api/work-orders/7": () =>
        json(404, { message: "İş emri bulunamadı." }),
      "GET /api/work-orders/7/intake": () =>
        json(404, { message: "İş emri bulunamadı." }),
    });
    renderAt("/araclar/5/kabul?randevu=3");
    await fillForm();

    await submit();

    await screen.findByText("İş emri bulunamadı.");
    expect(sentForm(fetchMock)?.get("appointment_id")).toBe("3");
  });

  it("km son okumadan düşükse gerekçe alanı açılır ve gerekçe gider [BR-08]", async () => {
    const fetchMock = mockApi({
      ...ME,
      ...CARD_5({ last_reading: LAST }),
      [`POST ${POST}`]: () =>
        json(400, { message: "Gerekçe yazın.", field: "km_reason" }),
    });
    renderAt("/araclar/5/kabul");
    await fillForm({ km: "84259" });

    await userEvent.type(
      screen.getByRole("textbox", { name: "Düşük km gerekçesi" }),
      "Gösterge değişti",
    );
    await submit();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Gerekçe yazın.",
    );
    expect(sentForm(fetchMock)?.get("km_reason")).toBe("Gösterge değişti");
    expect(
      screen.getByRole("textbox", { name: "Düşük km gerekçesi" }),
    ).toHaveAccessibleDescription("Gerekçe yazın.");
  });

  it("sunucu gerekçe isterse alan açılır; fotoğraflar seçili kalır ve gerekçeyle yeniden gider [BR-08]", async () => {
    const fetchMock = mockApi({
      ...ME,
      ...CARD_5({ last_reading: null }),
      [`POST ${POST}`]: () =>
        json(400, {
          message:
            "Giriş km'si son okumadan (90.000 km) düşük. Gerekçeyi yazın.",
          field: "km_reason",
        }),
    });
    renderAt("/araclar/5/kabul");
    await fillForm({ km: "80000" });
    await submit();

    expect(await screen.findByRole("alert")).toHaveTextContent("90.000 km");
    await userEvent.type(
      screen.getByRole("textbox", { name: "Düşük km gerekçesi" }),
      "Gösterge değişti",
    );
    await submit();

    const posts = fetchMock.mock.calls.filter(
      ([input, init]) => String(input) === POST && init?.method === "POST",
    );
    expect(posts).toHaveLength(2);
    const form = posts.at(-1)?.[1]?.body as FormData;
    expect(form.get("km_reason")).toBe("Gösterge değişti");
    expect(
      ["front", "rear", "left", "right"].map(
        (angle) => (form.get(`photo_${angle}`) as File).name,
      ),
    ).toEqual(["Ön.jpg", "Arka.jpg", "Sol.jpg", "Sağ.jpg"]);
  });

  it("gerekçe en fazla 200 karakter yazılabilir [BR-08]", async () => {
    mockApi({ ...ME, ...CARD_5({ last_reading: LAST }) });
    renderAt("/araclar/5/kabul");
    await fillForm({ km: "84259" });
    const reason = screen.getByRole("textbox", { name: "Düşük km gerekçesi" });

    await userEvent.click(reason);
    await userEvent.paste("a".repeat(201));

    expect(reason).toHaveValue("a".repeat(200));
  });

  it("km son okumaya eşitse gerekçe alanı yoktur [BR-08]", async () => {
    mockApi({ ...ME, ...CARD_5({ last_reading: LAST }) });
    renderAt("/araclar/5/kabul");
    await userEvent.type(
      await screen.findByRole("spinbutton", { name: "Giriş km" }),
      "84260",
    );
    expect(
      screen.queryByRole("textbox", { name: "Düşük km gerekçesi" }),
    ).not.toBeInTheDocument();
  });

  it("zorunlu açı eksikse istek gitmez ve eksik açılar yazılır [BR-08]", async () => {
    const fetchMock = mockApi({ ...ME, ...CARD_5() });
    renderAt("/araclar/5/kabul");
    await fillForm({ angles: ["Ön", "Arka"] });

    await submit();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Zorunlu fotoğraflar eksik: sol, sağ.",
    );
    expect(sentForm(fetchMock)).toBeUndefined();
    expect(
      screen.getByText("2/4 zorunlu açı tamam · hasar varsa ekleyin"),
    ).toBeVisible();
  });

  it("sunucu bir fotoğrafı reddederse hata o açının kutusunda görünür [ADR-012]", async () => {
    mockApi({
      ...ME,
      ...CARD_5(),
      [`POST ${POST}`]: () =>
        json(400, {
          message: "Dosya bir JPEG ya da PNG fotoğraf değil.",
          field: "photos.left",
        }),
    });
    renderAt("/araclar/5/kabul");
    await fillForm();

    await submit();

    await screen.findByRole("alert");
    expect(screen.getByLabelText("Sol fotoğrafı")).toHaveAccessibleDescription(
      "Dosya bir JPEG ya da PNG fotoğraf değil.",
    );
    expect(screen.getByLabelText("Ön fotoğrafı")).toHaveAccessibleDescription(
      "Seçildi",
    );

    await upload("Sol fotoğrafı", "sol-yeni");

    expect(screen.getByLabelText("Sol fotoğrafı")).toHaveAccessibleDescription(
      "Seçildi",
    );
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("araya giren açık iş emri 409 alır; o iş emrine bağlantı görünür [BR-08]", async () => {
    mockApi({
      ...ME,
      ...CARD_5(),
      [`POST ${POST}`]: () =>
        json(409, {
          message: "Bu aracın açık iş emri var (2026-0003).",
          field: "vehicle_id",
          existing_id: 3,
        }),
    });
    renderAt("/araclar/5/kabul");
    await fillForm();

    await submit();

    expect(
      await screen.findByRole("link", { name: "Açık iş emrini aç" }),
    ).toHaveAttribute("href", "/is-emirleri/3");
  });

  it("hasar fotoğrafları sayılır ve kaldırılabilir", async () => {
    mockApi({ ...ME, ...CARD_5() });
    renderAt("/araclar/5/kabul");
    await screen.findByRole("spinbutton", { name: "Giriş km" });
    const damage = screen.getByLabelText("Hasar fotoğrafları");
    expect(damage).toHaveAccessibleDescription("İsteğe bağlı");

    await upload("Hasar fotoğrafları", "hasar-1", "hasar-2");
    expect(damage).toHaveAccessibleDescription("2 fotoğraf seçildi");

    await userEvent.click(
      screen.getByRole("button", { name: "Hasar fotoğraflarını kaldır" }),
    );
    expect(damage).toHaveAccessibleDescription("İsteğe bağlı");
  });

  it("açık iş emri olan araçta form yerine iş emrine bağlantı görünür [BR-08]", async () => {
    mockApi({
      ...ME,
      ...CARD_5({ open_work_order: { id: 2, number: "2026-0412" } }),
    });
    renderAt("/araclar/5/kabul");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Bu aracın açık iş emri var (2026-0412).",
    );
    expect(
      screen.getByRole("link", { name: "Açık iş emrini aç" }),
    ).toHaveAttribute("href", "/is-emirleri/2");
    expect(
      screen.queryByRole("button", { name: "Kabul et ve iş emri aç" }),
    ).not.toBeInTheDocument();
  });

  it("teknisyen formu görmez [ADR-009]", async () => {
    mockApi({ "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN) });
    renderAt("/araclar/5/kabul");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Araç kabulünü yalnız danışman ve servis sahibi yapabilir.",
    );
  });

  it("olmayan araçta sunucunun mesajı görünür", async () => {
    mockApi({
      ...ME,
      "GET /api/vehicles/5": () => json(404, { message: "Araç bulunamadı." }),
    });
    renderAt("/araclar/5/kabul");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Araç bulunamadı.",
    );
  });
});
