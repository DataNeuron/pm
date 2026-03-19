# Code Review

## Summary

The MVP is functional end-to-end: Docker container serves a Next.js frontend via FastAPI, with SQLite persistence, session auth, full Kanban CRUD, and AI chat that can mutate the board. The code is clean and well-structured for an MVP. The issues below are prioritized by severity.

## Critical

### 1. Unsalted SHA-256 password hashing (backend/db.py:22)
`hash_password` uses plain SHA-256 with no salt. A single rainbow table cracks every password in the database. For MVP with hardcoded credentials this is acceptable, but must be replaced before any real user data.
**Fix:** Use `bcrypt` or `hashlib.scrypt` with a per-user salt.

### 2. In-memory session storage (backend/main.py:21)
`sessions: dict[str, int]` lives in process memory. Every container restart logs out all users. If uvicorn runs multiple workers, sessions aren't shared.
**Fix:** Store sessions in SQLite or use signed JWT tokens.

## High

### 3. No error recovery on optimistic UI updates (KanbanBoard.tsx)
Drag-and-drop, rename, and delete all update local state before the API call. If the API fails, the UI shows stale state with no rollback or error indication.
**Fix:** Catch API errors and either rollback state or reload the board.

### 4. AI structured output parsing is fragile (backend/main.py, chat endpoint)
The chat endpoint strips markdown fences and parses JSON, but if the AI returns malformed JSON, the raw text is returned as the response. The `apply_actions` function doesn't validate action shapes -- a missing key causes a KeyError crash.
**Fix:** Validate each action dict before applying. Wrap `apply_actions` in a try/except so a bad action doesn't crash the endpoint.

### 5. Scattered ID format conversion (KanbanBoard.tsx)
The frontend uses string IDs (`card-1`, `col-2`) for dnd-kit compatibility while the backend uses integers. Conversion via `parseInt(id.replace("card-", ""))` is repeated ~10 times across handlers, and a malformed ID would produce NaN silently.
**Fix:** Extract helper functions `toCardId(n: number)` and `fromCardId(s: string)` in a single place.

## Medium

### 6. Unused code: initialData in kanban.ts
`initialData` with 8 demo cards and `moveCard`/`createId` functions are no longer used since Part 7 replaced local state with API calls. Dead code adds confusion.
**Fix:** Remove `initialData`, `moveCard`, and `createId` from `kanban.ts`. Keep only the type exports (`Card`, `Column`, `BoardData`).

### 7. Database connections not using context managers (backend/main.py, db.py)
Every route manually calls `conn = get_db()` and `conn.close()`. If an exception occurs between open and close, the connection leaks.
**Fix:** Use `with get_db() as conn:` pattern or a FastAPI dependency that yields the connection.

### 8. AI model not configurable (backend/main.py:16)
`AI_MODEL = "openai/gpt-oss-120b"` is hardcoded. The hello endpoint uses a different model (`openai/gpt-4o-mini`). Should be consistent and configurable.
**Fix:** Read from `os.getenv("AI_MODEL", "openai/gpt-oss-120b")` and use it in both endpoints.

### 9. No CORS configuration
The backend has no CORS middleware. This works because the frontend is served from the same origin, but if the frontend is ever served separately during development (e.g., `npm run dev` on port 3000), API calls will fail.
**Fix:** Add `CORSMiddleware` gated behind a dev flag or an env var.

## Low

### 10. Column rename has no debounce (KanbanBoard.tsx)
`handleRenameColumn` fires an API call on every keystroke. Typing "New Name" sends 8 API requests.
**Fix:** Debounce the API call (300-500ms) while keeping the local state update immediate.

### 11. Chat sidebar doesn't clear on logout
If a user logs out and back in, the chat history from the previous session may still be visible (React state persists if the component doesn't unmount).
**Fix:** Clear messages when the sidebar closes or on logout.

### 12. No loading/error states for card operations
Creating and deleting cards have no visual feedback. The user doesn't know if a card creation is in progress or has failed.

### 13. Static files in backend/static/ are vestigial
The hello world `index.html` from Part 2 still exists in `backend/static/` but is overwritten by the Docker COPY of the frontend build. Not harmful but confusing.
**Fix:** Remove `backend/static/index.html` or add it to `.dockerignore`.

## Architecture Notes

- The frontend/backend split is clean. API client (`lib/api.ts`) centralizes all fetch calls.
- The Pydantic models for request validation are good.
- The multi-stage Docker build is efficient (frontend build cached separately from backend).
- The `apply_actions` pattern for AI board mutations is a solid design -- keeps AI logic on the backend.
