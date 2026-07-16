import config from "./config"

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message)
    this.name = "ApiError"
  }
}

interface RequestOptions extends Omit<RequestInit, "body"> {
  token?: string | null
  body?: BodyInit | Record<string, unknown> | null
  /** "blob" pour les réponses non-JSON (ex: export CSV). Défaut : "json". */
  responseType?: "json" | "blob"
}

function isPlainBody(body: RequestOptions["body"]): body is Record<string, unknown> {
  return (
    body !== null &&
    typeof body === "object" &&
    !(body instanceof FormData) &&
    !(body instanceof Blob)
  )
}

/**
 * Client HTTP bas niveau vers le backend FastAPI. Le `refresh_token` voyage en cookie httpOnly
 * (credentials: "include") ; l'`access_token` est fourni explicitement par l'appelant car il vit
 * en mémoire côté client (jamais persisté) — voir lib/auth-context.tsx.
 */
export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { token, headers, body, responseType, ...rest } = options
  const isJsonBody = isPlainBody(body)

  const resolvedBody: BodyInit | null | undefined = isJsonBody
    ? JSON.stringify(body)
    : (body as BodyInit | null | undefined)

  const res = await fetch(`${config.apiUrl}${path}`, {
    credentials: "include",
    headers: {
      ...(isJsonBody ? { "Content-Type": "application/json" } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...headers,
    },
    ...(resolvedBody !== undefined ? { body: resolvedBody } : {}),
    ...rest,
  })

  if (!res.ok) {
    const errorBody: unknown = await res.json().catch(() => ({}))
    const detail =
      typeof errorBody === "object" && errorBody !== null && "detail" in errorBody
        ? String((errorBody as { detail: unknown }).detail)
        : "Request failed"
    throw new ApiError(res.status, detail)
  }

  if (res.status === 204) return undefined as T
  if (responseType === "blob") return (await res.blob()) as unknown as T
  return res.json() as Promise<T>
}
