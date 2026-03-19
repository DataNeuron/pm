import { describe, it, expect, vi, beforeEach } from "vitest";

// Mock sessionStorage
const mockStorage: Record<string, string> = {};
vi.stubGlobal("sessionStorage", {
  getItem: (key: string) => mockStorage[key] || null,
  setItem: (key: string, value: string) => { mockStorage[key] = value; },
  removeItem: (key: string) => { delete mockStorage[key]; },
});

// Mock fetch
const mockFetch = vi.fn();
vi.stubGlobal("fetch", mockFetch);

describe("api module", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockStorage["token"] = "test-token-123";
  });

  it("fetchBoard sends auth header", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ id: 1, name: "Board", columns: [] }),
    });

    const { fetchBoard } = await import("./api");
    await fetchBoard();

    expect(mockFetch).toHaveBeenCalledWith("/api/board", {
      headers: expect.objectContaining({
        Authorization: "Bearer test-token-123",
      }),
    });
  });

  it("fetchBoard with boardId uses query param", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ id: 5, name: "Other", columns: [] }),
    });

    const { fetchBoard } = await import("./api");
    await fetchBoard(5);

    expect(mockFetch).toHaveBeenCalledWith("/api/board?board_id=5", expect.any(Object));
  });

  it("createCard sends correct body", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ id: 1, title: "Test", details: "", position: 0, icon: "bug", priority: "P1", due_date: "", labels: [] }),
    });

    const { createCard } = await import("./api");
    await createCard(1, "Test", "Details", { icon: "bug", priority: "P1" });

    const [url, opts] = mockFetch.mock.calls[0];
    expect(url).toBe("/api/columns/1/cards");
    const body = JSON.parse(opts.body);
    expect(body.title).toBe("Test");
    expect(body.icon).toBe("bug");
    expect(body.priority).toBe("P1");
  });

  it("apiLogin returns token on success", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ token: "abc123" }),
    });

    const { apiLogin } = await import("./api");
    const result = await apiLogin("user", "pass");
    expect(result).toEqual({ token: "abc123" });
  });

  it("apiLogin returns error on failure", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      json: () => Promise.resolve({ detail: "Invalid credentials" }),
    });

    const { apiLogin } = await import("./api");
    const result = await apiLogin("bad", "bad");
    expect(result).toEqual({ error: "Invalid credentials" });
  });

  it("apiRegister sends display_name", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ token: "new-token", user_id: 2 }),
    });

    const { apiRegister } = await import("./api");
    await apiRegister("newuser", "pass", "New User");

    const body = JSON.parse(mockFetch.mock.calls[0][1].body);
    expect(body.display_name).toBe("New User");
  });

  it("deleteBoard throws on error", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      json: () => Promise.resolve({ detail: "Cannot delete the only board" }),
    });

    const { deleteBoard } = await import("./api");
    await expect(deleteBoard(1)).rejects.toThrow("Cannot delete the only board");
  });
});
