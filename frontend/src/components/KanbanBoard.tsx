"use client";

import { useCallback, useEffect, useState } from "react";
import {
  DndContext,
  DragOverlay,
  PointerSensor,
  useSensor,
  useSensors,
  closestCorners,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { useAuth } from "@/lib/auth";
import { KanbanColumn } from "@/components/KanbanColumn";
import { KanbanCardPreview } from "@/components/KanbanCardPreview";
import { ChatSidebar } from "@/components/ChatSidebar";
import {
  fetchBoard,
  renameColumn as apiRenameColumn,
  createCard as apiCreateCard,
  moveCard as apiMoveCard,
  deleteCard as apiDeleteCard,
  type ApiBoard,
  type ApiCard,
} from "@/lib/api";

export const KanbanBoard = () => {
  const { logout } = useAuth();
  const [board, setBoard] = useState<ApiBoard | null>(null);
  const [activeCard, setActiveCard] = useState<ApiCard | null>(null);
  const [loading, setLoading] = useState(true);
  const [chatOpen, setChatOpen] = useState(false);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    })
  );

  const loadBoard = useCallback(async () => {
    try {
      const data = await fetchBoard();
      setBoard(data);
    } catch {
      logout();
    } finally {
      setLoading(false);
    }
  }, [logout]);

  useEffect(() => {
    loadBoard();
  }, [loadBoard]);

  const findCardColumn = (cardId: string) => {
    if (!board) return null;
    const numId = parseInt(cardId.replace("card-", ""));
    for (const col of board.columns) {
      if (col.cards.some((c) => c.id === numId)) return col;
    }
    return null;
  };

  const findCard = (cardId: string) => {
    if (!board) return null;
    const numId = parseInt(cardId.replace("card-", ""));
    for (const col of board.columns) {
      const card = col.cards.find((c) => c.id === numId);
      if (card) return card;
    }
    return null;
  };

  const handleDragStart = (event: DragStartEvent) => {
    const id = event.active.id as string;
    const card = findCard(id);
    setActiveCard(card || null);
  };

  const handleDragEnd = async (event: DragEndEvent) => {
    const { active, over } = event;
    setActiveCard(null);

    if (!over || !board || active.id === over.id) return;

    const activeId = active.id as string;
    const overId = over.id as string;
    const activeNumId = parseInt(activeId.replace("card-", ""));

    const sourceCol = findCardColumn(activeId);
    if (!sourceCol) return;

    let targetCol = board.columns.find((c) => `col-${c.id}` === overId);
    let targetPos: number;

    if (targetCol) {
      targetPos = targetCol.cards.length;
      if (targetCol.id === sourceCol.id) {
        targetPos = targetCol.cards.length - 1;
      }
    } else {
      targetCol = findCardColumn(overId) || undefined;
      if (!targetCol) return;
      const overNumId = parseInt(overId.replace("card-", ""));
      const overIndex = targetCol.cards.findIndex((c) => c.id === overNumId);
      targetPos = overIndex;
    }

    if (!targetCol) return;

    setBoard((prev) => {
      if (!prev) return prev;
      const newColumns = prev.columns.map((col) => ({
        ...col,
        cards: col.cards.filter((c) => c.id !== activeNumId),
      }));
      const card = sourceCol.cards.find((c) => c.id === activeNumId);
      if (!card) return prev;
      const tCol = newColumns.find((c) => c.id === targetCol!.id);
      if (tCol) {
        tCol.cards.splice(targetPos, 0, { ...card, position: targetPos });
        tCol.cards.forEach((c, i) => (c.position = i));
      }
      return { ...prev, columns: newColumns };
    });

    await apiMoveCard(activeNumId, targetCol.id, targetPos);
  };

  const handleRenameColumn = async (columnId: string, title: string) => {
    const numId = parseInt(columnId.replace("col-", ""));
    setBoard((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        columns: prev.columns.map((c) =>
          c.id === numId ? { ...c, title } : c
        ),
      };
    });
    await apiRenameColumn(numId, title);
  };

  const handleAddCard = async (columnId: string, title: string, details: string) => {
    const numId = parseInt(columnId.replace("col-", ""));
    const card = await apiCreateCard(numId, title, details || "No details yet.");
    setBoard((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        columns: prev.columns.map((c) =>
          c.id === numId ? { ...c, cards: [...c.cards, card] } : c
        ),
      };
    });
  };

  const handleDeleteCard = async (columnId: string, cardId: string) => {
    const numCardId = parseInt(cardId.replace("card-", ""));
    const numColId = parseInt(columnId.replace("col-", ""));
    setBoard((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        columns: prev.columns.map((c) =>
          c.id === numColId
            ? { ...c, cards: c.cards.filter((card) => card.id !== numCardId) }
            : c
        ),
      };
    });
    await apiDeleteCard(numCardId);
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-sm text-[var(--gray-text)]">Loading board...</p>
      </div>
    );
  }

  if (!board) return null;

  return (
    <div className="relative overflow-hidden">
      <div className="pointer-events-none absolute left-0 top-0 h-[420px] w-[420px] -translate-x-1/3 -translate-y-1/3 rounded-full bg-[radial-gradient(circle,_rgba(32,157,215,0.25)_0%,_rgba(32,157,215,0.05)_55%,_transparent_70%)]" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-[520px] w-[520px] translate-x-1/4 translate-y-1/4 rounded-full bg-[radial-gradient(circle,_rgba(117,57,145,0.18)_0%,_rgba(117,57,145,0.05)_55%,_transparent_75%)]" />

      <main className={`relative mx-auto flex min-h-screen max-w-[1500px] flex-col gap-10 px-6 pb-16 pt-12 transition-all duration-300 ${chatOpen ? "mr-[400px]" : ""}`}>
        <header className="flex flex-col gap-6 rounded-[32px] border border-[var(--stroke)] bg-white/80 p-8 shadow-[var(--shadow)] backdrop-blur">
          <div className="flex flex-wrap items-start justify-between gap-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.35em] text-[var(--gray-text)]">
                Single Board Kanban
              </p>
              <h1 className="mt-3 font-display text-4xl font-semibold text-[var(--navy-dark)]">
                Kanban Studio
              </h1>
              <p className="mt-3 max-w-xl text-sm leading-6 text-[var(--gray-text)]">
                Keep momentum visible. Rename columns, drag cards between stages,
                and capture quick notes without getting buried in settings.
              </p>
            </div>
            <div className="flex items-start gap-3">
              <button
                type="button"
                onClick={() => setChatOpen(!chatOpen)}
                className="rounded-full bg-[var(--primary-blue)] px-5 py-2.5 text-xs font-semibold uppercase tracking-wide text-white transition hover:brightness-110"
              >
                {chatOpen ? "Hide AI" : "AI Chat"}
              </button>
              <button
                type="button"
                onClick={logout}
                className="rounded-full border border-[var(--stroke)] px-4 py-2.5 text-xs font-semibold uppercase tracking-wide text-[var(--gray-text)] transition hover:text-[var(--navy-dark)]"
              >
                Sign out
              </button>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            {board.columns.map((column) => (
              <div
                key={column.id}
                className="flex items-center gap-2 rounded-full border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-[var(--navy-dark)]"
              >
                <span className="h-2 w-2 rounded-full bg-[var(--accent-yellow)]" />
                {column.title}
              </div>
            ))}
          </div>
        </header>

        <DndContext
          sensors={sensors}
          collisionDetection={closestCorners}
          onDragStart={handleDragStart}
          onDragEnd={handleDragEnd}
        >
          <section className="grid gap-6 lg:grid-cols-5">
            {board.columns.map((column) => (
              <KanbanColumn
                key={column.id}
                column={{
                  id: `col-${column.id}`,
                  title: column.title,
                  cardIds: column.cards.map((c) => `card-${c.id}`),
                }}
                cards={column.cards.map((c) => ({
                  id: `card-${c.id}`,
                  title: c.title,
                  details: c.details,
                }))}
                onRename={handleRenameColumn}
                onAddCard={handleAddCard}
                onDeleteCard={handleDeleteCard}
              />
            ))}
          </section>
          <DragOverlay>
            {activeCard ? (
              <div className="w-[260px]">
                <KanbanCardPreview
                  card={{
                    id: `card-${activeCard.id}`,
                    title: activeCard.title,
                    details: activeCard.details,
                  }}
                />
              </div>
            ) : null}
          </DragOverlay>
        </DndContext>
      </main>

      <ChatSidebar
        isOpen={chatOpen}
        onClose={() => setChatOpen(false)}
        onBoardChanged={loadBoard}
      />
    </div>
  );
};
