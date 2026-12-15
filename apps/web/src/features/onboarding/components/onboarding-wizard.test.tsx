import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { renderWithQuery } from "@/test/render";

import type { OnboardingOptions } from "../api/use-onboarding";
import { OnboardingWizard } from "./onboarding-wizard";

const replace = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace }) }));

afterEach(() => {
  vi.restoreAllMocks();
  replace.mockReset();
});

const OPTIONS: OnboardingOptions = {
  domains: [{ id: "it", title: "Information Technology", subdomains: ["backend", "qa"] }],
  target_levels: ["C1", "C2"],
  daily_goals: [
    { minutes: 20, months_to_c1: 22, months_to_c2: 36 },
    { minutes: 30, months_to_c1: 14, months_to_c2: 24 },
  ],
};

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

describe("OnboardingWizard", () => {
  it("waits for a role before continuing", async () => {
    const user = userEvent.setup();
    renderWithQuery(<OnboardingWizard options={OPTIONS} />);
    const next = screen.getByRole("button", { name: "Continue" });

    expect(next).toBeDisabled();
    await user.click(screen.getByRole("radio", { name: "QA" }));

    expect(next).toBeEnabled();
  });

  it("shows the time to the chosen target for each daily goal", async () => {
    const user = userEvent.setup();
    renderWithQuery(<OnboardingWizard options={OPTIONS} />);

    await user.click(screen.getByRole("radio", { name: "Backend" }));
    await user.click(screen.getByRole("button", { name: "Continue" }));
    await user.click(await screen.findByRole("radio", { name: /C2 · Mastery/ }));
    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByText("C2 from B1 in about 24 months")).toBeInTheDocument();
  });

  it("saves the profile and the language, then opens the path", async () => {
    const requests: { method: string; url: string; body: unknown }[] = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const request = input as Request;
      requests.push({ method: request.method, url: request.url, body: await request.clone().json() });
      return jsonResponse(200, {});
    });
    const user = userEvent.setup();
    renderWithQuery(<OnboardingWizard options={OPTIONS} />);

    await user.click(screen.getByRole("radio", { name: "Backend" }));
    await user.click(screen.getByRole("button", { name: "Continue" }));
    await user.click(await screen.findByRole("button", { name: "Continue" }));
    await user.click(await screen.findByRole("radio", { name: /30 min a day/ }));
    await user.click(screen.getByRole("button", { name: "Continue" }));
    await user.click(await screen.findByRole("radio", { name: /Español/ }));
    await user.click(screen.getByRole("button", { name: "Start my path" }));

    await vi.waitFor(() => expect(replace).toHaveBeenCalledWith("/onboarding/placement"));
    expect(requests.map(({ method, url }) => `${method} ${new URL(url).pathname}`)).toEqual([
      "PUT /api/v1/onboarding/profile",
      "PATCH /api/v1/me",
    ]);
    expect(requests[0].body).toEqual({
      domain: "it",
      subdomain: "backend",
      target_level: "C1",
      daily_goal_minutes: 30,
      goal: null,
    });
    expect(requests[1].body).toEqual({ explanation_language: "es" });
  });
});
