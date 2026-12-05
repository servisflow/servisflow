import type { components, paths } from "./schema";

type ErrorOut = components["schemas"]["ErrorOut"];

/**
 * API'nin hata yanıtı: durum kodu ve sunucunun Türkçe mesajı (ADR-007).
 * `field` hatanın ait olduğu istek alanıdır; `existingId` tekil değer zaten
 * kayıtlıysa var olan kaydın kimliğidir.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly field?: string;
  readonly existingId?: number;

  constructor(
    status: number,
    message: string,
    details: { field?: string; existingId?: number } = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.field = details.field;
    this.existingId = details.existingId;
  }
}

export const UNEXPECTED_ERROR = "Beklenmeyen bir hata oluştu.";
const UNREACHABLE_ERROR =
  "Sunucuya ulaşılamadı. Bağlantınızı denetleyip yeniden deneyin.";

type Method = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

/** Yoldaki {ad} parçaları ve sorgu dizesi; değerler adrese kodlanarak yazılır. */
export type RequestOptions = {
  params?: Record<string, string | number>;
  query?: Record<string, string>;
};

/** Hatayı kullanıcıya gösterilecek metne çevirir; ApiError dışındaki hatanın ayrıntısı gösterilmez. */
export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : UNEXPECTED_ERROR;
}

export function buildUrl(path: keyof paths, options: RequestOptions = {}) {
  const filled = path.replace(/\{(\w+)\}/g, (_, name: string) =>
    encodeURIComponent(String(options.params?.[name])),
  );
  const query = new URLSearchParams(options.query).toString();
  return query ? `${filled}?${query}` : filled;
}

/**
 * API'ye istek atar. Oturum çerezi tarayıcıda kalır (credentials: same-origin);
 * durumu değiştiren isteklere sf_csrf çerezindeki değer X-CSRF-Token başlığıyla eklenir (ADR-016).
 * `FormData` gövdesi (fotoğraf yükleme) olduğu gibi gider; içerik türünü ve
 * sınırı tarayıcı yazar. Diğer gövdeler JSON'dur.
 */
export async function request<T>(
  method: Method,
  path: keyof paths,
  body?: unknown,
  options?: RequestOptions,
): Promise<T> {
  const headers = new Headers();
  const form = body instanceof FormData;
  if (body !== undefined && !form) {
    headers.set("Content-Type", "application/json");
  }
  const csrfToken = method === "GET" ? undefined : readCookie("sf_csrf");
  if (csrfToken !== undefined) {
    headers.set("X-CSRF-Token", csrfToken);
  }
  let response: Response;
  try {
    response = await fetch(buildUrl(path, options), {
      method,
      headers,
      credentials: "same-origin",
      body: form || body === undefined ? body : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, UNREACHABLE_ERROR);
  }
  if (!response.ok) {
    throw await readError(response);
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

function isErrorOut(body: unknown): body is ErrorOut {
  return (
    typeof body === "object" &&
    body !== null &&
    "message" in body &&
    typeof body.message === "string"
  );
}

async function readError(response: Response): Promise<ApiError> {
  const body: unknown = await response.json().catch(() => undefined);
  if (!isErrorOut(body)) {
    return new ApiError(response.status, UNEXPECTED_ERROR);
  }
  return new ApiError(response.status, body.message, {
    field: body.field ?? undefined,
    existingId: body.existing_id ?? undefined,
  });
}
