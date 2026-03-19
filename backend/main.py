import json
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import httpx

from db import get_db, hash_password, init_db

AI_MODEL = "openai/gpt-oss-120b"

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

app = FastAPI()
security = HTTPBearer()

# session token -> user_id
sessions: dict[str, int] = {}


class LoginRequest(BaseModel):
    username: str
    password: str


class CardCreate(BaseModel):
    title: str
    details: str = ""


class CardUpdate(BaseModel):
    title: str | None = None
    details: str | None = None


class CardMove(BaseModel):
    column_id: int
    position: int


class ColumnRename(BaseModel):
    title: str


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> int:
    user_id = sessions.get(credentials.credentials)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid session")
    return user_id


def get_user_board(user_id: int):
    conn = get_db()
    board = conn.execute("SELECT id, name FROM boards WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    if not board:
        raise HTTPException(status_code=404, detail="No board found")
    return board


@app.on_event("startup")
def startup():
    init_db()


# --- Auth ---

@app.post("/api/login")
def login(req: LoginRequest):
    conn = get_db()
    user = conn.execute(
        "SELECT id FROM users WHERE username = ? AND password_hash = ?",
        (req.username, hash_password(req.password)),
    ).fetchone()
    conn.close()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = secrets.token_hex(32)
    sessions[token] = user["id"]
    return {"token": token}


@app.post("/api/logout")
def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials.credentials not in sessions:
        raise HTTPException(status_code=401, detail="Invalid session")
    del sessions[credentials.credentials]
    return {"status": "ok"}


# --- Board ---

@app.get("/api/board")
def get_board(user_id: int = Depends(get_current_user)):
    board = get_user_board(user_id)
    conn = get_db()
    columns = conn.execute(
        "SELECT id, title, position FROM columns WHERE board_id = ? ORDER BY position",
        (board["id"],),
    ).fetchall()

    result_columns = []
    for col in columns:
        cards = conn.execute(
            "SELECT id, title, details, position FROM cards WHERE column_id = ? ORDER BY position",
            (col["id"],),
        ).fetchall()
        result_columns.append({
            "id": col["id"],
            "title": col["title"],
            "position": col["position"],
            "cards": [dict(c) for c in cards],
        })

    conn.close()
    return {"id": board["id"], "name": board["name"], "columns": result_columns}


# --- Columns ---

@app.put("/api/columns/{column_id}")
def rename_column(column_id: int, req: ColumnRename, user_id: int = Depends(get_current_user)):
    board = get_user_board(user_id)
    conn = get_db()
    col = conn.execute(
        "SELECT id FROM columns WHERE id = ? AND board_id = ?", (column_id, board["id"])
    ).fetchone()
    if not col:
        conn.close()
        raise HTTPException(status_code=404, detail="Column not found")
    conn.execute("UPDATE columns SET title = ? WHERE id = ?", (req.title, column_id))
    conn.commit()
    conn.close()
    return {"status": "ok"}


# --- Cards ---

@app.post("/api/columns/{column_id}/cards")
def create_card(column_id: int, req: CardCreate, user_id: int = Depends(get_current_user)):
    board = get_user_board(user_id)
    conn = get_db()
    col = conn.execute(
        "SELECT id FROM columns WHERE id = ? AND board_id = ?", (column_id, board["id"])
    ).fetchone()
    if not col:
        conn.close()
        raise HTTPException(status_code=404, detail="Column not found")

    max_pos = conn.execute(
        "SELECT COALESCE(MAX(position), -1) as mp FROM cards WHERE column_id = ?", (column_id,)
    ).fetchone()["mp"]

    conn.execute(
        "INSERT INTO cards (column_id, title, details, position) VALUES (?, ?, ?, ?)",
        (column_id, req.title, req.details, max_pos + 1),
    )
    conn.commit()
    card_id = conn.execute("SELECT last_insert_rowid() as id").fetchone()["id"]
    conn.close()
    return {"id": card_id, "title": req.title, "details": req.details, "position": max_pos + 1}


@app.put("/api/cards/{card_id}")
def update_card(card_id: int, req: CardUpdate, user_id: int = Depends(get_current_user)):
    board = get_user_board(user_id)
    conn = get_db()
    card = conn.execute(
        "SELECT c.id FROM cards c JOIN columns col ON c.column_id = col.id WHERE c.id = ? AND col.board_id = ?",
        (card_id, board["id"]),
    ).fetchone()
    if not card:
        conn.close()
        raise HTTPException(status_code=404, detail="Card not found")

    updates = {}
    if req.title is not None:
        updates["title"] = req.title
    if req.details is not None:
        updates["details"] = req.details
    if updates:
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(f"UPDATE cards SET {set_clause} WHERE id = ?", (*updates.values(), card_id))
        conn.commit()
    conn.close()
    return {"status": "ok"}


@app.put("/api/cards/{card_id}/move")
def move_card(card_id: int, req: CardMove, user_id: int = Depends(get_current_user)):
    board = get_user_board(user_id)
    conn = get_db()

    card = conn.execute(
        "SELECT c.id, c.column_id, c.position FROM cards c JOIN columns col ON c.column_id = col.id WHERE c.id = ? AND col.board_id = ?",
        (card_id, board["id"]),
    ).fetchone()
    if not card:
        conn.close()
        raise HTTPException(status_code=404, detail="Card not found")

    target_col = conn.execute(
        "SELECT id FROM columns WHERE id = ? AND board_id = ?", (req.column_id, board["id"])
    ).fetchone()
    if not target_col:
        conn.close()
        raise HTTPException(status_code=404, detail="Target column not found")

    old_col_id = card["column_id"]
    old_pos = card["position"]

    # Remove from old position
    conn.execute(
        "UPDATE cards SET position = position - 1 WHERE column_id = ? AND position > ?",
        (old_col_id, old_pos),
    )

    # Make space in target column
    conn.execute(
        "UPDATE cards SET position = position + 1 WHERE column_id = ? AND position >= ?",
        (req.column_id, req.position),
    )

    # Move card
    conn.execute(
        "UPDATE cards SET column_id = ?, position = ? WHERE id = ?",
        (req.column_id, req.position, card_id),
    )

    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.delete("/api/cards/{card_id}")
def delete_card(card_id: int, user_id: int = Depends(get_current_user)):
    board = get_user_board(user_id)
    conn = get_db()
    card = conn.execute(
        "SELECT c.id, c.column_id, c.position FROM cards c JOIN columns col ON c.column_id = col.id WHERE c.id = ? AND col.board_id = ?",
        (card_id, board["id"]),
    ).fetchone()
    if not card:
        conn.close()
        raise HTTPException(status_code=404, detail="Card not found")

    conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))
    conn.execute(
        "UPDATE cards SET position = position - 1 WHERE column_id = ? AND position > ?",
        (card["column_id"], card["position"]),
    )
    conn.commit()
    conn.close()
    return {"status": "ok"}


# --- AI Chat ---

class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]


def build_board_json(user_id: int) -> str:
    board = get_user_board(user_id)
    conn = get_db()
    columns = conn.execute(
        "SELECT id, title, position FROM columns WHERE board_id = ? ORDER BY position",
        (board["id"],),
    ).fetchall()
    result = []
    for col in columns:
        cards = conn.execute(
            "SELECT id, title, details, position FROM cards WHERE column_id = ? ORDER BY position",
            (col["id"],),
        ).fetchall()
        result.append({
            "column_id": col["id"],
            "title": col["title"],
            "cards": [{"card_id": c["id"], "title": c["title"], "details": c["details"]} for c in cards],
        })
    conn.close()
    return json.dumps(result)


SYSTEM_PROMPT = """You are an AI assistant for a Kanban board app. The user's current board state is provided below as JSON.

You can help the user by answering questions and optionally making changes to the board.

CURRENT BOARD:
{board_json}

You MUST respond with valid JSON matching this exact schema:
{{
  "response": "Your message to the user",
  "actions": [
    {{
      "type": "create_card",
      "column_id": <int>,
      "title": "<string>",
      "details": "<string>"
    }},
    {{
      "type": "move_card",
      "card_id": <int>,
      "column_id": <int>,
      "position": <int>
    }},
    {{
      "type": "update_card",
      "card_id": <int>,
      "title": "<string or null>",
      "details": "<string or null>"
    }},
    {{
      "type": "delete_card",
      "card_id": <int>
    }},
    {{
      "type": "rename_column",
      "column_id": <int>,
      "title": "<string>"
    }}
  ]
}}

The "actions" array can be empty if no board changes are needed. Only include actions when the user asks you to modify the board. Respond with ONLY the JSON object, no markdown fences or other text."""


def apply_actions(actions: list[dict], board_id: int, conn):
    for action in actions:
        t = action.get("type")
        if t == "create_card":
            col_id = action["column_id"]
            max_pos = conn.execute(
                "SELECT COALESCE(MAX(position), -1) as mp FROM cards WHERE column_id = ?", (col_id,)
            ).fetchone()["mp"]
            conn.execute(
                "INSERT INTO cards (column_id, title, details, position) VALUES (?, ?, ?, ?)",
                (col_id, action["title"], action.get("details", ""), max_pos + 1),
            )
        elif t == "move_card":
            card = conn.execute("SELECT column_id, position FROM cards WHERE id = ?", (action["card_id"],)).fetchone()
            if card:
                conn.execute(
                    "UPDATE cards SET position = position - 1 WHERE column_id = ? AND position > ?",
                    (card["column_id"], card["position"]),
                )
                conn.execute(
                    "UPDATE cards SET position = position + 1 WHERE column_id = ? AND position >= ?",
                    (action["column_id"], action["position"]),
                )
                conn.execute(
                    "UPDATE cards SET column_id = ?, position = ? WHERE id = ?",
                    (action["column_id"], action["position"], action["card_id"]),
                )
        elif t == "update_card":
            updates = {}
            if action.get("title"):
                updates["title"] = action["title"]
            if action.get("details"):
                updates["details"] = action["details"]
            if updates:
                set_clause = ", ".join(f"{k} = ?" for k in updates)
                conn.execute(f"UPDATE cards SET {set_clause} WHERE id = ?", (*updates.values(), action["card_id"]))
        elif t == "delete_card":
            card = conn.execute("SELECT column_id, position FROM cards WHERE id = ?", (action["card_id"],)).fetchone()
            if card:
                conn.execute("DELETE FROM cards WHERE id = ?", (action["card_id"],))
                conn.execute(
                    "UPDATE cards SET position = position - 1 WHERE column_id = ? AND position > ?",
                    (card["column_id"], card["position"]),
                )
        elif t == "rename_column":
            conn.execute("UPDATE columns SET title = ? WHERE id = ?", (action["title"], action["column_id"]))
    conn.commit()


@app.post("/api/chat")
async def chat(req: ChatRequest, user_id: int = Depends(get_current_user)):
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENROUTER_API_KEY not set")

    board_json = build_board_json(user_id)
    system_msg = SYSTEM_PROMPT.format(board_json=board_json)

    messages = [{"role": "system", "content": system_msg}]
    for m in req.messages:
        messages.append({"role": m.role, "content": m.content})

    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={"model": AI_MODEL, "messages": messages},
            timeout=60.0,
        )

    data = response.json()
    raw = data.get("choices", [{}])[0].get("message", {}).get("content", "")

    # Parse structured output
    try:
        # Strip markdown fences if present
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        return {"response": raw, "actions": [], "board_changed": False}

    ai_response = parsed.get("response", raw)
    actions = parsed.get("actions", [])

    board_changed = False
    if actions:
        board = get_user_board(user_id)
        conn = get_db()
        apply_actions(actions, board["id"], conn)
        conn.close()
        board_changed = True

    return {"response": ai_response, "actions": actions, "board_changed": board_changed}


# --- Health / Test ---

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/hello")
async def hello():
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return {"error": "OPENROUTER_API_KEY not set"}

    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "openai/gpt-4o-mini",
                "messages": [{"role": "user", "content": "Reply with just: hello world"}],
            },
            timeout=30.0,
        )

    data = response.json()
    reply = data.get("choices", [{}])[0].get("message", {}).get("content", "")
    return {"reply": reply}


# Static files must be last
app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent / "static", html=True), name="static")
