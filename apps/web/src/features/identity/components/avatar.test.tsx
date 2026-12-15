import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Avatar } from "./avatar";

describe("Avatar", () => {
  it("shows the first letter until there is a photo", () => {
    render(<Avatar name="ana" />);

    expect(screen.getByText("A")).toBeInTheDocument();
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
  });

  it("shows the photo", () => {
    render(<Avatar name="Ana" src="/api/v1/me/avatar?v=1" />);

    expect(screen.getByRole("img", { name: "Ana's photo" })).toHaveAttribute("src", "/api/v1/me/avatar?v=1");
  });

  it("falls back to the letter when the photo cannot load", () => {
    render(<Avatar name="Ana" src="/api/v1/me/avatar?v=1" />);

    fireEvent.error(screen.getByRole("img"));

    expect(screen.getByText("A")).toBeInTheDocument();
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
  });
});
