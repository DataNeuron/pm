import { render, screen, within, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { KanbanBoard } from "@/components/KanbanBoard";

// Mock auth
vi.mock("@/lib/auth", () => ({
  useAuth: () => ({ token: "test-token", logout: vi.fn() }),
}));

// Mock API module - inline data to avoid hoisting issues
vi.mock("@/lib/api", () => {
  const board = {
    id: 1,
    name: "Test Board",
    columns: [
      { id: 1, title: "Backlog", position: 0, cards: [] },
      { id: 2, title: "In Progress", position: 1, cards: [] },
      { id: 3, title: "Review", position: 2, cards: [] },
      { id: 4, title: "Done", position: 3, cards: [] },
      { id: 5, title: "Archive", position: 4, cards: [] },
    ],
  };
  return {
    fetchBoard: vi.fn().mockResolvedValue(board),
    fetchBoards: vi.fn().mockResolvedValue([{ id: 1, name: "Test Board", card_count: 0, column_count: 5, created_at: "" }]),
    fetchLabels: vi.fn().mockResolvedValue([
      { id: 1, name: "Bug", color: "#e53e3e" },
      { id: 2, name: "Feature", color: "#3182ce" },
    ]),
    fetchUserProfile: vi.fn().mockResolvedValue({ id: 1, username: "user", display_name: "Test User", created_at: "2026-01-01" }),
    renameColumn: vi.fn().mockResolvedValue(undefined),
    createCard: vi.fn().mockImplementation((_colId: number, title: string, details: string) =>
      Promise.resolve({ id: 99, title, details, position: 0, icon: "", priority: "", due_date: "", labels: [] })
    ),
    deleteCard: vi.fn().mockResolvedValue(undefined),
    updateCard: vi.fn().mockResolvedValue(undefined),
    moveCard: vi.fn().mockResolvedValue(undefined),
    createBoard: vi.fn().mockResolvedValue({ id: 2, name: "New" }),
    updateBoard: vi.fn().mockResolvedValue(undefined),
    deleteBoard: vi.fn().mockResolvedValue(undefined),
    sendChat: vi.fn().mockResolvedValue({ response: "ok", actions: [], board_changed: false }),
  };
});

describe("KanbanBoard", () => {

  it("renders five columns", async () => {
    render(<KanbanBoard />);
    await waitFor(() => {
      expect(screen.getAllByTestId(/column-col-/i)).toHaveLength(5);
    });
  });

  it("shows user display name", async () => {
    render(<KanbanBoard />);
    await waitFor(() => {
      expect(screen.getByText(/welcome back, test user/i)).toBeInTheDocument();
    });
  });

  it("renames a column via input change", async () => {
    const { renameColumn } = await import("@/lib/api");
    render(<KanbanBoard />);
    await waitFor(() => {
      expect(screen.getAllByTestId(/column-col-/i)).toHaveLength(5);
    });
    const column = screen.getAllByTestId(/column-col-/i)[0];
    const input = within(column).getByLabelText("Column title");
    // Fire a single change event
    await userEvent.type(input, "X");
    expect(renameColumn).toHaveBeenCalled();
  });

  it("adds a card", async () => {
    render(<KanbanBoard />);
    await waitFor(() => {
      expect(screen.getAllByTestId(/column-col-/i)).toHaveLength(5);
    });
    const column = screen.getAllByTestId(/column-col-/i)[0];
    const addButton = within(column).getByRole("button", { name: /add a card/i });
    await userEvent.click(addButton);

    const titleInput = within(column).getByPlaceholderText(/card title/i);
    await userEvent.type(titleInput, "New card");

    await userEvent.click(within(column).getByRole("button", { name: /add card/i }));

    await waitFor(() => {
      expect(within(column).getByText("New card")).toBeInTheDocument();
    });
  });

  it("shows board selector", async () => {
    render(<KanbanBoard />);
    await waitFor(() => {
      expect(screen.getByText("Test Board")).toBeInTheDocument();
    });
  });

  it("has AI chat toggle", async () => {
    render(<KanbanBoard />);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /ai chat/i })).toBeInTheDocument();
    });
  });

  it("shows column card counts in badges", async () => {
    render(<KanbanBoard />);
    await waitFor(() => {
      expect(screen.getAllByText("(0)")).toHaveLength(5);
    });
  });
});
