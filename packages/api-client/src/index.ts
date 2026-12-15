import createClient from "openapi-fetch";

import type { components, paths } from "./schema.gen";

export type { components, paths };
export type Schemas = components["schemas"];

export type ApiErrorBody = {
  error: { code: string; message: string; details?: Record<string, unknown> };
};

/** An error returned by the API in its uniform `{ error: {...} }` shape. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown>;

  constructor(status: number, body: unknown) {
    const parsed = isApiErrorBody(body)
      ? body.error
      : { code: "unexpected_error", message: "Something went wrong. Please try again." };
    super(parsed.message);
    this.name = "ApiError";
    this.status = status;
    this.code = parsed.code;
    this.details = parsed.details ?? {};
  }
}

function isApiErrorBody(body: unknown): body is ApiErrorBody {
  return (
    typeof body === "object" &&
    body !== null &&
    "error" in body &&
    typeof (body as ApiErrorBody).error?.code === "string"
  );
}

const REFRESH_PATH = "/api/v1/auth/refresh";
/** Web Locks name shared by every tab of the app. */
export const REFRESH_LOCK = "echopath-session-refresh";
const NO_RETRY_PATHS = [REFRESH_PATH, "/api/v1/auth/login", "/api/v1/auth/register"];

type ClientOptions = {
  /** Origin of the API. Empty string = same origin (the web app proxies /api/v1). */
  baseUrl?: string;
  /** Called when the session can no longer be refreshed (e.g. to send the user to /login). */
  onSessionExpired?: () => void;
  /** Custom transport (tests). Receives fully built Requests. */
  fetch?: (request: Request) => Promise<Response>;
  /** Cross-tab lock (tests). Defaults to the browser's Web Locks API when there is one. */
  locks?: Pick<LockManager, "request">;
};

function browserLocks(): Pick<LockManager, "request"> | undefined {
  return typeof navigator !== "undefined" ? navigator.locks : undefined;
}

/**
 * Typed API client. When a request gets 401 because the short-lived access cookie expired,
 * it refreshes the session once (shared by concurrent requests) and retries the request.
 *
 * Tabs share the cookies, so two tabs refreshing at once would present the same refresh
 * token twice, and the API treats a reused token as theft (it ends every session). A Web
 * Lock makes the tabs take turns: the second one sends the cookie the first one just got.
 */
export function createApiClient({
  baseUrl = "",
  onSessionExpired,
  fetch: baseFetch,
  locks = browserLocks(),
}: ClientOptions = {}) {
  const doFetch = baseFetch ?? ((input: Request) => globalThis.fetch(input));
  let refreshing: Promise<boolean> | null = null;

  const refresh = () =>
    doFetch(new Request(`${baseUrl}${REFRESH_PATH}`, { method: "POST", credentials: "include" }))
      .then((response) => response.ok)
      .catch(() => false);

  const refreshSession = () => {
    // The lock resolves with what the callback resolves (DOM types nest the promise).
    refreshing ??= (
      locks ? (locks.request(REFRESH_LOCK, refresh) as unknown as Promise<boolean>) : refresh()
    ).finally(() => {
      refreshing = null;
    });
    return refreshing;
  };

  const fetchWithRefresh = async (request: Request): Promise<Response> => {
    const retry = request.clone();
    const response = await doFetch(request);
    const path = new URL(request.url).pathname;
    if (response.status !== 401 || NO_RETRY_PATHS.includes(path)) return response;

    if (await refreshSession()) return doFetch(retry);
    onSessionExpired?.();
    return response;
  };

  return createClient<paths>({ baseUrl, credentials: "include", fetch: fetchWithRefresh });
}

export type ApiClient = ReturnType<typeof createApiClient>;

/** Returns `data` or throws an ApiError, so callers (e.g. TanStack Query) see a normal rejection. */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await call;
  if (error !== undefined || !response.ok) throw new ApiError(response.status, error);
  return data as T;
}
