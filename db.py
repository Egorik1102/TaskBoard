"""Слой работы с базой SQLite: схема, категории, задачи, подзадачи, автоочистка."""

import sqlite3
from datetime import datetime, timedelta

from utils import DB_PATH, now_iso, delete_attachment


SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL CHECK(status IN ('todo','in_progress','done')),
    deadline TEXT,
    attachment_path TEXT,
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS subtasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_tasks_category_status
    ON tasks(category_id, status);
"""


def connect() -> sqlite3.Connection:
    """Открыть соединение с включёнными внешними ключами."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Создать схему и наполнить дефолтные категории при первом запуске."""
    conn = connect()
    try:
        with conn:
            conn.executescript(SCHEMA)
            cur = conn.execute("SELECT COUNT(*) AS c FROM categories")
            if cur.fetchone()["c"] == 0:
                for name in ("Домашка", "Проект", "Личное"):
                    conn.execute(
                        "INSERT INTO categories(name) VALUES (?)", (name,)
                    )
    finally:
        conn.close()


# ---------------------------- Категории ----------------------------

def list_categories(conn):
    return conn.execute("SELECT * FROM categories ORDER BY id").fetchall()


def add_category(conn, name: str) -> None:
    with conn:
        conn.execute("INSERT INTO categories(name) VALUES (?)", (name,))


def rename_category(conn, category_id: int, new_name: str) -> None:
    with conn:
        conn.execute(
            "UPDATE categories SET name=? WHERE id=?", (new_name, category_id)
        )


def delete_category(conn, category_id: int) -> None:
    """Удалить категорию вместе с задачами и их вложениями."""
    rows = conn.execute(
        "SELECT attachment_path FROM tasks WHERE category_id=?",
        (category_id,),
    ).fetchall()
    for r in rows:
        delete_attachment(r["attachment_path"])
    with conn:
        conn.execute("DELETE FROM categories WHERE id=?", (category_id,))


# ---------------------------- Задачи ----------------------------

def list_tasks(conn, category_id: int, status: str):
    return conn.execute(
        """SELECT * FROM tasks
           WHERE category_id=? AND status=?
           ORDER BY (deadline IS NULL), deadline ASC, id DESC""",
        (category_id, status),
    ).fetchall()


def get_task(conn, task_id: int):
    return conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()


def add_task(conn, category_id, title, description, deadline, attachment_path) -> int:
    with conn:
        cur = conn.execute(
            """INSERT INTO tasks(category_id, title, description, status, deadline,
                                  attachment_path, created_at)
               VALUES (?, ?, ?, 'todo', ?, ?, ?)""",
            (category_id, title, description, deadline, attachment_path, now_iso()),
        )
        return cur.lastrowid


def _resolve_completed_at(conn, task_id: int, new_status: str) -> "str | None":
    """Если задача переводится в done — ставим текущее время,
    но если она уже была done с заполненной датой — оставляем старую."""
    if new_status != "done":
        return None
    row = conn.execute(
        "SELECT status, completed_at FROM tasks WHERE id=?", (task_id,)
    ).fetchone()
    if row and row["status"] == "done" and row["completed_at"]:
        return row["completed_at"]
    return now_iso()


def update_task(conn, task_id, title, description, deadline, attachment_path, status) -> None:
    """Обновить поля задачи. Удаляет «старое» вложение, если оно было заменено/снято."""
    old_row = conn.execute(
        "SELECT attachment_path FROM tasks WHERE id=?", (task_id,)
    ).fetchone()
    old_attachment = old_row["attachment_path"] if old_row else None

    # если вложение изменилось или стало None — почистить старый файл
    if old_attachment and old_attachment != attachment_path:
        delete_attachment(old_attachment)

    completed_at = _resolve_completed_at(conn, task_id, status)
    with conn:
        conn.execute(
            """UPDATE tasks
               SET title=?, description=?, deadline=?, attachment_path=?,
                   status=?, completed_at=?
               WHERE id=?""",
            (title, description, deadline, attachment_path, status,
             completed_at, task_id),
        )


def set_task_status(conn, task_id: int, new_status: str) -> None:
    completed_at = _resolve_completed_at(conn, task_id, new_status)
    with conn:
        conn.execute(
            "UPDATE tasks SET status=?, completed_at=? WHERE id=?",
            (new_status, completed_at, task_id),
        )


def delete_task(conn, task_id: int) -> None:
    row = conn.execute(
        "SELECT attachment_path FROM tasks WHERE id=?", (task_id,)
    ).fetchone()
    if row and row["attachment_path"]:
        delete_attachment(row["attachment_path"])
    with conn:
        conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))


def cleanup_old_done(conn, days: int = 7) -> int:
    """Удалить выполненные задачи старше `days` дней. Возвращает количество удалённых."""
    cutoff = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    rows = conn.execute(
        "SELECT id, attachment_path FROM tasks WHERE status='done' AND completed_at < ?",
        (cutoff,),
    ).fetchall()
    for r in rows:
        delete_attachment(r["attachment_path"])
        with conn:
            conn.execute("DELETE FROM tasks WHERE id=?", (r["id"],))
    return len(rows)


# ---------------------------- Подзадачи ----------------------------

def list_subtasks(conn, task_id):
    return conn.execute(
        "SELECT * FROM subtasks WHERE task_id=? ORDER BY id", (task_id,)
    ).fetchall()


def add_subtask(conn, task_id, title) -> None:
    with conn:
        conn.execute(
            "INSERT INTO subtasks(task_id, title, done) VALUES (?, ?, 0)",
            (task_id, title),
        )


def toggle_subtask(conn, subtask_id, done: bool) -> None:
    with conn:
        conn.execute(
            "UPDATE subtasks SET done=? WHERE id=?", (1 if done else 0, subtask_id)
        )


def delete_subtask(conn, subtask_id) -> None:
    with conn:
        conn.execute("DELETE FROM subtasks WHERE id=?", (subtask_id,))
