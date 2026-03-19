const getToken = () => sessionStorage.getItem("token") || "";

const headers = () => ({
  "Content-Type": "application/json",
  Authorization: `Bearer ${getToken()}`,
});

export type ApiCard = {
  id: number;
  title: string;
  details: string;
  position: number;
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

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type ChatResponse = {
  response: string;
  actions: unknown[];
  board_changed: boolean;
};

export async function fetchBoard(): Promise<ApiBoard> {
  const res = await fetch("/api/board", { headers: headers() });
  if (!res.ok) throw new Error("Failed to fetch board");
  return res.json();
}

export async function renameColumn(columnId: number, title: string): Promise<void> {
  await fetch(`/api/columns/${columnId}`, {
    method: "PUT",
    headers: headers(),
    body: JSON.stringify({ title }),
  });
}

export async function createCard(columnId: number, title: string, details: string): Promise<ApiCard> {
  const res = await fetch(`/api/columns/${columnId}/cards`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ title, details }),
  });
  return res.json();
}

export async function updateCard(cardId: number, data: { title?: string; details?: string }): Promise<void> {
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

export async function sendChat(messages: ChatMessage[]): Promise<ChatResponse> {
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ messages }),
  });
  if (!res.ok) throw new Error("Chat failed");
  return res.json();
}
