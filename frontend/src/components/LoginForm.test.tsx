import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect } from "vitest";
import { LoginForm } from "@/components/LoginForm";

const mockLogin = vi.fn().mockResolvedValue(null);
const mockRegister = vi.fn().mockResolvedValue(null);

vi.mock("@/lib/auth", () => ({
  useAuth: () => ({
    token: null,
    login: mockLogin,
    register: mockRegister,
    logout: vi.fn(),
  }),
}));

describe("LoginForm", () => {
  it("renders sign in form by default", () => {
    render(<LoginForm />);
    expect(screen.getByRole("heading", { name: /sign in/i })).toBeInTheDocument();
    expect(screen.getByPlaceholderText("Username")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("Password")).toBeInTheDocument();
  });

  it("switches to registration mode", async () => {
    render(<LoginForm />);
    await userEvent.click(screen.getByText("Create one"));
    expect(screen.getByRole("heading", { name: /create account/i })).toBeInTheDocument();
    expect(screen.getByPlaceholderText("Display name")).toBeInTheDocument();
  });

  it("switches back to login mode", async () => {
    render(<LoginForm />);
    await userEvent.click(screen.getByText("Create one"));
    // In register mode, the "Sign in" link is at the bottom
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(screen.queryByPlaceholderText("Display name")).not.toBeInTheDocument();
  });

  it("calls login on submit", async () => {
    render(<LoginForm />);
    await userEvent.type(screen.getByPlaceholderText("Username"), "testuser");
    await userEvent.type(screen.getByPlaceholderText("Password"), "testpass");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(mockLogin).toHaveBeenCalledWith("testuser", "testpass");
  });

  it("calls register on submit in register mode", async () => {
    render(<LoginForm />);
    await userEvent.click(screen.getByText("Create one"));
    await userEvent.type(screen.getByPlaceholderText("Display name"), "Test");
    await userEvent.type(screen.getByPlaceholderText("Username"), "newuser");
    await userEvent.type(screen.getByPlaceholderText("Password"), "pass123");
    await userEvent.click(screen.getByRole("button", { name: /create account/i }));
    expect(mockRegister).toHaveBeenCalledWith("newuser", "pass123", "Test");
  });

  it("shows error message from login", async () => {
    mockLogin.mockResolvedValueOnce("Invalid credentials");
    render(<LoginForm />);
    await userEvent.type(screen.getByPlaceholderText("Username"), "bad");
    await userEvent.type(screen.getByPlaceholderText("Password"), "bad");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByText("Invalid credentials")).toBeInTheDocument();
  });
});
