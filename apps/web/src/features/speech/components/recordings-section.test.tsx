import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { renderWithQuery } from "@/test/render";

import type { Recording } from "../api/use-recordings";
import { RecordingsSection } from "./recordings-section";

vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn(), message: vi.fn() } }));

afterEach(() => {
  vi.restoreAllMocks();
});

const RECORDING: Recording = {
  id: "0194a1f2-0000-7000-8000-000000000001",
  kind: "attempt",
  title: "Your daily stand-up",
  prompt: "Introduce yourself.",
  exercise_type: "speak_prompt",
  mime_type: "audio/webm",
  duration_seconds: 42.4,
  size_bytes: 80_000,
  created_at: "2026-12-14T15:00:00Z",
  retain_until: "2027-01-13T15:00:00Z",
};

function json(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

/** Answers the API with whatever `routes` returns for "METHOD /path-suffix". */
function mockApi(routes: Record<string, () => Response>) {
  const calls: string[] = [];
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const request = input as Request;
    const key = `${request.method} ${new URL(request.url).pathname}`;
    calls.push(key);
    const handler = Object.entries(routes).find(([route]) => key.startsWith(route.split(" *")[0]))?.[1];
    return handler ? handler() : json(404, { error: { code: "not_found", message: "?" } });
  });
  return calls;
}

describe("RecordingsSection", () => {
  it("explains where recordings come from when there are none", async () => {
    mockApi({ "GET /api/v1/speech/recordings": () => json(200, { items: [], next_cursor: null }) });

    renderWithQuery(<RecordingsSection />);

    expect(await screen.findByText("No recordings yet")).toBeInTheDocument();
  });

  it("lists each recording with its lesson, length and deletion date", async () => {
    mockApi({
      "GET /api/v1/speech/recordings": () => json(200, { items: [RECORDING], next_cursor: null }),
    });

    renderWithQuery(<RecordingsSection />);

    expect(await screen.findByRole("heading", { name: "Your daily stand-up" })).toBeInTheDocument();
    expect(screen.getByText(/Speaking prompt · Introduce yourself\./)).toBeInTheDocument();
    expect(screen.getByText(/0:42/)).toBeInTheDocument();
    expect(screen.getByText(/Deleted on Jan 13, 2027/)).toBeInTheDocument();
  });

  it("asks for a fresh link when the learner presses play", async () => {
    const calls = mockApi({
      "GET /api/v1/speech/recordings/": () =>
        json(200, { url: "https://storage.test/audio.webm", expires_in: 900, filename: "a.webm" }),
      "GET /api/v1/speech/recordings": () => json(200, { items: [RECORDING], next_cursor: null }),
    });
    const user = userEvent.setup();
    renderWithQuery(<RecordingsSection />);

    await user.click(await screen.findByRole("button", { name: "Listen to Your daily stand-up" }));

    await waitFor(() => expect(document.querySelector("audio")).toHaveAttribute("src", "https://storage.test/audio.webm"));
    expect(calls).toContain(`GET /api/v1/speech/recordings/${RECORDING.id}/url`);
  });

  it("deletes only after the learner confirms", async () => {
    const calls = mockApi({
      "DELETE /api/v1/speech/recordings/": () => new Response(null, { status: 204 }),
      "GET /api/v1/speech/recordings": () => json(200, { items: [RECORDING], next_cursor: null }),
    });
    const user = userEvent.setup();
    renderWithQuery(<RecordingsSection />);

    await user.click(await screen.findByRole("button", { name: "Delete Your daily stand-up" }));
    expect(calls.some((call) => call.startsWith("DELETE"))).toBe(false);
    expect(screen.getByText("Delete this recording for good?")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Delete" }));

    await waitFor(() => expect(calls).toContain(`DELETE /api/v1/speech/recordings/${RECORDING.id}`));
  });

  it("keeps the recording when the learner changes their mind", async () => {
    const calls = mockApi({
      "GET /api/v1/speech/recordings": () => json(200, { items: [RECORDING], next_cursor: null }),
    });
    const user = userEvent.setup();
    renderWithQuery(<RecordingsSection />);

    await user.click(await screen.findByRole("button", { name: "Delete Your daily stand-up" }));
    await user.click(screen.getByRole("button", { name: "Keep it" }));

    expect(screen.queryByText("Delete this recording for good?")).not.toBeInTheDocument();
    expect(calls.some((call) => call.startsWith("DELETE"))).toBe(false);
  });

  it("offers a retry when the list cannot load", async () => {
    mockApi({
      "GET /api/v1/speech/recordings": () => json(500, { error: { code: "boom", message: "No" } }),
    });

    renderWithQuery(<RecordingsSection />);

    expect(await screen.findByText(/couldn't load your recordings/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });
});
