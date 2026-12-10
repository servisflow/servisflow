import { act, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { JobOut } from "../../api/jobs";
import { syncManager } from "../../sync/manager";
import { memoryStore } from "../../sync/queue";
import {
  json,
  mockApi,
  renderAt,
  sentRequest,
  SYNTHETIC_TECHNICIAN,
} from "../../test/api";
import { JOB, JOB_RECORD } from "../../test/jobs";

// UC-14 (FR-27, FR-28, BR-23, KT-5). Veriler sentetiktir (NFR-12).

const SYNC = "/api/sync-items";
const IN_PROGRESS: JobOut = {
  ...JOB,
  status: "in_progress",
  transitions: ["awaiting_parts", "ready"],
  lines: [
    {
      id: 61,
      finding_id: null,
      kind: "part",
      description: "Ön balata değişimi",
      quantity_x100: 100,
      unit: "takım",
      approval_status: "approved",
      done: false,
    },
  ],
};

function page(job: JobOut, extra = {}) {
  return mockApi({
    "GET /api/auth/me": () => json(200, SYNTHETIC_TECHNICIAN),
    "GET /api/my-jobs/7": () => json(200, job),
    "GET /api/work-orders/7/intake": () => json(200, JOB_RECORD),
    "GET /api/check-items": () => json(200, []),
    "GET /api/public/shop": () =>
      json(200, { name: "Örnek Oto Servis", phone: "5550000000" }),
    ...extra,
  });
}

const sentForm = (fetchMock: ReturnType<typeof mockApi>) =>
  sentRequest(fetchMock, "POST", SYNC)?.body as FormData;

function setOnline(online: boolean) {
  vi.spyOn(navigator, "onLine", "get").mockReturnValue(online);
  act(() => {
    window.dispatchEvent(new Event(online ? "online" : "offline"));
  });
}

beforeEach(() => {
  syncManager.useStore(memoryStore());
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("Sayaç ve yapıldı [FR-27, BR-24]", () => {
  it("Başlat kuyruktan gider; sunucu kaydedince iş yeniden okunur", async () => {
    const fetchMock = page(IN_PROGRESS, {
      [`POST ${SYNC}`]: () =>
        json(200, { key: "x", result: "saved", reason: null, message: null }),
    });
    renderAt("/islerim/7");

    await userEvent.click(
      await screen.findByRole("button", { name: "Başlat" }),
    );

    const form = sentForm(fetchMock);
    expect(form.get("kind")).toBe("timer_start");
    expect(form.get("work_order_id")).toBe("7");
    expect(form.get("assignment_id")).toBe("1");
    expect(String(form.get("key"))).toMatch(/^[0-9a-f-]{36}$/);
  });

  it("onaylı kalem yapıldı işaretlenir", async () => {
    const fetchMock = page(IN_PROGRESS, {
      [`POST ${SYNC}`]: () =>
        json(200, { key: "x", result: "saved", reason: null, message: null }),
    });
    renderAt("/islerim/7");

    await userEvent.click(
      await screen.findByRole("button", { name: "Yapıldı işaretle" }),
    );

    const form = sentForm(fetchMock);
    expect(form.get("kind")).toBe("done");
    expect(form.get("line_id")).toBe("61");
  });
});

describe("Çevrimdışı [FR-28, BR-23, KT-5]", () => {
  it("bant çıkar, durum düğmeleri kapanır, öğe bekler; bağlantı gelince gönderilir", async () => {
    const fetchMock = page(IN_PROGRESS, {
      [`POST ${SYNC}`]: () =>
        json(200, { key: "x", result: "saved", reason: null, message: null }),
    });
    renderAt("/islerim/7");
    await screen.findByRole("button", { name: "Başlat" });
    setOnline(false);

    expect(await screen.findByText("Çevrimdışısınız")).toBeVisible();
    expect(
      screen.getByText(
        /Bağlantı gerekiyor: durum değişikliğini sunucu denetler/,
      ),
    ).toBeVisible();
    await userEvent.click(screen.getByRole("button", { name: "Başlat" }));
    const pending = await screen.findByRole("region", {
      name: "Gönderilmeyi bekleyen · 1",
    });
    expect(within(pending).getByText("Bekliyor")).toBeVisible();
    expect(sentRequest(fetchMock, "POST", SYNC)).toBeUndefined();

    setOnline(true);
    await vi.waitFor(() =>
      expect(sentRequest(fetchMock, "POST", SYNC)).toBeDefined(),
    );
    await vi.waitFor(() =>
      expect(
        screen.queryByRole("region", { name: /Gönderilmeyi bekleyen/ }),
      ).not.toBeInTheDocument(),
    );
  });

  it("reddedilen öğe nedeniyle kalır; Telefondan sil onay ister", async () => {
    page(IN_PROGRESS, {
      [`POST ${SYNC}`]: () =>
        json(200, {
          key: "x",
          result: "rejected",
          reason: "reassigned",
          message: "İş emri başka bir teknisyene atandı ya da atama değişti.",
        }),
    });
    renderAt("/islerim/7");
    await userEvent.click(
      await screen.findByRole("button", { name: "Başlat" }),
    );

    expect(await screen.findByText("1 değişiklik gönderilemedi")).toBeVisible();
    expect(
      screen.getByText(/Reddedildi: İş emri başka bir teknisyene atandı/),
    ).toBeVisible();
    expect(
      await screen.findByRole("link", { name: "Danışmanı ara" }),
    ).toHaveAttribute("href", "tel:05550000000");

    await userEvent.click(
      screen.getByRole("button", { name: "Telefondan sil" }),
    );
    const dialog = screen.getByRole("dialog", { name: "Telefondan sil" });
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Vazgeç" }),
    );
    expect(screen.getByText("1 değişiklik gönderilemedi")).toBeVisible();

    await userEvent.click(
      screen.getByRole("button", { name: "Telefondan sil" }),
    );
    await userEvent.click(
      within(screen.getByRole("dialog", { name: "Telefondan sil" })).getByRole(
        "button",
        { name: "Sil" },
      ),
    );
    await vi.waitFor(() =>
      expect(
        screen.queryByText("1 değişiklik gönderilemedi"),
      ).not.toBeInTheDocument(),
    );
  });

  it("Yeniden dene işi yeniler ve güncel atama kimliğiyle gönderir", async () => {
    let calls = 0;
    const fetchMock = page(IN_PROGRESS, {
      [`POST ${SYNC}`]: () => {
        calls += 1;
        return json(200, {
          key: "x",
          result: calls === 1 ? "rejected" : "saved",
          reason: calls === 1 ? "reassigned" : null,
          message: calls === 1 ? "Atama değişti." : null,
        });
      },
    });
    renderAt("/islerim/7");
    await userEvent.click(
      await screen.findByRole("button", { name: "Başlat" }),
    );
    await screen.findByText("1 değişiklik gönderilemedi");
    fetchMock.mockClear();
    page(
      { ...IN_PROGRESS, assignment_id: 3 },
      {
        [`POST ${SYNC}`]: () =>
          json(200, { key: "x", result: "saved", reason: null, message: null }),
      },
    );

    await userEvent.click(screen.getByRole("button", { name: "Yeniden dene" }));

    await vi.waitFor(() =>
      expect(
        screen.queryByText("1 değişiklik gönderilemedi"),
      ).not.toBeInTheDocument(),
    );
  });

  it("çevrimdışı bulgu fotoğraflarıyla telefonda saklanır", async () => {
    page(JOB);
    renderAt("/islerim/7");
    await screen.findByRole("heading", { name: "Bulgu ekle" });
    setOnline(false);

    await userEvent.click(
      screen.getByRole("radio", { name: "Yeşil · sorun yok" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Bulguyu kaydet" }),
    );

    expect(
      await screen.findByText(
        "Bulgu telefonda saklandı; bağlantı gelince gönderilecek.",
      ),
    ).toBeVisible();
    expect(
      screen.getByRole("region", { name: "Gönderilmeyi bekleyen · 1" }),
    ).toHaveTextContent("Bulgu: Yeşil");
  });
});
