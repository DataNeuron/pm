import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import clsx from "clsx";
import { CardIcon } from "@/components/CardIcon";
import type { ApiCard } from "@/lib/api";

type KanbanCardProps = {
  card: ApiCard;
  onDelete: (cardId: number) => void;
  onEdit: (card: ApiCard) => void;
};

const PRIORITY_COLORS: Record<string, string> = {
  P0: "bg-red-500 text-white",
  P1: "bg-orange-400 text-white",
  P2: "bg-yellow-400 text-[var(--navy-dark)]",
  P3: "bg-blue-300 text-[var(--navy-dark)]",
};

const formatDueDate = (date: string): string => {
  if (!date) return "";
  const d = new Date(date + "T00:00:00");
  const now = new Date();
  now.setHours(0, 0, 0, 0);
  const diff = Math.ceil((d.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));
  if (diff < 0) return `${Math.abs(diff)}d overdue`;
  if (diff === 0) return "Due today";
  if (diff === 1) return "Due tomorrow";
  if (diff <= 7) return `Due in ${diff}d`;
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
};

const isDueSoon = (date: string): "overdue" | "soon" | "normal" => {
  if (!date) return "normal";
  const d = new Date(date + "T00:00:00");
  const now = new Date();
  now.setHours(0, 0, 0, 0);
  const diff = Math.ceil((d.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));
  if (diff < 0) return "overdue";
  if (diff <= 2) return "soon";
  return "normal";
};

export const KanbanCard = ({ card, onDelete, onEdit }: KanbanCardProps) => {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id: `card-${card.id}` });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  const dueStatus = isDueSoon(card.due_date);

  return (
    <article
      ref={setNodeRef}
      style={style}
      className={clsx(
        "group rounded-2xl border border-transparent bg-white px-4 py-4 shadow-[0_12px_24px_rgba(3,33,71,0.08)]",
        "transition-all duration-150",
        isDragging && "opacity-60 shadow-[0_18px_32px_rgba(3,33,71,0.16)]"
      )}
      {...attributes}
      {...listeners}
      data-testid={`card-${card.id}`}
    >
      {/* Labels row */}
      {card.labels && card.labels.length > 0 && (
        <div className="mb-2 flex flex-wrap gap-1">
          {card.labels.map((label) => (
            <span
              key={label.id}
              className="rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-white"
              style={{ backgroundColor: label.color }}
            >
              {label.name}
            </span>
          ))}
        </div>
      )}

      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            {card.icon && <CardIcon icon={card.icon} size={14} />}
            <h4 className="font-display text-sm font-semibold text-[var(--navy-dark)] leading-tight">
              {card.title}
            </h4>
          </div>
          {card.details && (
            <p className="mt-1.5 text-xs leading-5 text-[var(--gray-text)] line-clamp-2">
              {card.details}
            </p>
          )}
        </div>

        <div className="flex shrink-0 gap-1 opacity-0 transition group-hover:opacity-100">
          <button
            type="button"
            onClick={(e) => { e.stopPropagation(); onEdit(card); }}
            className="rounded-full border border-transparent p-1 text-[var(--gray-text)] transition hover:border-[var(--stroke)] hover:text-[var(--primary-blue)]"
            aria-label={`Edit ${card.title}`}
          >
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
              <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
            </svg>
          </button>
          <button
            type="button"
            onClick={(e) => { e.stopPropagation(); onDelete(card.id); }}
            className="rounded-full border border-transparent p-1 text-[var(--gray-text)] transition hover:border-[var(--stroke)] hover:text-red-500"
            aria-label={`Delete ${card.title}`}
          >
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M18 6L6 18M6 6l12 12" />
            </svg>
          </button>
        </div>
      </div>

      {/* Bottom metadata row */}
      {(card.priority || card.due_date) && (
        <div className="mt-2 flex items-center gap-2">
          {card.priority && (
            <span className={clsx("rounded px-1.5 py-0.5 text-[10px] font-bold", PRIORITY_COLORS[card.priority])}>
              {card.priority}
            </span>
          )}
          {card.due_date && (
            <span className={clsx(
              "text-[10px] font-semibold",
              dueStatus === "overdue" && "text-red-500",
              dueStatus === "soon" && "text-orange-500",
              dueStatus === "normal" && "text-[var(--gray-text)]",
            )}>
              {formatDueDate(card.due_date)}
            </span>
          )}
        </div>
      )}
    </article>
  );
};
