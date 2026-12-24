export const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000/api").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(message: string, public readonly status: number | null = null) {
    super(message);
    this.name = "ApiError";
  }
}

function responseMessage(payload: unknown, fallback: string): string {
  if (!payload || typeof payload !== "object" || !("detail" in payload)) return fallback;
  const detail = (payload as { detail?: unknown }).detail;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => item && typeof item === "object" && "msg" in item ? (item as { msg?: unknown }).msg : null)
      .filter((message): message is string => typeof message === "string" && Boolean(message.trim()));
    if (messages.length) return messages.join(" ");
  }
  return fallback;
}

/**
 * Typed helper for calls to the local CareerOS API.
 * Applies a bounded timeout, avoids stale browser caches and normalizes
 * connection/HTTP errors without hiding server-side validation messages.
 */
export async function apiRequest<T>(
  path: string,
  init: RequestInit = {},
  options: { timeoutMs?: number; errorMessage?: string } = {},
): Promise<T> {
  const controller = new AbortController();
  const timeoutMs = options.timeoutMs ?? 12_000;
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  const headers = new Headers(init.headers);
  if (!headers.has("Accept")) headers.set("Accept", "application/json");

  try {
    const response = await fetch(`${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`, {
      ...init,
      headers,
      cache: init.cache ?? "no-store",
      signal: controller.signal,
    });

    const responseText = await response.text();
    let payload: unknown = null;
    if (responseText) {
      try {
        payload = JSON.parse(responseText);
      } catch {
        payload = responseText;
      }
    }

    if (!response.ok) {
      throw new ApiError(
        responseMessage(payload, options.errorMessage ?? `Die Anfrage ist fehlgeschlagen (HTTP ${response.status}).`),
        response.status,
      );
    }

    return payload as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof Error && error.name === "AbortError") {
      throw new ApiError("Die lokale CareerOS-API antwortet nicht rechtzeitig. Bitte prüfe, ob CareerOS vollständig gestartet ist.");
    }
    throw new ApiError("Die lokale CareerOS-API ist nicht erreichbar. Bitte prüfe, ob CareerOS vollständig gestartet ist.");
  } finally {
    clearTimeout(timeout);
  }
}
