"""Comprehensive tests for the PM backend API."""
import os
import tempfile
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

# Point DB to a temp file before importing app
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["PM_TEST_DB"] = _tmp.name

import db as db_module
db_module.DB_PATH = Path(_tmp.name)

from main import app, sessions

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    """Reset database and sessions before each test."""
    sessions.clear()
    if Path(_tmp.name).exists():
        Path(_tmp.name).unlink()
    db_module.DB_PATH = Path(_tmp.name)
    db_module.init_db()
    yield


def _login(username="user", password="password") -> str:
    res = client.post("/api/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# --- Health ---

class TestHealth:
    def test_health(self):
        res = client.get("/api/health")
        assert res.status_code == 200
        assert res.json() == {"status": "ok"}


# --- Auth ---

class TestAuth:
    def test_login_success(self):
        token = _login()
        assert len(token) == 64

    def test_login_wrong_password(self):
        res = client.post("/api/login", json={"username": "user", "password": "wrong"})
        assert res.status_code == 401

    def test_login_nonexistent_user(self):
        res = client.post("/api/login", json={"username": "nobody", "password": "x"})
        assert res.status_code == 401

    def test_logout(self):
        token = _login()
        res = client.post("/api/logout", headers=_auth(token))
        assert res.status_code == 200
        # Token should be invalidated
        res2 = client.get("/api/board", headers=_auth(token))
        assert res2.status_code == 401

    def test_logout_invalid_token(self):
        res = client.post("/api/logout", headers=_auth("badtoken"))
        assert res.status_code == 401


# --- Registration ---

class TestRegistration:
    def test_register_success(self):
        res = client.post("/api/register", json={
            "username": "newuser", "password": "pass123", "display_name": "New User"
        })
        assert res.status_code == 200
        data = res.json()
        assert "token" in data
        assert "user_id" in data

    def test_register_auto_login(self):
        res = client.post("/api/register", json={"username": "auto", "password": "pass"})
        token = res.json()["token"]
        # Should be able to access boards immediately
        res2 = client.get("/api/boards", headers=_auth(token))
        assert res2.status_code == 200
        assert len(res2.json()) == 1

    def test_register_duplicate_username(self):
        res = client.post("/api/register", json={"username": "user", "password": "anything"})
        assert res.status_code == 409

    def test_register_short_username(self):
        res = client.post("/api/register", json={"username": "a", "password": "pass"})
        assert res.status_code == 400

    def test_register_short_password(self):
        res = client.post("/api/register", json={"username": "ok", "password": "ab"})
        assert res.status_code == 400

    def test_register_creates_default_board(self):
        res = client.post("/api/register", json={"username": "fresh", "password": "pass"})
        token = res.json()["token"]
        boards = client.get("/api/boards", headers=_auth(token)).json()
        assert len(boards) == 1
        assert boards[0]["name"] == "My Board"
        assert boards[0]["column_count"] == 5


# --- User Profile ---

class TestUserProfile:
    def test_get_me(self):
        token = _login()
        res = client.get("/api/users/me", headers=_auth(token))
        assert res.status_code == 200
        data = res.json()
        assert data["username"] == "user"
        assert data["display_name"] == "Demo User"

    def test_get_me_unauthorized(self):
        res = client.get("/api/users/me", headers=_auth("bad"))
        assert res.status_code == 401


# --- Boards ---

class TestBoards:
    def test_list_boards(self):
        token = _login()
        res = client.get("/api/boards", headers=_auth(token))
        assert res.status_code == 200
        boards = res.json()
        assert len(boards) == 1
        assert boards[0]["name"] == "My Board"
        assert boards[0]["column_count"] == 5

    def test_create_board(self):
        token = _login()
        res = client.post("/api/boards", json={"name": "Sprint 2"}, headers=_auth(token))
        assert res.status_code == 200
        assert res.json()["name"] == "Sprint 2"
        boards = client.get("/api/boards", headers=_auth(token)).json()
        assert len(boards) == 2

    def test_update_board(self):
        token = _login()
        boards = client.get("/api/boards", headers=_auth(token)).json()
        bid = boards[0]["id"]
        res = client.put(f"/api/boards/{bid}", json={"name": "Renamed"}, headers=_auth(token))
        assert res.status_code == 200
        boards2 = client.get("/api/boards", headers=_auth(token)).json()
        assert boards2[0]["name"] == "Renamed"

    def test_delete_board(self):
        token = _login()
        # Create second board first
        client.post("/api/boards", json={"name": "Temp"}, headers=_auth(token))
        boards = client.get("/api/boards", headers=_auth(token)).json()
        assert len(boards) == 2
        res = client.delete(f"/api/boards/{boards[1]['id']}", headers=_auth(token))
        assert res.status_code == 200
        boards2 = client.get("/api/boards", headers=_auth(token)).json()
        assert len(boards2) == 1

    def test_cannot_delete_only_board(self):
        token = _login()
        boards = client.get("/api/boards", headers=_auth(token)).json()
        res = client.delete(f"/api/boards/{boards[0]['id']}", headers=_auth(token))
        assert res.status_code == 400

    def test_delete_board_not_found(self):
        token = _login()
        # Create a second board so the "only board" check passes
        client.post("/api/boards", json={"name": "Extra"}, headers=_auth(token))
        res = client.delete("/api/boards/9999", headers=_auth(token))
        assert res.status_code == 404

    def test_get_specific_board(self):
        token = _login()
        client.post("/api/boards", json={"name": "Board 2"}, headers=_auth(token))
        boards = client.get("/api/boards", headers=_auth(token)).json()
        res = client.get(f"/api/board?board_id={boards[1]['id']}", headers=_auth(token))
        assert res.status_code == 200
        assert res.json()["name"] == "Board 2"


# --- Board Data ---

class TestBoardData:
    def test_get_board(self):
        token = _login()
        res = client.get("/api/board", headers=_auth(token))
        assert res.status_code == 200
        data = res.json()
        assert len(data["columns"]) == 5
        assert data["columns"][0]["title"] == "Backlog"

    def test_get_board_unauthorized(self):
        res = client.get("/api/board", headers=_auth("bad"))
        assert res.status_code == 401


# --- Columns ---

class TestColumns:
    def test_rename_column(self):
        token = _login()
        board = client.get("/api/board", headers=_auth(token)).json()
        col_id = board["columns"][0]["id"]
        res = client.put(f"/api/columns/{col_id}", json={"title": "Todo"}, headers=_auth(token))
        assert res.status_code == 200
        board2 = client.get("/api/board", headers=_auth(token)).json()
        assert board2["columns"][0]["title"] == "Todo"

    def test_rename_column_not_found(self):
        token = _login()
        res = client.put("/api/columns/9999", json={"title": "X"}, headers=_auth(token))
        assert res.status_code == 404


# --- Cards ---

class TestCards:
    def test_create_card(self):
        token = _login()
        board = client.get("/api/board", headers=_auth(token)).json()
        col_id = board["columns"][0]["id"]
        res = client.post(f"/api/columns/{col_id}/cards", json={
            "title": "Test Card", "details": "Some details"
        }, headers=_auth(token))
        assert res.status_code == 200
        card = res.json()
        assert card["title"] == "Test Card"
        assert card["details"] == "Some details"
        assert card["position"] == 0

    def test_create_card_with_icon_and_priority(self):
        token = _login()
        board = client.get("/api/board", headers=_auth(token)).json()
        col_id = board["columns"][0]["id"]
        res = client.post(f"/api/columns/{col_id}/cards", json={
            "title": "Urgent Bug", "icon": "bug", "priority": "P0", "due_date": "2026-04-01"
        }, headers=_auth(token))
        assert res.status_code == 200
        card = res.json()
        assert card["icon"] == "bug"
        assert card["priority"] == "P0"
        assert card["due_date"] == "2026-04-01"

    def test_create_card_with_labels(self):
        token = _login()
        board = client.get("/api/board", headers=_auth(token)).json()
        col_id = board["columns"][0]["id"]
        labels = client.get(f"/api/boards/{board['id']}/labels", headers=_auth(token)).json()
        label_ids = [labels[0]["id"]]
        res = client.post(f"/api/columns/{col_id}/cards", json={
            "title": "Labeled Card", "label_ids": label_ids
        }, headers=_auth(token))
        assert res.status_code == 200
        card = res.json()
        assert len(card["labels"]) == 1
        assert card["labels"][0]["name"] == labels[0]["name"]

    def test_update_card(self):
        token = _login()
        board = client.get("/api/board", headers=_auth(token)).json()
        col_id = board["columns"][0]["id"]
        card = client.post(f"/api/columns/{col_id}/cards", json={"title": "Original"}, headers=_auth(token)).json()
        res = client.put(f"/api/cards/{card['id']}", json={
            "title": "Updated", "icon": "star", "priority": "P2"
        }, headers=_auth(token))
        assert res.status_code == 200

        board2 = client.get("/api/board", headers=_auth(token)).json()
        updated = board2["columns"][0]["cards"][0]
        assert updated["title"] == "Updated"
        assert updated["icon"] == "star"
        assert updated["priority"] == "P2"

    def test_update_card_labels(self):
        token = _login()
        board = client.get("/api/board", headers=_auth(token)).json()
        col_id = board["columns"][0]["id"]
        labels = client.get(f"/api/boards/{board['id']}/labels", headers=_auth(token)).json()
        card = client.post(f"/api/columns/{col_id}/cards", json={
            "title": "Card", "label_ids": [labels[0]["id"]]
        }, headers=_auth(token)).json()

        # Change labels
        res = client.put(f"/api/cards/{card['id']}", json={
            "label_ids": [labels[1]["id"], labels[2]["id"]]
        }, headers=_auth(token))
        assert res.status_code == 200

        board2 = client.get("/api/board", headers=_auth(token)).json()
        updated = board2["columns"][0]["cards"][0]
        assert len(updated["labels"]) == 2

    def test_delete_card(self):
        token = _login()
        board = client.get("/api/board", headers=_auth(token)).json()
        col_id = board["columns"][0]["id"]
        card = client.post(f"/api/columns/{col_id}/cards", json={"title": "Delete Me"}, headers=_auth(token)).json()
        res = client.delete(f"/api/cards/{card['id']}", headers=_auth(token))
        assert res.status_code == 200

        board2 = client.get("/api/board", headers=_auth(token)).json()
        assert len(board2["columns"][0]["cards"]) == 0

    def test_move_card(self):
        token = _login()
        board = client.get("/api/board", headers=_auth(token)).json()
        col0 = board["columns"][0]["id"]
        col1 = board["columns"][1]["id"]
        card = client.post(f"/api/columns/{col0}/cards", json={"title": "Mover"}, headers=_auth(token)).json()

        res = client.put(f"/api/cards/{card['id']}/move", json={
            "column_id": col1, "position": 0
        }, headers=_auth(token))
        assert res.status_code == 200

        board2 = client.get("/api/board", headers=_auth(token)).json()
        assert len(board2["columns"][0]["cards"]) == 0
        assert board2["columns"][1]["cards"][0]["title"] == "Mover"

    def test_move_card_not_found(self):
        token = _login()
        res = client.put("/api/cards/9999/move", json={"column_id": 1, "position": 0}, headers=_auth(token))
        assert res.status_code == 404

    def test_create_card_column_not_found(self):
        token = _login()
        res = client.post("/api/columns/9999/cards", json={"title": "X"}, headers=_auth(token))
        assert res.status_code == 404

    def test_card_positions_maintained(self):
        token = _login()
        board = client.get("/api/board", headers=_auth(token)).json()
        col_id = board["columns"][0]["id"]
        # Create 3 cards
        for i in range(3):
            client.post(f"/api/columns/{col_id}/cards", json={"title": f"Card {i}"}, headers=_auth(token))
        board2 = client.get("/api/board", headers=_auth(token)).json()
        cards = board2["columns"][0]["cards"]
        assert [c["position"] for c in cards] == [0, 1, 2]

        # Delete middle card
        client.delete(f"/api/cards/{cards[1]['id']}", headers=_auth(token))
        board3 = client.get("/api/board", headers=_auth(token)).json()
        cards2 = board3["columns"][0]["cards"]
        assert [c["position"] for c in cards2] == [0, 1]


# --- Labels ---

class TestLabels:
    def test_list_default_labels(self):
        token = _login()
        boards = client.get("/api/boards", headers=_auth(token)).json()
        res = client.get(f"/api/boards/{boards[0]['id']}/labels", headers=_auth(token))
        assert res.status_code == 200
        labels = res.json()
        assert len(labels) == 6
        assert labels[0]["name"] == "Bug"

    def test_create_label(self):
        token = _login()
        boards = client.get("/api/boards", headers=_auth(token)).json()
        res = client.post(f"/api/boards/{boards[0]['id']}/labels", json={
            "name": "Urgent", "color": "#ff0000"
        }, headers=_auth(token))
        assert res.status_code == 200
        assert res.json()["name"] == "Urgent"

    def test_update_label(self):
        token = _login()
        boards = client.get("/api/boards", headers=_auth(token)).json()
        labels = client.get(f"/api/boards/{boards[0]['id']}/labels", headers=_auth(token)).json()
        res = client.put(f"/api/labels/{labels[0]['id']}", json={
            "name": "Critical Bug", "color": "#cc0000"
        }, headers=_auth(token))
        assert res.status_code == 200

    def test_delete_label(self):
        token = _login()
        boards = client.get("/api/boards", headers=_auth(token)).json()
        labels = client.get(f"/api/boards/{boards[0]['id']}/labels", headers=_auth(token)).json()
        res = client.delete(f"/api/labels/{labels[0]['id']}", headers=_auth(token))
        assert res.status_code == 200
        labels2 = client.get(f"/api/boards/{boards[0]['id']}/labels", headers=_auth(token)).json()
        assert len(labels2) == 5


# --- Icons ---

class TestIcons:
    def test_list_icons(self):
        res = client.get("/api/icons")
        assert res.status_code == 200
        icons = res.json()
        assert "bug" in icons
        assert "star" in icons
        assert len(icons) == 20


# --- Multi-user isolation ---

class TestMultiUser:
    def test_users_see_own_boards(self):
        token1 = _login()
        client.post("/api/register", json={"username": "user2", "password": "pass2"})
        token2 = _login("user2", "pass2")

        boards1 = client.get("/api/boards", headers=_auth(token1)).json()
        boards2 = client.get("/api/boards", headers=_auth(token2)).json()
        assert boards1[0]["id"] != boards2[0]["id"]

    def test_user_cannot_access_other_board(self):
        token1 = _login()
        client.post("/api/register", json={"username": "other", "password": "pass"})
        token2 = _login("other", "pass")

        boards1 = client.get("/api/boards", headers=_auth(token1)).json()
        res = client.get(f"/api/board?board_id={boards1[0]['id']}", headers=_auth(token2))
        assert res.status_code == 404
