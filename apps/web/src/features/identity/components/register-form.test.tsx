import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { renderWithQuery } from "@/test/render";

import { RegisterForm } from "./register-form";

const replace = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace }) }));

afterEach(() => {
  vi.restoreAllMocks();
  replace.mockReset();
});

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

async function fillForm(email = "ana@example.com") {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText("Your name"), "Ana");
  await user.type(screen.getByLabelText("Email"), email);
  await user.type(screen.getByLabelText("Password"), "correct horse");
  await user.click(screen.getByRole("button", { name: "Create account" }));
}

describe("RegisterForm", () => {
  it("validates fields before calling the API", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    renderWithQuery(<RegisterForm />);

    await userEvent.setup().click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("Tell us your name.")).toBeInTheDocument();
    expect(screen.getByText("Enter a valid email.")).toBeInTheDocument();
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("shows the API message on the email field when it is taken", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      jsonResponse(409, { error: { code: "email_taken", message: "An account with this email already exists." } }),
    );
    renderWithQuery(<RegisterForm />);

    await fillForm();

    expect(await screen.findByText("An account with this email already exists.")).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });

  it("goes to the learning path after creating the account", async () => {
    const user = { id: "1", email: "ana@example.com", display_name: "Ana", timezone: "UTC", explanation_language: "en", status: "pending_placement", created_at: "2026-12-07T00:00:00Z" };
    vi.spyOn(globalThis, "fetch").mockResolvedValue(jsonResponse(201, { user }));
    renderWithQuery(<RegisterForm />);

    await fillForm();

    await vi.waitFor(() => expect(replace).toHaveBeenCalledWith("/learn"));
  });
});

describe("RegisterForm API validation", () => {
  it("shows API field validation next to the field", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      jsonResponse(422, {
        error: {
          code: "validation_error",
          message: "Some fields are invalid.",
          details: { errors: [{ loc: ["body", "email"], msg: "value is not a valid email address: The domain is reserved." }] },
        },
      }),
    );
    renderWithQuery(<RegisterForm />);

    await fillForm();

    expect(await screen.findByText("The domain is reserved.")).toBeInTheDocument();
    expect(screen.queryByText("Some fields are invalid.")).not.toBeInTheDocument();
  });
});
