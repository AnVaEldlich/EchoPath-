import { NextResponse, type NextRequest } from "next/server";

/**
 * Optimistic gate for signed-in areas. `ep_session` is a non-secret marker the API sets for
 * the lifetime of the session (the refresh cookie itself is scoped to /api/v1/auth).
 * The API remains the real authority: an expired session is handled by the API client.
 */
export function proxy(request: NextRequest) {
  if (request.cookies.has("ep_session")) return NextResponse.next();

  const login = new URL("/login", request.url);
  login.searchParams.set("next", request.nextUrl.pathname);
  return NextResponse.redirect(login);
}

export const config = {
  matcher: [
    "/learn/:path*",
    "/lesson/:path*",
    "/practice/:path*",
    "/reports/:path*",
    "/progress/:path*",
    "/profile/:path*",
    "/onboarding/:path*",
  ],
};
