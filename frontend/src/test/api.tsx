import { render } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { vi } from "vitest";
import type { VehicleCard } from "../api/vehicles";
import { routes } from "../router";

type Handler = (init: RequestInit | undefined) => Promise<Response>;

/** Üst çubuktaki genel arama düğmesinin görünen ve erişilebilir adı. */
export const SEARCH_BUTTON = "Plaka, şasi, telefon veya müşteri ara";

/** Sentetik personel; gerçek kişi verisi değildir. */
export const SYNTHETIC_ME = {
  id: 7,
  full_name: "Murat Kaya",
  username: "murat",
  role: "advisor" as const,
  must_change_password: false,
  permissions: [
    "manage_vehicles",
    "create_intake",
    "manage_work_order",
    "view_board",
  ],
  shop_name: "Örnek Oto Servis",
};

/** Sentetik teknisyen; araç arama ve kayıt izni yoktur (ADR-009). */
export const SYNTHETIC_TECHNICIAN = {
  ...SYNTHETIC_ME,
  id: 9,
  full_name: "Hasan Usta",
  username: "hasan",
  role: "technician" as const,
  permissions: ["add_finding", "change_status", "view_work_order"],
};

/** Sentetik araç kartı; plaka, şasi ve kişi uydurmadır. */
export const SYNTHETIC_CARD: VehicleCard = {
  id: 5,
  plate: "34 ABC 123",
  plate_foreign: false,
  vin: "VF1RFB00X56123456",
  brand: "Fiat",
  model: "Egea",
  model_year: 2019,
  color: null,
  owner: {
    id: 12,
    full_name: "Elif Örnek",
    phone: "0555 000 00 01",
    kind: "person",
    contact_consent: true,
  },
  work_orders: [],
  deferred_lines: [],
  last_reading: null,
  open_work_order: null,
  next_service_km: null,
  next_service_date: null,
};
/** Boş atölye panosu: kolonlarda iş yok (FR-08). Danışmanın ilk ekranı panodur. */
export const EMPTY_BOARD = {
  "GET /api/board": () =>
    json(200, {
      columns: [
        "open",
        "diagnosis",
        "awaiting_approval",
        "in_progress",
        "awaiting_parts",
        "ready",
      ].map((status) => ({ status, cards: [] })),
    }),
};

export const json = async (status: number, body: unknown) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });

/**
 * API'yi ağ sınırında taklit eder: "METHOD yol" -> yanıt. Tanımsız bir istek
 * 500 ve istek adını taşıyan bir mesajla döner; ekrandaki uyarıda görünür.
 */
export function mockApi(handlers: Record<string, Handler>) {
  const fetchMock = vi.fn(
    async (input: RequestInfo | URL, init?: RequestInit) => {
      const key = `${init?.method ?? "GET"} ${String(input)}`;
      const handler = handlers[key];
      return handler
        ? handler(init)
        : json(500, { message: `Testte tanımsız istek: ${key}` });
    },
  );
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

/** fetch'e giden isteği bulur; yoksa undefined. */
export function sentRequest(
  fetchMock: ReturnType<typeof mockApi>,
  method: string,
  path: string,
) {
  const call = fetchMock.mock.calls.find(
    ([input, init]) => String(input) === path && init?.method === method,
  );
  return (
    call && { headers: new Headers(call[1]?.headers), body: call[1]?.body }
  );
}

export function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  render(<RouterProvider router={router} />);
  return router;
}
