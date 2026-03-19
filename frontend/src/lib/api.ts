const getToken = () => sessionStorage.getItem("token") || "";

const headers = () => ({
  "Content-Type": "application/json",
  Authorization: `Bearer ${getToken()}`,
});

// --- Types ---

export type CardLabel = {
  id: number;
  name: string;
  color: string;
};

export type ApiCard = {
  id: number;
  title: string;
  details: string;
  position: number;
  icon: string;
  priority: string;
  due_date: string;
  labels: CardLabel[];
};

export type ApiColumn = {
  id: number;
  title: string;
  position: number;
  cards: ApiCard[];
};

export type ApiBoard = {
  id: number;
  name: string;
  columns: ApiColumn[];
};

export type BoardSummary = {
  id: number;
  name: string;
  created_at: string;
  card_count: number;
  column_count: number;
};

export type UserProfile = {
  id: number;
  username: string;
  display_name: string;
  created_at: string;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type ChatResponse = {
  response: string;
  actions: unknown[];
  board_changed: boolean;
};

// --- Auth ---

export async function apiLogin(username: string, password: string): Promise<{ token: string } | { error: string }> {
  const res = await fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const data = await res.json();
    return { error: data.detail || "Login failed" };
  }
  return res.json();
}

export async function apiRegister(username: string, password: string, displayName: string): Promise<{ token: string; user_id: number } | { error: string }> {
  const res = await fetch("/api/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password, display_name: displayName }),
  });
  if (!res.ok) {
    const data = await res.json();
    return { error: data.detail || "Registration failed" };
  }
  return res.json();
}

// --- User ---

export async function fetchUserProfile(): Promise<UserProfile> {
  const res = await fetch("/api/users/me", { headers: headers() });
  if (!res.ok) throw new Error("Failed to fetch profile");
  return res.json();
}

// --- Boards ---

export async function fetchBoards(): Promise<BoardSummary[]> {
  const res = await fetch("/api/boards", { headers: headers() });
  if (!res.ok) throw new Error("Failed to fetch boards");
  return res.json();
}

export async function createBoard(name: string): Promise<{ id: number; name: string }> {
  const res = await fetch("/api/boards", {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ name }),
  });
  if (!res.ok) throw new Error("Failed to create board");
  return res.json();
}

export async function updateBoard(boardId: number, name: string): Promise<void> {
  await fetch(`/api/boards/${boardId}`, {
    method: "PUT",
    headers: headers(),
    body: JSON.stringify({ name }),
  });
}

export async function deleteBoard(boardId: number): Promise<void> {
  const res = await fetch(`/api/boards/${boardId}`, {
    method: "DELETE",
    headers: headers(),
  });
  if (!res.ok) {
    const data = await res.json();
    throw new Error(data.detail || "Failed to delete board");
  }
}

// --- Board Data ---

export async function fetchBoard(boardId?: number): Promise<ApiBoard> {
  const url = boardId ? `/api/board?board_id=${boardId}` : "/api/board";
  const res = await fetch(url, { headers: headers() });
  if (!res.ok) throw new Error("Failed to fetch board");
  return res.json();
}

// --- Labels ---

export async function fetchLabels(boardId: number): Promise<CardLabel[]> {
  const res = await fetch(`/api/boards/${boardId}/labels`, { headers: headers() });
  if (!res.ok) throw new Error("Failed to fetch labels");
  return res.json();
}

export async function createLabel(boardId: number, name: string, color: string): Promise<CardLabel> {
  const res = await fetch(`/api/boards/${boardId}/labels`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ name, color }),
  });
  if (!res.ok) throw new Error("Failed to create label");
  return res.json();
}

export async function deleteLabel(labelId: number): Promise<void> {
  await fetch(`/api/labels/${labelId}`, { method: "DELETE", headers: headers() });
}

// --- Columns ---

export async function renameColumn(columnId: number, title: string): Promise<void> {
  await fetch(`/api/columns/${columnId}`, {
    method: "PUT",
    headers: headers(),
    body: JSON.stringify({ title }),
  });
}

// --- Cards ---

export async function createCard(
  columnId: number,
  title: string,
  details: string,
  opts: { icon?: string; priority?: string; due_date?: string; label_ids?: number[] } = {},
): Promise<ApiCard> {
  const res = await fetch(`/api/columns/${columnId}/cards`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ title, details, ...opts }),
  });
  return res.json();
}

export async function updateCard(
  cardId: number,
  data: { title?: string; details?: string; icon?: string; priority?: string; due_date?: string; label_ids?: number[] },
): Promise<void> {
  await fetch(`/api/cards/${cardId}`, {
    method: "PUT",
    headers: headers(),
    body: JSON.stringify(data),
  });
}

export async function moveCard(cardId: number, columnId: number, position: number): Promise<void> {
  await fetch(`/api/cards/${cardId}/move`, {
    method: "PUT",
    headers: headers(),
    body: JSON.stringify({ column_id: columnId, position }),
  });
}

export async function deleteCard(cardId: number): Promise<void> {
  await fetch(`/api/cards/${cardId}`, {
    method: "DELETE",
    headers: headers(),
  });
}

// --- Icons ---

export async function fetchIcons(): Promise<string[]> {
  const res = await fetch("/api/icons");
  if (!res.ok) throw new Error("Failed to fetch icons");
  return res.json();
}

// --- Chat ---

export async function sendChat(messages: ChatMessage[], boardId?: number): Promise<ChatResponse> {
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ messages, board_id: boardId }),
  });
  if (!res.ok) throw new Error("Chat failed");
  return res.json();
}
