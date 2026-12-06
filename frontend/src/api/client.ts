import type { paths } from "./schema";

/** API'nin hata yanıtı: durum kodu ve sunucunun Türkçe mesajı (ADR-007). */
export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export const UNEXPECTED_ERROR = "Beklenmeyen bir hata oluştu.";
const UNREACHABLE_ERROR =
  "Sunucuya ulaşılamadı. Bağlantınızı denetleyip yeniden deneyin.";

type Method = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

/** Hatayı kullanıcıya gösterilecek metne çevirir; ApiError dışındaki hatanın ayrıntısı gösterilmez. */
export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : UNEXPECTED_ERROR;
}

/**
 * API'ye istek atar. Oturum çerezi tarayıcıda kalır (credentials: same-origin);
 * durumu değiştiren isteklere sf_csrf çerezindeki değer X-CSRF-Token başlığıyla eklenir (ADR-016).
 */
export async function request<T>(
  method: Method,
  path: keyof paths,
  body?: unknown,
): Promise<T> {
  const headers = new Headers();
  if (body !== undefined) {
    headers.set("Content-Type", "application/json");
  }
  const csrfToken = method === "GET" ? undefined : readCookie("sf_csrf");
  if (csrfToken !== undefined) {
    headers.set("X-CSRF-Token", csrfToken);
  }
  let response: Response;
  try {
    response = await fetch(path, {
      method,
      headers,
      credentials: "same-origin",
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, UNREACHABLE_ERROR);
  }
  if (!response.ok) {
    throw new ApiError(response.status, await readErrorMessage(response));
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

function readCookie(name: string): string | undefined {
  const prefix = `${name}=`;
  return document.cookie
    .split("; ")
    .find((part) => part.startsWith(prefix))
    ?.slice(prefix.length);
}

async function readErrorMessage(response: Response): Promise<string> {
  const body: unknown = await response.json().catch(() => undefined);
  if (
    typeof body === "object" &&
    body !== null &&
    "message" in body &&
    typeof body.message === "string"
  ) {
    return body.message;
  }
  return UNEXPECTED_ERROR;
}
