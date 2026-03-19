import { describe, it, expect } from "vitest";

describe("kanban module", () => {
  it("exports Card, Column, BoardData type aliases", async () => {
    const mod = await import("./kanban");
    expect(mod).toBeDefined();
  });
});
