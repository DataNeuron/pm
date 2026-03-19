# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Project Management application: multi-board Kanban web app with user management, card enhancements (icons, priorities, due dates, labels), and AI chat sidebar. Multi-user local app running in Docker. See `AGENTS.md` for full business requirements and `docs/PLAN.md` for the phased build plan.

## Tech Stack

- **Frontend:** Next.js 16 + React 19 + TypeScript + Tailwind CSS 4 + dnd-kit (drag-and-drop)
- **Backend:** Python FastAPI, serves the statically-built Next.js site at /
- **Database:** SQLite (created automatically if missing, auto-migrates schema)
- **AI:** OpenRouter API (`openai/gpt-oss-120b`), key in `.env` as `OPENROUTER_API_KEY`
- **Packaging:** Single Docker container, using `uv` as the Python package manager
- **Scripts:** Start/stop scripts for Mac, Windows, Linux in `scripts/`

## Commands

### Frontend (from `frontend/`)

```bash
npm install
npm run dev              # Dev server
npm run build            # Production build
npm run lint             # ESLint
npm run test:unit        # Vitest unit tests (31 tests)
npm run test:unit:watch  # Vitest in watch mode
npm run test:e2e         # Playwright end-to-end tests
npm run test:all         # Unit + E2E
```

### Backend (from `backend/`)

```bash
uv sync --extra test     # Install dependencies including test deps
uv run python -m pytest  # Run tests (42 tests)
uv run python -m pytest test_api.py -v  # Verbose
```

## Architecture

**Frontend** (`frontend/src/`):
- `lib/api.ts` — Typed API client: all fetch functions, type definitions (`ApiCard`, `ApiColumn`, `ApiBoard`, `CardLabel`, `BoardSummary`, `UserProfile`)
- `lib/auth.tsx` — AuthContext with login, register, logout
- `lib/kanban.ts` — Re-exports API types for backwards compatibility
- `components/KanbanBoard.tsx` — Main board: manages board state, dnd-kit drag context, board selector, card edit modal integration
- `components/KanbanColumn.tsx` — Column container with droppable zone
- `components/KanbanCard.tsx` — Draggable card with icon, priority badge, due date, labels display
- `components/KanbanCardPreview.tsx` — Drag overlay display
- `components/NewCardForm.tsx` — Add card form
- `components/LoginForm.tsx` — Sign in + registration with mode toggle
- `components/BoardSelector.tsx` — Board switcher dropdown: create, rename, delete boards
- `components/CardEditModal.tsx` — Full card editor: title, details, icon picker, priority, due date, labels
- `components/CardIcon.tsx` — Emoji-based icon component (20 icons)
- `components/ChatSidebar.tsx` — AI chat widget

**Backend** (`backend/`):
- `main.py` — FastAPI app with routes: auth (login/register/logout), user profile, boards CRUD, columns, cards CRUD (with icons/priority/due_date/labels), labels CRUD, AI chat, health
- `db.py` — SQLite schema (users, boards, columns, cards, labels, card_labels), auto-migration, seed data
- `test_api.py` — 42 comprehensive API tests

**Database schema:**
- `users` (id, username, password_hash, salt, display_name, created_at)
- `boards` (id, user_id, name, created_at)
- `columns` (id, board_id, title, position)
- `cards` (id, column_id, title, details, position, icon, priority, due_date, created_at)
- `labels` (id, board_id, name, color)
- `card_labels` (card_id, label_id)

**Data flow:** Frontend <-> FastAPI REST API <-> SQLite; AI chat sends conversation + board JSON to backend, which calls OpenRouter and returns structured output (response text + optional board mutations).

## Color Scheme

- Accent Yellow: `#ecad0a`
- Blue Primary: `#209dd7`
- Purple Secondary: `#753991`
- Dark Navy: `#032147`
- Gray Text: `#888888`

## Coding Standards

1. Use latest library versions and idiomatic approaches
2. Keep it simple: no over-engineering, no unnecessary defensive programming, no extra features
3. Be concise. No emojis ever.
4. When hitting issues, identify root cause with evidence before attempting a fix
