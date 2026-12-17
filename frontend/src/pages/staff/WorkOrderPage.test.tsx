import { act, screen, within } from "@testing-library/react";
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
} from "../../test/api";
import { DETAIL } from "../../test/workOrders";

const ME = {
  "GET /api/auth/me": () => json(200, SYNTHETIC_ME),
  "GET /api/work-orders/7": () => json(200, DETAIL),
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
  complaint: "Fren sesi.\nKlima soğutmuyor.",
  handed_over_by: "Elif Örnek",
  handed_over_at: "2026-10-22T07:00:00Z",
  received_by: "Murat Kaya",
  photos: [
    { id: 11, angle: "front" },
    { id: 12, angle: "rear" },
    { id: 13, angle: "left" },
    { id: 14, angle: "right" },
    { id: 15, angle: "damage" },
  ],
};

function fact(term: string) {
  return screen.getByText(term, { selector: "dt" }).nextElementSibling;
}

/** Sayfanın bölümleri sekmelerdedir; sekme adı sayıyı da içerir ("Fotoğraflar 5"). */
const openTab = (name: RegExp) =>
  userEvent.click(screen.getByRole("tab", { name }));

/** Başlık kartı; durum rozeti adımlarda da yazıldığı için yalnız kartta aranır. */
const header = () =>
  within(screen.getByRole("region", { name: /^İş emri \d{4}-\d{4}$/ }));

describe("WorkOrderPage [FR-05]", () => {
  it("iş emri numarasını, durumu ve kilitli kabul belgesini gösterir", async () => {
    mockApi({
      ...ME,
      "GET /api/work-orders/7/intake": () => json(200, RECORD),
    });
    renderAt("/is-emirleri/7");

    expect(
      await screen.findByRole("heading", { name: "İş emri 2026-0001" }),
    ).toBeVisible();
    expect(header().getByText("Açık")).toBeVisible();
    await openTab(/^Geçmiş/);
    expect(screen.getByText("Kilitli")).toBeVisible();
    expect(fact("Giriş km")).toHaveTextContent("84.300 km");
    expect(fact("Teslim eden")).toHaveTextContent("Elif Örnek");
    // 07:00 UTC, İstanbul saatiyle 10:00 (BR-15).
    expect(fact("Teslim zamanı")).toHaveTextContent("22.10.2026 10:00");
    expect(fact("Teslim alan")).toHaveTextContent("Murat Kaya");
    expect(screen.queryByText("Düşük km gerekçesi")).not.toBeInTheDocument();
    expect(screen.getByText(/Klima soğutmuyor/)).toBeVisible();
    await openTab(/^Fotoğraflar/);
    const photos = within(
      screen.getByRole("list", { name: "Kabul fotoğrafları" }),
    );
    expect(photos.getByRole("img", { name: "Ön fotoğrafı" })).toHaveAttribute(
      "src",
      "/api/photos/11",
    );
    expect(photos.getByRole("img", { name: "Hasar fotoğrafı" })).toBeVisible();
    expect(screen.getByRole("link", { name: "Araç kartı" })).toHaveAttribute(
      "href",
      "/araclar/5",
    );
    expect(
      screen.queryByRole("button", { name: /düzenle/i }),
    ).not.toBeInTheDocument();
  });

  it("düşük km gerekçesi varsa gösterilir [BR-08]", async () => {
    mockApi({
      ...ME,
      "GET /api/work-orders/7/intake": () =>
        json(200, { ...RECORD, km_in: 1200, km_reason: "Gösterge değişti" }),
    });
    renderAt("/is-emirleri/7");

    await screen.findByRole("heading", { name: "İş emri 2026-0001" });
    await openTab(/^Geçmiş/);
    expect(screen.getByText("Gösterge değişti")).toBeVisible();
  });

  it("birden çok hasar fotoğrafı sırayla numaralanır", async () => {
    mockApi({
      ...ME,
      "GET /api/work-orders/7/intake": () =>
        json(200, {
          ...RECORD,
          photos: [...RECORD.photos, { id: 16, angle: "damage" }],
        }),
    });
    renderAt("/is-emirleri/7");

    await screen.findByRole("heading", { name: "İş emri 2026-0001" });
    await openTab(/^Fotoğraflar/);
    expect(
      screen.getAllByRole("img").map((image) => image.getAttribute("alt")),
    ).toEqual([
      "Ön fotoğrafı",
      "Arka fotoğrafı",
      "Sol fotoğrafı",
      "Sağ fotoğrafı",
      "Hasar 1 fotoğrafı",
      "Hasar 2 fotoğrafı",
    ]);
  });

  it("yetkisiz ya da olmayan iş emrinde sunucunun mesajı görünür", async () => {
    mockApi({
      ...ME,
      "GET /api/work-orders/7/intake": () =>
        json(403, { message: "Bu işlem için yetkiniz yok." }),
    });
    renderAt("/is-emirleri/7");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Bu işlem için yetkiniz yok.",
    );
  });
});

const IN_PROGRESS: WorkOrderOut = {
  ...DETAIL,
  status: "in_progress",
  transitions: ["awaiting_parts", "cancelled"],
};

/** Yanıtı testin elinde tutan istek: `answer` çağrılana kadar bekler. */
function held() {
  let answer: (response: Response) => void = () => undefined;
  const handler = () =>
    new Promise<Response>((resolve) => {
      answer = resolve;
    });
  return { handler, answer: (response: Response) => answer(response) };
}

describe("Başka iş emrine geçiş [FR-07]", () => {
  it("eski iş emrinin geç gelen yanıtı açık olanın yerine geçmez", async () => {
    const move = held();
    const other: WorkOrderOut = {
      ...IN_PROGRESS,
      id: 8,
      number: "2026-0008",
    };
    mockApi({
      ...ME,
      "GET /api/work-orders/7": () => json(200, IN_PROGRESS),
      "GET /api/work-orders/7/intake": () => json(200, RECORD),
      "POST /api/work-orders/7/transitions": move.handler,
      "GET /api/work-orders/8": () => json(200, other),
      "GET /api/work-orders/8/intake": () =>
        json(200, { ...RECORD, work_order_id: 8, number: "2026-0008" }),
    });
    const router = renderAt("/is-emirleri/7");

    await userEvent.click(
      await screen.findByRole("button", { name: "Durumu değiştir" }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Parça bekliyor" }),
    );
    await act(() => router.navigate("/is-emirleri/8"));
    expect(
      await screen.findByRole("heading", { name: "İş emri 2026-0008" }),
    ).toBeVisible();
    move.answer(await json(200, { ...IN_PROGRESS, status: "awaiting_parts" }));
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20));
    });

    expect(
      screen.getByRole("heading", { name: "İş emri 2026-0008" }),
    ).toBeVisible();
  });
});

describe("Geçiş sürerken [FR-07]", () => {
  it("diğer geçiş ve iptal düğmeleri kapalıdır", async () => {
    const move = held();
    mockApi({
      ...ME,
      "GET /api/work-orders/7": () => json(200, IN_PROGRESS),
      "GET /api/work-orders/7/intake": () => json(200, RECORD),
      "POST /api/work-orders/7/transitions": move.handler,
    });
    renderAt("/is-emirleri/7");

    await userEvent.click(
      await screen.findByRole("button", { name: "Durumu değiştir" }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Parça bekliyor" }),
    );

    expect(screen.getByRole("button", { name: "İptal et" })).toBeDisabled();
  });
});

describe("Onay isteğini geri çekme [BR-12, UC-06 7a]", () => {
  it("Onay bekliyor'da danışman iş emrini Teşhis'e döndürür", async () => {
    const awaiting: WorkOrderOut = {
      ...DETAIL,
      status: "awaiting_approval",
      transitions: ["diagnosis", "cancelled"],
    };
    const fetchMock = mockApi({
      ...ME,
      "GET /api/work-orders/7": () => json(200, awaiting),
      "GET /api/work-orders/7/intake": () => json(200, RECORD),
      "POST /api/work-orders/7/transitions": () =>
        json(200, { ...awaiting, status: "diagnosis", transitions: [] }),
    });
    renderAt("/is-emirleri/7");

    await userEvent.click(
      await screen.findByRole("button", { name: "Durumu değiştir" }),
    );
    await userEvent.click(
      await screen.findByRole("button", {
        name: "Onay isteğini geri çek (Teşhis'e dön)",
      }),
    );

    const sent = sentRequest(
      fetchMock,
      "POST",
      "/api/work-orders/7/transitions",
    );
    expect(JSON.parse(String(sent?.body))).toEqual({ to_status: "diagnosis" });
    expect(header().getByText("Teşhis")).toBeVisible();
  });
});

describe("Durum adımları [FR-07]", () => {
  const current = () =>
    within(screen.getByRole("list", { name: "İş emri durumu" }))
      .getAllByRole("listitem")
      .find((step) => step.getAttribute("aria-current") === "step");

  it("geçerli adım iş emrinin durumudur", async () => {
    mockApi({
      ...ME,
      "GET /api/work-orders/7": () =>
        json(200, { ...DETAIL, status: "diagnosis" }),
      "GET /api/work-orders/7/intake": () => json(200, RECORD),
    });
    renderAt("/is-emirleri/7");

    await screen.findByRole("heading", { name: "İş emri 2026-0001" });
    expect(current()).toHaveTextContent("Teşhis");
    expect(screen.queryByText(/adımında/)).not.toBeInTheDocument();
  });

  it("Parça bekliyor'da İşlemde geçerlidir ve durum metinle yazılır", async () => {
    mockApi({
      ...ME,
      "GET /api/work-orders/7": () =>
        json(200, { ...DETAIL, status: "awaiting_parts" }),
      "GET /api/work-orders/7/intake": () => json(200, RECORD),
    });
    renderAt("/is-emirleri/7");

    await screen.findByRole("heading", { name: "İş emri 2026-0001" });
    expect(current()).toHaveTextContent("İşlemde");
    expect(
      screen.getByText("Parça bekliyor · iş İşlemde adımında bekliyor"),
    ).toBeVisible();
  });

  it("iptalde adımlar iptalden önceki adımda durur ve İptal metinle yazılır", async () => {
    const entry = (to_status: WorkOrderOut["status"]) => ({
      from_status: null,
      to_status,
      changed_at: "2026-10-22T07:00:00Z",
      staff_name: "Murat Kaya",
      reason: null,
    });
    mockApi({
      ...ME,
      "GET /api/work-orders/7": () =>
        json(200, {
          ...DETAIL,
          status: "cancelled",
          cancel_reason: "Müşteri vazgeçti.",
          transitions: [],
          history: [entry("open"), entry("diagnosis"), entry("cancelled")],
        }),
      "GET /api/work-orders/7/intake": () => json(200, RECORD),
    });
    renderAt("/is-emirleri/7");

    await screen.findByRole("heading", { name: "İş emri 2026-0001" });
    expect(current()).toHaveTextContent("Teşhis");
    expect(
      screen.getByText("İptal edildi · Teşhis adımında durdu"),
    ).toBeVisible();
  });
});
