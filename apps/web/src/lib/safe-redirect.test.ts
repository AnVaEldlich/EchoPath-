import { describe, expect, it } from "vitest";

import { safeNextPath } from "./safe-redirect";

describe("safeNextPath", () => {
  it.each([
    ["/learn", "/learn"],
    ["/lesson/abc", "/lesson/abc"],
    [null, "/learn"],
    ["https://evil.com", "/learn"],
    ["//evil.com", "/learn"],
    ["/\\evil.com", "/learn"],
  ])("%s -> %s", (input, expected) => {
    expect(safeNextPath(input)).toBe(expected);
  });
});
