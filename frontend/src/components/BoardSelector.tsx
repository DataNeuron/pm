"use client";

import { useState, useEffect, useCallback } from "react";
import {
  fetchBoards,
  createBoard,
  updateBoard,
  deleteBoard,
  type BoardSummary,
} from "@/lib/api";

type BoardSelectorProps = {
  activeBoardId: number | null;
  onSelectBoard: (boardId: number) => void;
};

export const BoardSelector = ({ activeBoardId, onSelectBoard }: BoardSelectorProps) => {
  const [boards, setBoards] = useState<BoardSummary[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const [newBoardName, setNewBoardName] = useState("");
  const [creating, setCreating] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState("");

  const loadBoards = useCallback(async () => {
    try {
      const data = await fetchBoards();
      setBoards(data);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    loadBoards();
  }, [loadBoards]);

  const handleCreate = async () => {
    const name = newBoardName.trim();
    if (!name) return;
    setCreating(true);
    try {
      const board = await createBoard(name);
      setNewBoardName("");
      await loadBoards();
      onSelectBoard(board.id);
    } catch {
      // ignore
    }
    setCreating(false);
  };

  const handleRename = async (boardId: number) => {
    const name = editName.trim();
    if (!name) return;
    await updateBoard(boardId, name);
    setEditingId(null);
    await loadBoards();
  };

  const handleDelete = async (boardId: number) => {
    try {
      await deleteBoard(boardId);
      await loadBoards();
      if (boardId === activeBoardId) {
        const remaining = boards.filter((b) => b.id !== boardId);
        if (remaining.length > 0) onSelectBoard(remaining[0].id);
      }
    } catch {
      // Cannot delete only board
    }
  };

  const activeBoard = boards.find((b) => b.id === activeBoardId);

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 rounded-full border border-[var(--stroke)] px-4 py-2.5 text-xs font-semibold uppercase tracking-wide text-[var(--navy-dark)] transition hover:border-[var(--primary-blue)]"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <rect x="3" y="3" width="7" height="7" rx="1" />
          <rect x="14" y="3" width="7" height="7" rx="1" />
          <rect x="3" y="14" width="7" height="7" rx="1" />
          <rect x="14" y="14" width="7" height="7" rx="1" />
        </svg>
        {activeBoard?.name || "Select Board"}
        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>

      {isOpen && (
        <div className="absolute left-0 top-full z-40 mt-2 w-72 rounded-2xl border border-[var(--stroke)] bg-white p-3 shadow-[var(--shadow)]">
          <p className="mb-2 px-2 text-xs font-semibold uppercase tracking-[0.2em] text-[var(--gray-text)]">
            Your Boards
          </p>

          <div className="max-h-64 space-y-1 overflow-y-auto">
            {boards.map((board) => (
              <div
                key={board.id}
                className={`group flex items-center justify-between rounded-xl px-3 py-2.5 transition ${
                  board.id === activeBoardId
                    ? "bg-[var(--primary-blue)]/10 text-[var(--primary-blue)]"
                    : "hover:bg-[var(--surface)]"
                }`}
              >
                {editingId === board.id ? (
                  <input
                    value={editName}
                    onChange={(e) => setEditName(e.target.value)}
                    onBlur={() => handleRename(board.id)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") handleRename(board.id);
                      if (e.key === "Escape") setEditingId(null);
                    }}
                    className="flex-1 rounded border border-[var(--primary-blue)] bg-white px-2 py-1 text-sm outline-none"
                    autoFocus
                  />
                ) : (
                  <>
                    <button
                      type="button"
                      onClick={() => { onSelectBoard(board.id); setIsOpen(false); }}
                      className="flex flex-1 flex-col text-left"
                    >
                      <span className="text-sm font-semibold text-[var(--navy-dark)]">
                        {board.name}
                      </span>
                      <span className="text-xs text-[var(--gray-text)]">
                        {board.card_count} cards / {board.column_count} columns
                      </span>
                    </button>
                    <div className="flex gap-1 opacity-0 transition group-hover:opacity-100">
                      <button
                        type="button"
                        onClick={() => { setEditingId(board.id); setEditName(board.name); }}
                        className="rounded p-1 text-xs text-[var(--gray-text)] hover:text-[var(--navy-dark)]"
                        aria-label={`Rename ${board.name}`}
                      >
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                          <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
                        </svg>
                      </button>
                      {boards.length > 1 && (
                        <button
                          type="button"
                          onClick={() => handleDelete(board.id)}
                          className="rounded p-1 text-xs text-[var(--gray-text)] hover:text-red-500"
                          aria-label={`Delete ${board.name}`}
                        >
                          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                          </svg>
                        </button>
                      )}
                    </div>
                  </>
                )}
              </div>
            ))}
          </div>

          <div className="mt-2 border-t border-[var(--stroke)] pt-2">
            <div className="flex gap-2">
              <input
                value={newBoardName}
                onChange={(e) => setNewBoardName(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") handleCreate(); }}
                placeholder="New board name..."
                className="flex-1 rounded-xl border border-[var(--stroke)] px-3 py-2 text-sm outline-none transition focus:border-[var(--primary-blue)]"
              />
              <button
                type="button"
                onClick={handleCreate}
                disabled={creating || !newBoardName.trim()}
                className="rounded-xl bg-[var(--secondary-purple)] px-3 py-2 text-xs font-semibold text-white transition hover:brightness-110 disabled:opacity-50"
              >
                Add
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
