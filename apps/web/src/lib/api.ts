import { createApiClient } from "@echopath/api-client";

export { ApiError, unwrap } from "@echopath/api-client";
export type { Schemas } from "@echopath/api-client";

/**
 * Same-origin client: Next.js proxies /api/v1 to the API (see next.config.ts).
 * Expired access cookies are refreshed transparently; if the session is gone, queries fail
 * with a 401 ApiError and the signed-in shell sends the user to /login.
 */
export const api = createApiClient({
  baseUrl: typeof window === "undefined" ? "" : window.location.origin,
});
