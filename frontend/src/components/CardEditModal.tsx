"use client";

import { useState } from "react";
import { CardIcon, ICON_NAMES } from "@/components/CardIcon";
import type { ApiCard, CardLabel } from "@/lib/api";

type CardEditModalProps = {
  card: ApiCard;
  boardLabels: CardLabel[];
  onSave: (cardId: number, data: {
    title: string;
    details: string;
    icon: string;
    priority: string;
    due_date: string;
    label_ids: number[];
  }) => void;
  onClose: () => void;
};

const PRIORITIES = ["", "P0", "P1", "P2", "P3"];
const PRIORITY_LABELS: Record<string, string> = {
  "": "None",
  P0: "P0 - Critical",
  P1: "P1 - High",
  P2: "P2 - Medium",
  P3: "P3 - Low",
};

export const CardEditModal = ({ card, boardLabels, onSave, onClose }: CardEditModalProps) => {
  const [title, setTitle] = useState(card.title);
  const [details, setDetails] = useState(card.details);
  const [icon, setIcon] = useState(card.icon || "");
  const [priority, setPriority] = useState(card.priority || "");
  const [dueDate, setDueDate] = useState(card.due_date || "");
  const [selectedLabelIds, setSelectedLabelIds] = useState<number[]>(
    card.labels?.map((l) => l.id) || []
  );
  const [showIcons, setShowIcons] = useState(false);

  const toggleLabel = (labelId: number) => {
    setSelectedLabelIds((prev) =>
      prev.includes(labelId) ? prev.filter((id) => id !== labelId) : [...prev, labelId]
    );
  };

  const handleSave = () => {
    if (!title.trim()) return;
    onSave(card.id, {
      title: title.trim(),
      details: details.trim(),
      icon,
      priority,
      due_date: dueDate,
      label_ids: selectedLabelIds,
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" onClick={onClose}>
      <div
        className="w-full max-w-lg rounded-3xl border border-[var(--stroke)] bg-white p-6 shadow-[var(--shadow)]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between">
          <h2 className="font-display text-lg font-semibold text-[var(--navy-dark)]">Edit Card</h2>
          <button type="button" onClick={onClose} className="text-[var(--gray-text)] hover:text-[var(--navy-dark)]">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M18 6L6 18M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="mt-4 space-y-4">
          {/* Title + Icon */}
          <div>
            <label className="text-xs font-semibold uppercase tracking-wide text-[var(--gray-text)]">Title</label>
            <div className="mt-1 flex gap-2">
              <button
                type="button"
                onClick={() => setShowIcons(!showIcons)}
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[var(--stroke)] transition hover:border-[var(--primary-blue)]"
              >
                {icon ? <CardIcon icon={icon} size={18} /> : (
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--gray-text)" strokeWidth="2">
                    <circle cx="12" cy="12" r="10" />
                    <path d="M12 8v8M8 12h8" />
                  </svg>
                )}
              </button>
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="flex-1 rounded-xl border border-[var(--stroke)] px-3 py-2 text-sm font-medium text-[var(--navy-dark)] outline-none transition focus:border-[var(--primary-blue)]"
              />
            </div>
            {showIcons && (
              <div className="mt-2 flex flex-wrap gap-1 rounded-xl border border-[var(--stroke)] p-2">
                <button
                  type="button"
                  onClick={() => { setIcon(""); setShowIcons(false); }}
                  className={`rounded-lg p-1.5 text-xs transition ${!icon ? "bg-[var(--primary-blue)]/10" : "hover:bg-[var(--surface)]"}`}
                >
                  None
                </button>
                {ICON_NAMES.map((name) => (
                  <button
                    key={name}
                    type="button"
                    onClick={() => { setIcon(name); setShowIcons(false); }}
                    className={`rounded-lg p-1.5 transition ${icon === name ? "bg-[var(--primary-blue)]/10" : "hover:bg-[var(--surface)]"}`}
                  >
                    <CardIcon icon={name} size={18} />
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Details */}
          <div>
            <label className="text-xs font-semibold uppercase tracking-wide text-[var(--gray-text)]">Details</label>
            <textarea
              value={details}
              onChange={(e) => setDetails(e.target.value)}
              rows={3}
              className="mt-1 w-full resize-none rounded-xl border border-[var(--stroke)] px-3 py-2 text-sm text-[var(--navy-dark)] outline-none transition focus:border-[var(--primary-blue)]"
            />
          </div>

          {/* Priority + Due Date */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-semibold uppercase tracking-wide text-[var(--gray-text)]">Priority</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[var(--stroke)] px-3 py-2 text-sm text-[var(--navy-dark)] outline-none transition focus:border-[var(--primary-blue)]"
              >
                {PRIORITIES.map((p) => (
                  <option key={p} value={p}>{PRIORITY_LABELS[p]}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs font-semibold uppercase tracking-wide text-[var(--gray-text)]">Due Date</label>
              <input
                type="date"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[var(--stroke)] px-3 py-2 text-sm text-[var(--navy-dark)] outline-none transition focus:border-[var(--primary-blue)]"
              />
            </div>
          </div>

          {/* Labels */}
          {boardLabels.length > 0 && (
            <div>
              <label className="text-xs font-semibold uppercase tracking-wide text-[var(--gray-text)]">Labels</label>
              <div className="mt-1 flex flex-wrap gap-2">
                {boardLabels.map((label) => (
                  <button
                    key={label.id}
                    type="button"
                    onClick={() => toggleLabel(label.id)}
                    className={`rounded-full border-2 px-3 py-1 text-xs font-semibold transition ${
                      selectedLabelIds.includes(label.id)
                        ? "text-white"
                        : "border-transparent opacity-50 hover:opacity-100"
                    }`}
                    style={{
                      backgroundColor: selectedLabelIds.includes(label.id) ? label.color : `${label.color}20`,
                      borderColor: selectedLabelIds.includes(label.id) ? label.color : "transparent",
                      color: selectedLabelIds.includes(label.id) ? "white" : label.color,
                    }}
                  >
                    {label.name}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="mt-6 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-full border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-wide text-[var(--gray-text)] transition hover:text-[var(--navy-dark)]"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={handleSave}
            disabled={!title.trim()}
            className="rounded-full bg-[var(--secondary-purple)] px-5 py-2 text-xs font-semibold uppercase tracking-wide text-white transition hover:brightness-110 disabled:opacity-50"
          >
            Save
          </button>
        </div>
      </div>
    </div>
  );
};
