import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { renderWithQuery } from "@/test/render";

import { DeleteAccountForm } from "./delete-account-form";

const replace = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace, push: vi.fn() }) }));
vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

afterEach(() => {
  vi.restoreAllMocks();
  replace.mockReset();
});

function answer(status: number, body?: unknown) {
  const spy = vi.spyOn(globalThis, "fetch").mockImplementation(async () =>
    body === undefined
      ? new Response(null, { status })
      : new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } }),
  );
  return spy;
}

async function confirmWith(password: string) {
  const user = userEvent.setup();
  await user.click(screen.getByRole("button", { name: "Delete my account" }));
  expect(screen.getByText("This deletes everything, for good")).toBeInTheDocument();
  await user.type(screen.getByLabelText("Your password"), password);
  await user.click(screen.getByRole("button", { name: "Delete everything" }));
}

describe("DeleteAccountForm", () => {
  it("asks for the password before deleting and then leaves the app", async () => {
    const fetch = answer(204);
    renderWithQuery(<DeleteAccountForm />);

    await confirmWith("correct horse battery");

    await vi.waitFor(() => expect(replace).toHaveBeenCalledWith("/"));
    const request = fetch.mock.calls[0][0] as Request;
    expect(request.method).toBe("DELETE");
    expect(await request.json()).toEqual({ password: "correct horse battery" });
  });

  it("shows a wrong password next to the field", async () => {
    answer(400, {
      error: { code: "wrong_password", message: "Your password is incorrect.", details: { field: "password" } },
    });
    renderWithQuery(<DeleteAccountForm />);

    await confirmWith("nope");

    expect(await screen.findByText("Your password is incorrect.")).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });
});
