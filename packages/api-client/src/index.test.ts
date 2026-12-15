import { describe, expect, it, vi } from "vitest";

import { ApiError, createApiClient, unwrap } from "./index";

const BASE = "http://app.test";
const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
const user = { id: "1", email: "a@b.co", display_name: "Ana", timezone: "UTC", explanation_language: "en", status: "active", created_at: "2026-12-07T00:00:00Z" };
const unauthorized = { error: { code: "not_authenticated", message: "Sign in to continue." } };

describe("createApiClient", () => {
  it("refreshes the session once and retries after a 401", async () => {
    const fetch = vi
      .fn<(r: Request) => Promise<Response>>()
      .mockResolvedValueOnce(json(401, unauthorized))
      .mockResolvedValueOnce(json(200, { user }))
      .mockResolvedValueOnce(json(200, user));
    const api = createApiClient({ baseUrl: BASE, fetch });

    const me = await unwrap(api.GET("/api/v1/me"));

    expect(me.display_name).toBe("Ana");
    expect(fetch.mock.calls.map(([r]) => new URL(r.url).pathname)).toEqual([
      "/api/v1/me",
      "/api/v1/auth/refresh",
      "/api/v1/me",
    ]);
  });

  it("reports an expired session when the refresh fails", async () => {
    const onSessionExpired = vi.fn();
    const fetch = vi
      .fn<(r: Request) => Promise<Response>>()
      .mockResolvedValueOnce(json(401, unauthorized))
      .mockResolvedValueOnce(json(401, { error: { code: "invalid_session", message: "Expired" } }));
    const api = createApiClient({ baseUrl: BASE, fetch, onSessionExpired });

    await expect(unwrap(api.GET("/api/v1/me"))).rejects.toMatchObject({ status: 401, code: "not_authenticated" });
    expect(onSessionExpired).toHaveBeenCalledOnce();
  });

  it("does not try to refresh when login fails", async () => {
    const fetch = vi
      .fn<(r: Request) => Promise<Response>>()
      .mockResolvedValueOnce(json(401, { error: { code: "invalid_credentials", message: "Nope" } }));
    const api = createApiClient({ baseUrl: BASE, fetch });

    const call = unwrap(api.POST("/api/v1/auth/login", { body: { email: "a@b.co", password: "x" } }));

    await expect(call).rejects.toBeInstanceOf(ApiError);
    expect(fetch).toHaveBeenCalledOnce();
  });

  it("takes the cross-tab lock to refresh", async () => {
    const order: string[] = [];
    const locks = {
      request: vi.fn(async (name: string, callback: () => Promise<unknown>) => {
        order.push(`lock ${name}`);
        const result = await callback();
        order.push("unlock");
        return result;
      }),
    } as unknown as Pick<LockManager, "request">;
    const fetch = vi.fn<(r: Request) => Promise<Response>>(async (request) => {
      order.push(new URL(request.url).pathname);
      return order.length === 1 ? json(401, unauthorized) : json(200, order.includes("unlock") ? user : { user });
    });
    const api = createApiClient({ baseUrl: BASE, fetch, locks });

    await unwrap(api.GET("/api/v1/me"));

    expect(order).toEqual([
      "/api/v1/me",
      "lock echopath-session-refresh",
      "/api/v1/auth/refresh",
      "unlock",
      "/api/v1/me",
    ]);
  });
});
