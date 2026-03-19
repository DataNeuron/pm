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

from db import get_db, hash_password, generate_salt, init_db, _create_default_board, DEFAULT_COLUMNS, CARD_ICONS

AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-oss-120b")

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

app = FastAPI()
security = HTTPBearer()

# session token -> user_id
sessions: dict[str, int] = {}


# --- Models ---

class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    display_name: str = ""


class CardCreate(BaseModel):
    title: str
    details: str = ""
    icon: str = ""
    priority: str = ""
    due_date: str = ""
    label_ids: list[int] = []


class CardUpdate(BaseModel):
    title: str | None = None
    details: str | None = None
    icon: str | None = None
    priority: str | None = None
    due_date: str | None = None
    label_ids: list[int] | None = None


class CardMove(BaseModel):
    column_id: int
    position: int


class ColumnRename(BaseModel):
    title: str


class BoardCreate(BaseModel):
    name: str


class BoardUpdate(BaseModel):
    name: str


class LabelCreate(BaseModel):
    name: str
    color: str = "#888888"


class LabelUpdate(BaseModel):
    name: str | None = None
    color: str | None = None


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    board_id: int | None = None


# --- Dependencies ---

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> int:
    user_id = sessions.get(credentials.credentials)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid session")
    return user_id


def get_user_board(user_id: int, board_id: int | None = None):
    conn = get_db()
    if board_id:
        board = conn.execute(
            "SELECT id, name FROM boards WHERE id = ? AND user_id = ?", (board_id, user_id)
        ).fetchone()
    else:
        board = conn.execute(
            "SELECT id, name FROM boards WHERE user_id = ? ORDER BY id LIMIT 1", (user_id,)
        ).fetchone()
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
        "SELECT id, password_hash, salt FROM users WHERE username = ?",
        (req.username,),
    ).fetchone()
    conn.close()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    expected = hash_password(req.password, user["salt"])
    if expected != user["password_hash"]:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = secrets.token_hex(32)
    sessions[token] = user["id"]
    return {"token": token}


@app.post("/api/register")
def register(req: RegisterRequest):
    if len(req.username) < 2:
        raise HTTPException(status_code=400, detail="Username must be at least 2 characters")
    if len(req.password) < 4:
        raise HTTPException(status_code=400, detail="Password must be at least 4 characters")

    conn = get_db()
    existing = conn.execute("SELECT id FROM users WHERE username = ?", (req.username,)).fetchone()
    if existing:
        conn.close()
        raise HTTPException(status_code=409, detail="Username already taken")

    salt = generate_salt()
    display = req.display_name or req.username
    conn.execute(
        "INSERT INTO users (username, password_hash, salt, display_name) VALUES (?, ?, ?, ?)",
        (req.username, hash_password(req.password, salt), salt, display),
    )
    conn.commit()
    user_id = conn.execute("SELECT id FROM users WHERE username = ?", (req.username,)).fetchone()["id"]
    _create_default_board(conn, user_id)
    conn.close()

    token = secrets.token_hex(32)
    sessions[token] = user_id
    return {"token": token, "user_id": user_id}


@app.post("/api/logout")
def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials.credentials not in sessions:
        raise HTTPException(status_code=401, detail="Invalid session")
    del sessions[credentials.credentials]
    return {"status": "ok"}


# --- User Profile ---

@app.get("/api/users/me")
def get_me(user_id: int = Depends(get_current_user)):
    conn = get_db()
    user = conn.execute(
        "SELECT id, username, display_name, created_at FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    conn.close()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return dict(user)


@app.put("/api/users/me")
def update_me(req: RegisterRequest, user_id: int = Depends(get_current_user)):
    conn = get_db()
    if req.display_name:
        conn.execute("UPDATE users SET display_name = ? WHERE id = ?", (req.display_name, user_id))
    conn.commit()
    conn.close()
    return {"status": "ok"}


# --- Boards ---

@app.get("/api/boards")
def list_boards(user_id: int = Depends(get_current_user)):
    conn = get_db()
    boards = conn.execute(
        "SELECT id, name, created_at FROM boards WHERE user_id = ? ORDER BY id", (user_id,)
    ).fetchall()
    result = []
    for b in boards:
        card_count = conn.execute(
            "SELECT COUNT(*) as cnt FROM cards WHERE column_id IN (SELECT id FROM columns WHERE board_id = ?)",
            (b["id"],),
        ).fetchone()["cnt"]
        col_count = conn.execute(
            "SELECT COUNT(*) as cnt FROM columns WHERE board_id = ?", (b["id"],)
        ).fetchone()["cnt"]
        result.append({
            "id": b["id"],
            "name": b["name"],
            "created_at": b["created_at"],
            "card_count": card_count,
            "column_count": col_count,
        })
    conn.close()
    return result


@app.post("/api/boards")
def create_board(req: BoardCreate, user_id: int = Depends(get_current_user)):
    conn = get_db()
    conn.execute("INSERT INTO boards (user_id, name) VALUES (?, ?)", (user_id, req.name))
    conn.commit()
    board_id = conn.execute(
        "SELECT id FROM boards WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user_id,)
    ).fetchone()["id"]
    for i, title in enumerate(DEFAULT_COLUMNS):
        conn.execute(
            "INSERT INTO columns (board_id, title, position) VALUES (?, ?, ?)",
            (board_id, title, i),
        )
    from db import DEFAULT_LABELS
    for name, color in DEFAULT_LABELS:
        conn.execute(
            "INSERT INTO labels (board_id, name, color) VALUES (?, ?, ?)",
            (board_id, name, color),
        )
    conn.commit()
    conn.close()
    return {"id": board_id, "name": req.name}


@app.put("/api/boards/{board_id}")
def update_board(board_id: int, req: BoardUpdate, user_id: int = Depends(get_current_user)):
    conn = get_db()
    board = conn.execute(
        "SELECT id FROM boards WHERE id = ? AND user_id = ?", (board_id, user_id)
    ).fetchone()
    if not board:
        conn.close()
        raise HTTPException(status_code=404, detail="Board not found")
    conn.execute("UPDATE boards SET name = ? WHERE id = ?", (req.name, board_id))
    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.delete("/api/boards/{board_id}")
def delete_board(board_id: int, user_id: int = Depends(get_current_user)):
    conn = get_db()
    boards = conn.execute("SELECT id FROM boards WHERE user_id = ?", (user_id,)).fetchall()
    if len(boards) <= 1:
        conn.close()
        raise HTTPException(status_code=400, detail="Cannot delete the only board")
    board = conn.execute(
        "SELECT id FROM boards WHERE id = ? AND user_id = ?", (board_id, user_id)
    ).fetchone()
    if not board:
        conn.close()
        raise HTTPException(status_code=404, detail="Board not found")
    conn.execute("DELETE FROM boards WHERE id = ?", (board_id,))
    conn.commit()
    conn.close()
    return {"status": "ok"}


# --- Board Data (single board) ---

def _build_board_response(board_id: int, board_name: str, conn) -> dict:
    columns = conn.execute(
        "SELECT id, title, position FROM columns WHERE board_id = ? ORDER BY position",
        (board_id,),
    ).fetchall()

    result_columns = []
    for col in columns:
        cards = conn.execute(
            "SELECT id, title, details, position, icon, priority, due_date, created_at "
            "FROM cards WHERE column_id = ? ORDER BY position",
            (col["id"],),
        ).fetchall()
        card_list = []
        for c in cards:
            card_dict = dict(c)
            label_rows = conn.execute(
                "SELECT l.id, l.name, l.color FROM labels l "
                "JOIN card_labels cl ON l.id = cl.label_id "
                "WHERE cl.card_id = ?",
                (c["id"],),
            ).fetchall()
            card_dict["labels"] = [dict(lr) for lr in label_rows]
            card_list.append(card_dict)
        result_columns.append({
            "id": col["id"],
            "title": col["title"],
            "position": col["position"],
            "cards": card_list,
        })

    return {"id": board_id, "name": board_name, "columns": result_columns}


@app.get("/api/board")
def get_board(board_id: int | None = None, user_id: int = Depends(get_current_user)):
    board = get_user_board(user_id, board_id)
    conn = get_db()
    result = _build_board_response(board["id"], board["name"], conn)
    conn.close()
    return result


# --- Labels ---

@app.get("/api/boards/{board_id}/labels")
def list_labels(board_id: int, user_id: int = Depends(get_current_user)):
    get_user_board(user_id, board_id)
    conn = get_db()
    labels = conn.execute(
        "SELECT id, name, color FROM labels WHERE board_id = ? ORDER BY id", (board_id,)
    ).fetchall()
    conn.close()
    return [dict(l) for l in labels]


@app.post("/api/boards/{board_id}/labels")
def create_label(board_id: int, req: LabelCreate, user_id: int = Depends(get_current_user)):
    get_user_board(user_id, board_id)
    conn = get_db()
    conn.execute(
        "INSERT INTO labels (board_id, name, color) VALUES (?, ?, ?)",
        (board_id, req.name, req.color),
    )
    conn.commit()
    label_id = conn.execute("SELECT last_insert_rowid() as id").fetchone()["id"]
    conn.close()
    return {"id": label_id, "name": req.name, "color": req.color}


@app.put("/api/labels/{label_id}")
def update_label(label_id: int, req: LabelUpdate, user_id: int = Depends(get_current_user)):
    conn = get_db()
    label = conn.execute("SELECT board_id FROM labels WHERE id = ?", (label_id,)).fetchone()
    if not label:
        conn.close()
        raise HTTPException(status_code=404, detail="Label not found")
    get_user_board(user_id, label["board_id"])
    if req.name is not None:
        conn.execute("UPDATE labels SET name = ? WHERE id = ?", (req.name, label_id))
    if req.color is not None:
        conn.execute("UPDATE labels SET color = ? WHERE id = ?", (req.color, label_id))
    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.delete("/api/labels/{label_id}")
def delete_label(label_id: int, user_id: int = Depends(get_current_user)):
    conn = get_db()
    label = conn.execute("SELECT board_id FROM labels WHERE id = ?", (label_id,)).fetchone()
    if not label:
        conn.close()
        raise HTTPException(status_code=404, detail="Label not found")
    get_user_board(user_id, label["board_id"])
    conn.execute("DELETE FROM labels WHERE id = ?", (label_id,))
    conn.commit()
    conn.close()
    return {"status": "ok"}


# --- Columns ---

@app.put("/api/columns/{column_id}")
def rename_column(column_id: int, req: ColumnRename, user_id: int = Depends(get_current_user)):
    conn = get_db()
    col = conn.execute("SELECT board_id FROM columns WHERE id = ?", (column_id,)).fetchone()
    if not col:
        conn.close()
        raise HTTPException(status_code=404, detail="Column not found")
    get_user_board(user_id, col["board_id"])
    conn.execute("UPDATE columns SET title = ? WHERE id = ?", (req.title, column_id))
    conn.commit()
    conn.close()
    return {"status": "ok"}


# --- Cards ---

@app.post("/api/columns/{column_id}/cards")
def create_card(column_id: int, req: CardCreate, user_id: int = Depends(get_current_user)):
    conn = get_db()
    col = conn.execute("SELECT board_id FROM columns WHERE id = ?", (column_id,)).fetchone()
    if not col:
        conn.close()
        raise HTTPException(status_code=404, detail="Column not found")
    get_user_board(user_id, col["board_id"])

    max_pos = conn.execute(
        "SELECT COALESCE(MAX(position), -1) as mp FROM cards WHERE column_id = ?", (column_id,)
    ).fetchone()["mp"]

    conn.execute(
        "INSERT INTO cards (column_id, title, details, position, icon, priority, due_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (column_id, req.title, req.details, max_pos + 1, req.icon, req.priority, req.due_date),
    )
    conn.commit()
    card_id = conn.execute("SELECT last_insert_rowid() as id").fetchone()["id"]

    for label_id in req.label_ids:
        conn.execute("INSERT OR IGNORE INTO card_labels (card_id, label_id) VALUES (?, ?)", (card_id, label_id))
    conn.commit()

    labels = conn.execute(
        "SELECT l.id, l.name, l.color FROM labels l JOIN card_labels cl ON l.id = cl.label_id WHERE cl.card_id = ?",
        (card_id,),
    ).fetchall()
    conn.close()

    return {
        "id": card_id, "title": req.title, "details": req.details,
        "position": max_pos + 1, "icon": req.icon, "priority": req.priority,
        "due_date": req.due_date, "labels": [dict(l) for l in labels],
    }


@app.put("/api/cards/{card_id}")
def update_card(card_id: int, req: CardUpdate, user_id: int = Depends(get_current_user)):
    conn = get_db()
    card = conn.execute(
        "SELECT c.id, col.board_id FROM cards c JOIN columns col ON c.column_id = col.id WHERE c.id = ?",
        (card_id,),
    ).fetchone()
    if not card:
        conn.close()
        raise HTTPException(status_code=404, detail="Card not found")
    get_user_board(user_id, card["board_id"])

    fields = {"title": req.title, "details": req.details, "icon": req.icon,
              "priority": req.priority, "due_date": req.due_date}
    updates = {k: v for k, v in fields.items() if v is not None}
    if updates:
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(f"UPDATE cards SET {set_clause} WHERE id = ?", (*updates.values(), card_id))

    if req.label_ids is not None:
        conn.execute("DELETE FROM card_labels WHERE card_id = ?", (card_id,))
        for label_id in req.label_ids:
            conn.execute("INSERT OR IGNORE INTO card_labels (card_id, label_id) VALUES (?, ?)", (card_id, label_id))

    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.put("/api/cards/{card_id}/move")
def move_card(card_id: int, req: CardMove, user_id: int = Depends(get_current_user)):
    conn = get_db()
    card = conn.execute(
        "SELECT c.id, c.column_id, c.position, col.board_id FROM cards c JOIN columns col ON c.column_id = col.id WHERE c.id = ?",
        (card_id,),
    ).fetchone()
    if not card:
        conn.close()
        raise HTTPException(status_code=404, detail="Card not found")
    get_user_board(user_id, card["board_id"])

    target_col = conn.execute(
        "SELECT id FROM columns WHERE id = ? AND board_id = ?", (req.column_id, card["board_id"])
    ).fetchone()
    if not target_col:
        conn.close()
        raise HTTPException(status_code=404, detail="Target column not found")

    old_col_id = card["column_id"]
    old_pos = card["position"]

    conn.execute(
        "UPDATE cards SET position = position - 1 WHERE column_id = ? AND position > ?",
        (old_col_id, old_pos),
    )
    conn.execute(
        "UPDATE cards SET position = position + 1 WHERE column_id = ? AND position >= ?",
        (req.column_id, req.position),
    )
    conn.execute(
        "UPDATE cards SET column_id = ?, position = ? WHERE id = ?",
        (req.column_id, req.position, card_id),
    )
    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.delete("/api/cards/{card_id}")
def delete_card(card_id: int, user_id: int = Depends(get_current_user)):
    conn = get_db()
    card = conn.execute(
        "SELECT c.id, c.column_id, c.position, col.board_id FROM cards c JOIN columns col ON c.column_id = col.id WHERE c.id = ?",
        (card_id,),
    ).fetchone()
    if not card:
        conn.close()
        raise HTTPException(status_code=404, detail="Card not found")
    get_user_board(user_id, card["board_id"])

    conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))
    conn.execute(
        "UPDATE cards SET position = position - 1 WHERE column_id = ? AND position > ?",
        (card["column_id"], card["position"]),
    )
    conn.commit()
    conn.close()
    return {"status": "ok"}


# --- Icons ---

@app.get("/api/icons")
def list_icons():
    return CARD_ICONS


# --- AI Chat ---

def build_board_json(user_id: int, board_id: int | None = None) -> str:
    board = get_user_board(user_id, board_id)
    conn = get_db()
    columns = conn.execute(
        "SELECT id, title, position FROM columns WHERE board_id = ? ORDER BY position",
        (board["id"],),
    ).fetchall()
    result = []
    for col in columns:
        cards = conn.execute(
            "SELECT id, title, details, position, icon, priority, due_date FROM cards WHERE column_id = ? ORDER BY position",
            (col["id"],),
        ).fetchall()
        result.append({
            "column_id": col["id"],
            "title": col["title"],
            "cards": [{
                "card_id": c["id"], "title": c["title"], "details": c["details"],
                "icon": c["icon"], "priority": c["priority"], "due_date": c["due_date"],
            } for c in cards],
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
      "details": "<string>",
      "icon": "<string, optional>",
      "priority": "<P0|P1|P2|P3, optional>",
      "due_date": "<YYYY-MM-DD, optional>"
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
      "details": "<string or null>",
      "icon": "<string or null>",
      "priority": "<string or null>",
      "due_date": "<string or null>"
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
                "INSERT INTO cards (column_id, title, details, position, icon, priority, due_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (col_id, action["title"], action.get("details", ""),
                 max_pos + 1, action.get("icon", ""), action.get("priority", ""), action.get("due_date", "")),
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
            for field in ("title", "details", "icon", "priority", "due_date"):
                if action.get(field) is not None:
                    updates[field] = action[field]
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

    board_json = build_board_json(user_id, req.board_id)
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

    try:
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
        board = get_user_board(user_id, req.board_id)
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
