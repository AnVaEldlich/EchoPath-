import { describe, expect, it } from "vitest";

import { localeOf, wordAt, wordStarts } from "./use-player";

describe("audio helpers", () => {
  it("takes the locale from an Azure voice name", () => {
    expect(localeOf("en-GB-RyanNeural")).toBe("en-GB");
  });

  it("finds the word being spoken from a character offset", () => {
    const starts = wordStarts("No blockers  for now.");

    expect(starts).toEqual([0, 3, 13, 17]);
    expect(wordAt(starts, 0)).toBe(0);
    expect(wordAt(starts, 5)).toBe(1);
    expect(wordAt(starts, 17)).toBe(3);
  });
});
