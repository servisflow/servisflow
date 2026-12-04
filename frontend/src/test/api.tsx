import { render } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { vi } from "vitest";
import { routes } from "../router";

type Handler = (init: RequestInit | undefined) => Promise<Response>;

/** Sentetik personel; gerçek kişi verisi değildir. */
export const SYNTHETIC_ME = {
  id: 7,
  full_name: "Murat Kaya",
  username: "murat",
  role: "advisor",
  must_change_password: false,
  permissions: ["VIEW_BOARD"],
} as const;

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
