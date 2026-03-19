# High level steps for project

Part 1: Plan

Enrich this document to plan out each of these parts in detail, with substeps listed out as a checklist to be checked off by the agent, and with tests and success critieria for each. Also create an AGENTS.md file inside the frontend directory that describes the existing code there. Ensure the user checks and approves the plan.

Part 2: Scaffolding

Set up the Docker infrastructure, the backend in backend/ with FastAPI, and write the start and stop scripts in the scripts/ directory. This should serve example static HTML to confirm that a 'hello world' example works running locally and also make an API call.

- [x] Create backend/pyproject.toml with uv project config (fastapi, uvicorn, httpx, python-dotenv)
- [x] Create backend/main.py with FastAPI app: GET /api/health, GET /api/hello (OpenRouter test), static file serving at /
- [x] Create backend/static/index.html with hello world page that fetches /api/health
- [x] Create Dockerfile (python:3.12-slim + uv, multi-stage with node:22-slim for frontend)
- [x] Create .env.example with OPENROUTER_API_KEY template
- [x] Create scripts/start.sh and scripts/start.bat (docker build + docker run)
- [x] Create scripts/stop.sh and scripts/stop.bat (docker stop + docker rm)
- [x] Update .gitignore with data/, node_modules/, .next/, out/
- [x] Verify: start Docker Desktop, run scripts/start.bat, confirm http://localhost:8000 shows hello world with "API status: ok"
- [x] Verify: hit http://localhost:8000/api/hello to confirm OpenRouter connectivity

Part 3: Add in Frontend

Now update so that the frontend is statically built and served, so that the app has the demo Kanban board displayed at /. Comprehensive unit and integration tests.

- [x] Set output: "export" in next.config.ts for static export
- [x] Update Dockerfile to multi-stage: build frontend with node, copy out/ to backend static
- [x] Verify: Kanban board renders at http://localhost:8000 with all 5 columns and demo cards

Part 4: Add in a fake user sign in experience

Now update so that on first hitting /, you need to log in with dummy credentials ("user", "password") in order to see the Kanban, and you can log out. Comprehensive tests.

- [x] Add POST /api/login and POST /api/logout endpoints with session tokens
- [x] Create AuthProvider context (lib/auth.tsx) with sessionStorage persistence
- [x] Create LoginForm component
- [x] Gate page.tsx: show LoginForm when no token, KanbanBoard when authenticated
- [x] Add Sign out button to board header
- [x] Verify: login with user/password works, wrong creds rejected, logout invalidates session

Part 5: Database modeling

Now propose a database schema for the Kanban, saving it as JSON. Document the database approach in docs/ and get user sign off.

- [x] Create docs/database-schema.json with users, boards, columns, cards tables
- [x] Schema uses position integers for ordering, foreign keys for relationships

Part 6: Backend

Now add API routes to allow the backend to read and change the Kanban for a given user; test this thoroughly with backend unit tests. The database should be created if it doesn't exist.

- [x] Create backend/db.py with init_db(), get_db(), seed default user + board + 5 columns
- [x] Add GET /api/board (full board with columns and cards)
- [x] Add PUT /api/columns/{id} (rename)
- [x] Add POST /api/columns/{id}/cards (create card)
- [x] Add PUT /api/cards/{id} (update title/details)
- [x] Add PUT /api/cards/{id}/move (move between columns with position management)
- [x] Add DELETE /api/cards/{id}
- [x] Verify: all CRUD operations work via curl, database persists in data/ volume

Part 7: Frontend + Backend

Now have the frontend actually use the backend API, so that the app is a proper persistent Kanban board. Test very throughly.

- [x] Create lib/api.ts with typed fetch functions for all endpoints
- [x] Rewrite KanbanBoard to load from API, persist all changes (rename, add, move, delete)
- [x] Map database integer IDs to string IDs for dnd-kit compatibility (col-N, card-N)
- [x] Verify: login, see empty board, create cards, drag between columns, data persists across restarts

Part 8: AI connectivity

Now allow the backend to make an AI call via OpenRouter. Test connectivity with a simple "2+2" test and ensure the AI call is working.

- [x] GET /api/hello confirmed working with OpenRouter (returns "hello world")

Part 9: AI structured outputs

Now extend the backend call so that it always calls the AI with the JSON of the Kanban board, plus the user's question (and conversation history). The AI should respond with Structured Outputs that includes the response to the user and optionaly an update to the Kanban. Test thoroughly.

- [x] Add POST /api/chat endpoint with conversation history support
- [x] System prompt includes current board JSON and structured output schema
- [x] AI returns {response, actions[]} where actions can be: create_card, move_card, update_card, delete_card, rename_column
- [x] apply_actions() executes all actions against the database
- [x] Verify: AI creates multiple cards in correct columns via structured output

Part 10: AI chat sidebar

Now add a beautiful sidebar widget to the UI supporting full AI chat, and allowing the LLM (as it determines) to update the Kanban based on its Structured Outputs. If the AI updates the Kanban, then the UI should refresh automatically.

- [x] Create ChatSidebar component with message history, input, send button
- [x] Styled to match app design: slides in from right, 400px wide
- [x] User messages in purple bubbles, AI responses in bordered surface bubbles
- [x] "Thinking..." indicator while waiting for AI
- [x] AI Chat toggle button in board header
- [x] Board content shifts left when sidebar is open
- [x] onBoardChanged callback refreshes board from API after AI makes changes
- [x] Verify: open chat, ask AI to create/move/delete cards, board updates automatically
