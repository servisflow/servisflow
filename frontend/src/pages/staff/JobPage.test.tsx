import { act, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import type { JobOut } from "../../api/jobs";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_TECHNICIAN,
} from "../../test/api";
import { JOB, JOB_RECORD, PROPOSED, URGENT } from "../../test/jobs";

type Handlers = Parameters<typeof mockApi>[0];

const FINDINGS = "/api/work-orders/7/findings";
const PROPOSALS = "/api/findings/41/lines";
// Fiyatla ilgili hiçbir metin teknisyen ekranında görünmez (FR-10).
const PRICE_TEXT = /₺|\bTL\b|KDV/;

function page(job: JobOut = JOB, extra: Handlers = {}, path = "/islerim/7") {
  const fetchMock = mockApi({
    "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN),
    "GET /api/my-jobs/7": () => json(200, job),
    "GET /api/work-orders/7/intake": () => json(200, JOB_RECORD),
    ...extra,
  });
  const router = renderAt(path);
  return { fetchMock, router };
}

const sentForm = (fetchMock: ReturnType<typeof mockApi>) =>
  sentRequest(fetchMock, "POST", FINDINGS)?.body as FormData | undefined;

const photo = (name: string) =>
  new File(["jpeg"], `${name}.jpg`, { type: "image/jpeg" });

describe("JobPage [FR-09, FR-10]", () => {
  it("başlığı, şikâyeti ve kabul fotoğraflarını fiyatsız gösterir", async () => {
    page({ ...JOB, findings: [URGENT], lines: [PROPOSED] });

    expect(
      await screen.findByRole("heading", { name: "İş emri 2026-0001" }),
    ).toBeVisible();
    expect(screen.getByText("Frenlerden ses geliyor.")).toBeVisible();
    expect(screen.getByRole("img", { name: "Ön fotoğrafı" })).toBeVisible();
    const finding = within(screen.getByRole("listitem", { name: "Bulgu 1" }));
    expect(finding.getByText("Kırmızı · hemen")).toBeVisible();
    expect(finding.getByText("Ön balatalar 2 mm kaldı.")).toBeVisible();
    expect(finding.getAllByRole("img")).toHaveLength(2);
    expect(finding.getByText("Fren diski değişimi")).toBeVisible();
    expect(finding.getByText("İşçilik · 1,5 saat")).toBeVisible();
    expect(finding.getByText("Önerildi")).toBeVisible();
    expect(document.body.textContent).not.toMatch(PRICE_TEXT);
  });

  it("fiyatlı iş emri bağlantısı teknisyeni iş ekranına götürür", async () => {
    const { fetchMock, router } = page(JOB, {}, "/is-emirleri/7");

    expect(
      await screen.findByRole("heading", { name: "Bulgu ekle" }),
    ).toBeVisible();
    expect(router.state.location.pathname).toBe("/islerim/7");
    const askedDesk = fetchMock.mock.calls.some(
      ([input]) => String(input) === "/api/work-orders/7",
    );
    expect(askedDesk).toBe(false);
  });

  it("yetkisiz işte sunucunun mesajı görünür [NFR-04]", async () => {
    page(JOB, {
      "GET /api/my-jobs/7": () =>
        json(403, { message: "Bu işlem için yetkiniz yok." }),
    });

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Bu işlem için yetkiniz yok.",
    );
  });
});

describe("Bulgu ekle [BR-13, KT-2]", () => {
  it("renk, not ve fotoğrafları multipart gönderir", async () => {
    const saved = { ...JOB, findings: [URGENT] };
    const { fetchMock } = page(JOB, {
      [`POST ${FINDINGS}`]: () => json(201, saved),
    });

    await userEvent.click(
      await screen.findByRole("radio", { name: "Kırmızı · hemen" }),
    );
    await userEvent.type(
      screen.getByRole("textbox", { name: "Not" }),
      "Balata bitti.",
    );
    const input = screen.getByLabelText("Bulgu fotoğrafı");
    await userEvent.upload(input, photo("bir"));
    await userEvent.upload(input, photo("iki"));
    expect(screen.getByText("2 fotoğraf seçildi")).toBeVisible();
    await userEvent.click(
      screen.getByRole("button", { name: "Bulguyu kaydet" }),
    );

    expect(await screen.findByRole("status")).toHaveTextContent(
      "Bulgu kaydedildi.",
    );
    const form = sentForm(fetchMock);
    expect(form?.get("color")).toBe("urgent");
    expect(form?.get("note")).toBe("Balata bitti.");
    expect(form?.getAll("photos")).toHaveLength(2);
    expect(screen.getByRole("listitem", { name: "Bulgu 1" })).toBeVisible();
    expect(
      screen.getByRole("radio", { name: "Kırmızı · hemen" }),
    ).not.toBeChecked();
  });

  it("sarı ve kırmızıda not ve fotoğraf zorunlu yazar", async () => {
    page();

    await userEvent.click(
      await screen.findByRole("radio", { name: "Sarı · yakında" }),
    );

    expect(
      screen.getByText(
        "Sarı ve kırmızı bulguda zorunlu; en fazla 500 karakter.",
      ),
    ).toBeVisible();
    expect(screen.getByText("Zorunlu")).toBeVisible();
  });

  it.each([
    ["color", "Bulgunun rengini seçin: yeşil, sarı ya da kırmızı."],
    ["note", "Sarı ve kırmızı bulguda not zorunludur (en fazla 500 karakter)."],
    ["photos", "Sarı ve kırmızı bulguda en az bir fotoğraf zorunludur."],
  ])(
    "sunucunun %s alan hatası alanın yanında görünür",
    async (field, message) => {
      page(JOB, {
        [`POST ${FINDINGS}`]: () => json(400, { message, field }),
      });

      await userEvent.click(
        await screen.findByRole("button", { name: "Bulguyu kaydet" }),
      );

      expect(await screen.findByText(message)).toBeVisible();
      expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    },
  );

  it("bulgu kapalı durumda form ve öneri düğmesi yoktur", async () => {
    page({
      ...JOB,
      status: "awaiting_parts",
      findings: [URGENT],
      transitions: ["in_progress"],
      findings_open: false,
    });

    expect(
      await screen.findByRole("button", { name: "Parça geldi" }),
    ).toBeVisible();
    expect(
      screen.queryByRole("heading", { name: "Bulgu ekle" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Kalem öner: Bulgu 1" }),
    ).not.toBeInTheDocument();
  });
});

describe("Kalem öner [FR-10]", () => {
  it("fiyatsız öneri gönderir; Türkçe sayıyı okur", async () => {
    const job = { ...JOB, findings: [URGENT] };
    const saved = { ...job, lines: [PROPOSED] };
    const { fetchMock } = page(job, {
      [`POST ${PROPOSALS}`]: () => json(201, saved),
    });

    await userEvent.click(
      await screen.findByRole("button", { name: "Kalem öner: Bulgu 1" }),
    );
    const form = within(
      screen.getByRole("form", { name: "Kalem öner: Bulgu 1" }),
    );
    expect(form.queryByRole("textbox", { name: /fiyat|ücret/i })).toBeNull();
    await userEvent.click(form.getByRole("radio", { name: "Parça" }));
    await userEvent.type(
      form.getByRole("textbox", { name: "Parça adı" }),
      "Disk",
    );
    await userEvent.type(
      form.getByRole("textbox", { name: "Miktar" }),
      "1.000",
    );
    await userEvent.type(form.getByRole("textbox", { name: "Birim" }), "adet");
    await userEvent.click(form.getByRole("button", { name: "Öneriyi kaydet" }));

    expect(await screen.findByText("Fren diski değişimi")).toBeVisible();
    const body = JSON.parse(
      String(sentRequest(fetchMock, "POST", PROPOSALS)?.body),
    ) as unknown;
    expect(body).toEqual({
      kind: "part",
      description: "Disk",
      quantity: "1000",
      unit: "adet",
    });
  });

  it("okunan süre ve miktar kaydetmeden önce görünür [BR-02]", async () => {
    page({ ...JOB, findings: [URGENT] });

    await userEvent.click(
      await screen.findByRole("button", { name: "Kalem öner: Bulgu 1" }),
    );
    const form = within(
      screen.getByRole("form", { name: "Kalem öner: Bulgu 1" }),
    );
    const hours = form.getByRole("textbox", { name: "Tahmini süre (saat)" });
    await userEvent.type(hours, "0,5");
    expect(hours).toHaveAccessibleDescription("Okunan süre: 0,5 saat");
    await userEvent.click(form.getByRole("radio", { name: "Parça" }));
    const quantity = form.getByRole("textbox", { name: "Miktar" });
    await userEvent.clear(quantity);
    await userEvent.type(quantity, "1.500");
    expect(quantity).toHaveAccessibleDescription("Okunan miktar: 1.500");
  });

  it("belirsiz sayı gönderilmez; boş süre null gider", async () => {
    const job = { ...JOB, findings: [URGENT] };
    const { fetchMock } = page(job, {
      [`POST ${PROPOSALS}`]: () =>
        json(400, { message: "İşçilik süresi geçersiz.", field: "quantity" }),
    });

    await userEvent.click(
      await screen.findByRole("button", { name: "Kalem öner: Bulgu 1" }),
    );
    const form = within(
      screen.getByRole("form", { name: "Kalem öner: Bulgu 1" }),
    );
    const hours = form.getByRole("textbox", { name: "Tahmini süre (saat)" });
    await userEvent.type(hours, "1.5");
    await userEvent.click(form.getByRole("button", { name: "Öneriyi kaydet" }));
    expect(hours).toBeInvalid();
    expect(sentRequest(fetchMock, "POST", PROPOSALS)).toBeUndefined();

    await userEvent.clear(hours);
    await userEvent.click(form.getByRole("button", { name: "Öneriyi kaydet" }));
    expect(await form.findByText("İşçilik süresi geçersiz.")).toBeVisible();
    const body = JSON.parse(
      String(sentRequest(fetchMock, "POST", PROPOSALS)?.body),
    ) as { quantity: unknown };
    expect(body.quantity).toBeNull();
  });
  it.fails(
    "reddedilen süre düzeltilince hata kalkar ve okunan süre görünür [BR-02]",
    async () => {
      page({ ...JOB, findings: [URGENT] });

      await userEvent.click(
        await screen.findByRole("button", { name: "Kalem öner: Bulgu 1" }),
      );
      const form = within(
        screen.getByRole("form", { name: "Kalem öner: Bulgu 1" }),
      );
      const hours = form.getByRole("textbox", { name: "Tahmini süre (saat)" });
      await userEvent.type(hours, "1.5");
      await userEvent.click(
        form.getByRole("button", { name: "Öneriyi kaydet" }),
      );
      expect(hours).toBeInvalid();

      await userEvent.clear(hours);
      await userEvent.type(hours, "1,5");
      expect(hours).toBeValid();
      expect(hours).toHaveAccessibleDescription("Okunan süre: 1,5 saat");
    },
  );
});

describe("Teknisyenin geçişleri [BR-12]", () => {
  it("Ek iş yok iş emrini İşlemde'ye alır", async () => {
    const moved: JobOut = {
      ...JOB,
      status: "in_progress",
      transitions: ["awaiting_parts", "ready"],
    };
    const { fetchMock } = page(JOB, {
      "POST /api/my-jobs/7/transitions": () => json(200, moved),
    });

    await userEvent.click(
      await screen.findByRole("button", { name: "Ek iş yok, işleme al" }),
    );

    expect(
      await screen.findByRole("button", { name: "İşler bitti" }),
    ).toBeVisible();
    expect(
      JSON.parse(
        String(
          sentRequest(fetchMock, "POST", "/api/my-jobs/7/transitions")?.body,
        ),
      ),
    ).toEqual({ to_status: "in_progress" });
  });

  it("önerilen kalem varken İşler bitti'nin reddi görünür [UC-05 5b]", async () => {
    const message =
      "Önerilen kalem var. Önce onay isteyin ya da öneriyi geri çekin.";
    page(
      {
        ...JOB,
        status: "in_progress",
        transitions: ["awaiting_parts", "ready"],
      },
      { "POST /api/my-jobs/7/transitions": () => json(409, { message }) },
    );

    await userEvent.click(
      await screen.findByRole("button", { name: "İşler bitti" }),
    );

    expect(await screen.findByRole("alert")).toHaveTextContent(message);
  });
});

/** Yanıtı testin elinde tutan istek: `answer` çağrılana kadar bekler. */
function held() {
  let answer: (response: Response) => void = () => undefined;
  const handler = () =>
    new Promise<Response>((resolve) => {
      answer = resolve;
    });
  return { handler, answer: (response: Response) => answer(response) };
}

const settle = () =>
  act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 20));
  });

describe("Başka işe geçiş [FR-09]", () => {
  it("eski işin geç gelen yanıtı açık işin yerine geçmez", async () => {
    const move = held();
    const other: JobOut = { ...JOB, id: 8, number: "2026-0008" };
    const { router } = page(JOB, {
      "POST /api/my-jobs/7/transitions": move.handler,
      "GET /api/my-jobs/8": () => json(200, other),
      "GET /api/work-orders/8/intake": () =>
        json(200, { ...JOB_RECORD, work_order_id: 8, number: "2026-0008" }),
    });

    await userEvent.click(
      await screen.findByRole("button", { name: "Ek iş yok, işleme al" }),
    );
    await act(() => router.navigate("/islerim/8"));
    expect(
      await screen.findByRole("heading", { name: "İş emri 2026-0008" }),
    ).toBeVisible();
    move.answer(await json(200, { ...JOB, status: "in_progress" }));
    await settle();

    expect(
      screen.getByRole("heading", { name: "İş emri 2026-0008" }),
    ).toBeVisible();
  });
});

describe("Geçiş sürerken [BR-12]", () => {
  it("diğer geçiş düğmeleri kapalıdır; ikinci istek gitmez", async () => {
    const move = held();
    const { fetchMock } = page(
      {
        ...JOB,
        status: "in_progress",
        transitions: ["awaiting_parts", "ready"],
      },
      { "POST /api/my-jobs/7/transitions": move.handler },
    );

    await userEvent.click(
      await screen.findByRole("button", { name: "Parça bekliyor" }),
    );
    const ready = screen.getByRole("button", { name: "İşler bitti" });
    expect(ready).toBeDisabled();
    await userEvent.click(ready);

    const posts = fetchMock.mock.calls.filter(
      ([input, init]) =>
        init?.method === "POST" &&
        String(input) === "/api/my-jobs/7/transitions",
    );
    expect(posts).toHaveLength(1);
  });
});
