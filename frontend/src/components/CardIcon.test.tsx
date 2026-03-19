import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { CardIcon, ICON_NAMES } from "@/components/CardIcon";

describe("CardIcon", () => {
  it("renders a known icon", () => {
    render(<CardIcon icon="bug" />);
    expect(screen.getByRole("img", { name: "bug" })).toBeInTheDocument();
  });

  it("renders nothing for unknown icon", () => {
    const { container } = render(<CardIcon icon="nonexistent" />);
    expect(container.innerHTML).toBe("");
  });

  it("has all expected icon names", () => {
    expect(ICON_NAMES).toContain("bug");
    expect(ICON_NAMES).toContain("star");
    expect(ICON_NAMES).toContain("rocket");
    expect(ICON_NAMES).toContain("fire");
    expect(ICON_NAMES.length).toBe(20);
  });

  it("applies custom className", () => {
    render(<CardIcon icon="star" className="my-class" />);
    const el = screen.getByRole("img", { name: "star" });
    expect(el.className).toContain("my-class");
  });
});
