import { afterEach, describe, expect, it, vi } from "vitest";

import { putToStorage } from "./storage-upload";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("putToStorage", () => {
  it("sends the file with exactly the signed headers", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(null, { status: 200 }));
    const file = new Blob(["audio"], { type: "audio/webm" });

    await putToStorage("https://storage.test/put/key", { "Content-Type": "audio/webm" }, file);

    expect(fetchSpy).toHaveBeenCalledWith("https://storage.test/put/key", {
      method: "PUT",
      headers: { "Content-Type": "audio/webm" },
      body: file,
    });
  });

  it("explains a rejected upload", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("denied", { status: 403 }));

    await expect(putToStorage("https://storage.test/x", {}, new Blob(["a"]))).rejects.toThrow(/rejected/);
  });

  it("explains an unreachable storage", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));

    await expect(putToStorage("https://storage.test/x", {}, new Blob(["a"]))).rejects.toThrow(/couldn't reach/);
  });
});
