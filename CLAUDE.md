# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Project Management MVP: a Kanban board web app with AI chat sidebar. Single-user local app running in Docker. See `AGENTS.md` for full business requirements and `docs/PLAN.md` for the phased build plan.

## Tech Stack

- **Frontend:** Next.js 16 + React 19 + TypeScript + Tailwind CSS 4 + dnd-kit (drag-and-drop)
- **Backend:** Python FastAPI, serves the statically-built Next.js site at /
- **Database:** SQLite (created automatically if missing)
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
npm run test:unit        # Vitest unit tests
npm run test:unit:watch  # Vitest in watch mode
npm run test:e2e         # Playwright end-to-end tests
npm run test:all         # Unit + E2E
```

### Backend (from `backend/`)

```bash
uv sync                  # Install dependencies
uv run python -m pytest  # Run tests (when backend exists)
```

## Architecture

**Frontend** (`frontend/src/`):
- `lib/kanban.ts` — Core types (`Card`, `Column`, `BoardData`) and pure functions (`moveCard`, `createId`). This is the data model.
- `components/KanbanBoard.tsx` — Main board component: manages board state, wires up dnd-kit drag context, handles column rename/card add/delete
- `components/KanbanColumn.tsx`, `KanbanCard.tsx`, `KanbanCardPreview.tsx`, `NewCardForm.tsx` — Column and card UI

The board has 5 fixed columns (renameable). Cards are stored in a flat `Record<string, Card>` map; columns hold ordered `cardIds` arrays. Drag-and-drop uses dnd-kit's `closestCorners` collision strategy.

**Backend** (`backend/`): FastAPI serving static frontend + REST API for Kanban CRUD + AI chat endpoint via OpenRouter.

**Data flow (target):** Frontend <-> FastAPI REST API <-> SQLite for persistence; AI chat sidebar sends conversation + board JSON to backend, which calls OpenRouter and returns structured output (response text + optional board mutations).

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
