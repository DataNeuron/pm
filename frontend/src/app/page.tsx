"use client";

import { useAuth } from "@/lib/auth";
import { KanbanBoard } from "@/components/KanbanBoard";
import { LoginForm } from "@/components/LoginForm";

export default function Home() {
  const { token } = useAuth();

  if (!token) return <LoginForm />;
  return <KanbanBoard />;
}
