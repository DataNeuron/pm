import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect } from "vitest";
import { CardEditModal } from "@/components/CardEditModal";
import type { ApiCard, CardLabel } from "@/lib/api";

const mockCard: ApiCard = {
  id: 1,
  title: "Test Card",
  details: "Some details",
  position: 0,
  icon: "bug",
  priority: "P1",
  due_date: "2026-04-01",
  labels: [{ id: 1, name: "Bug", color: "#e53e3e" }],
};

const mockLabels: CardLabel[] = [
  { id: 1, name: "Bug", color: "#e53e3e" },
  { id: 2, name: "Feature", color: "#3182ce" },
  { id: 3, name: "Enhancement", color: "#38a169" },
];

describe("CardEditModal", () => {
  it("renders with card data pre-filled", () => {
    render(
      <CardEditModal card={mockCard} boardLabels={mockLabels} onSave={vi.fn()} onClose={vi.fn()} />
    );
    expect(screen.getByDisplayValue("Test Card")).toBeInTheDocument();
    expect(screen.getByDisplayValue("Some details")).toBeInTheDocument();
    expect(screen.getByDisplayValue("2026-04-01")).toBeInTheDocument();
  });

  it("shows priority selector", () => {
    render(
      <CardEditModal card={mockCard} boardLabels={mockLabels} onSave={vi.fn()} onClose={vi.fn()} />
    );
    expect(screen.getByDisplayValue("P1 - High")).toBeInTheDocument();
  });

  it("shows label buttons", () => {
    render(
      <CardEditModal card={mockCard} boardLabels={mockLabels} onSave={vi.fn()} onClose={vi.fn()} />
    );
    expect(screen.getByRole("button", { name: "Bug" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Feature" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Enhancement" })).toBeInTheDocument();
  });

  it("calls onSave with updated data", async () => {
    const onSave = vi.fn();
    render(
      <CardEditModal card={mockCard} boardLabels={mockLabels} onSave={onSave} onClose={vi.fn()} />
    );
    const titleInput = screen.getByDisplayValue("Test Card");
    await userEvent.clear(titleInput);
    await userEvent.type(titleInput, "Updated Title");
    await userEvent.click(screen.getByRole("button", { name: /save/i }));
    expect(onSave).toHaveBeenCalledWith(1, expect.objectContaining({
      title: "Updated Title",
    }));
  });

  it("calls onClose when cancel is clicked", async () => {
    const onClose = vi.fn();
    render(
      <CardEditModal card={mockCard} boardLabels={mockLabels} onSave={vi.fn()} onClose={onClose} />
    );
    await userEvent.click(screen.getByRole("button", { name: /cancel/i }));
    expect(onClose).toHaveBeenCalled();
  });

  it("toggles labels on click", async () => {
    const onSave = vi.fn();
    render(
      <CardEditModal card={mockCard} boardLabels={mockLabels} onSave={onSave} onClose={vi.fn()} />
    );
    // Feature is not selected, click to add
    await userEvent.click(screen.getByRole("button", { name: "Feature" }));
    await userEvent.click(screen.getByRole("button", { name: /save/i }));
    expect(onSave).toHaveBeenCalledWith(1, expect.objectContaining({
      label_ids: [1, 2],
    }));
  });
});
