import type { NextConfig } from "next";

// The browser only talks to this origin; /api/v1 is proxied to FastAPI so the session
// cookies stay first-party and httpOnly.
const apiUrl = process.env.API_URL ?? "http://localhost:8000";
const isDev = process.env.NODE_ENV === "development";

// Audio and photos go to and come from object storage with presigned URLs (ADR 0010):
// SeaweedFS in development, Cloudflare R2 (https://<account>.r2.cloudflarestorage.com) in
// production. Without STORAGE_ORIGIN, any https origin is allowed for those requests.
const storageOrigin = process.env.STORAGE_ORIGIN ?? (isDev ? "http://localhost:9000" : "https:");

// No nonces: Next needs inline scripts, and nonces would force every page to render dynamically.
const contentSecurityPolicy = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  `img-src 'self' blob: data: ${storageOrigin}`,
  `media-src 'self' blob: ${storageOrigin}`,
  `connect-src 'self' ${storageOrigin}`,
  "font-src 'self'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
  ...(isDev ? [] : ["upgrade-insecure-requests"]),
].join("; ");

const securityHeaders = [
  { key: "Content-Security-Policy", value: contentSecurityPolicy },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "X-Frame-Options", value: "DENY" },
  // The microphone is the only powerful feature the app uses, and only on its own pages.
  { key: "Permissions-Policy", value: "microphone=(self), camera=(), geolocation=(), payment=()" },
  ...(isDev ? [] : [{ key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains" }]),
];

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  transpilePackages: ["@echopath/api-client"],
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async headers() {
    return [{ source: "/(.*)", headers: securityHeaders }];
  },
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${apiUrl}/api/v1/:path*` }];
  },
};

export default nextConfig;
