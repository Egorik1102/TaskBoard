"""Утилиты приложения: пути, работа с файлами, датами."""

import os
import sys
import shutil
import uuid
from datetime import datetime


APP_DIR = os.path.dirname(os.path.abspath(__file__))
ATTACHMENTS_DIR = os.path.join(APP_DIR, "attachments")
DB_PATH = os.path.join(APP_DIR, "taskboard.db")


def ensure_dirs() -> None:
    """Создать служебные папки, если их ещё нет."""
    os.makedirs(ATTACHMENTS_DIR, exist_ok=True)


def open_file(path: str) -> bool:
    """Открыть файл системным просмотрщиком. Возвращает True при успехе."""
    if not path or not os.path.exists(path):
        return False
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            import subprocess
            subprocess.run(["open", path], check=False)
        else:
            import subprocess
            subprocess.run(["xdg-open", path], check=False)
        return True
    except Exception:
        return False


def copy_attachment(src_path: str) -> str:
    """Копирует файл в attachments/ и возвращает новый путь."""
    ensure_dirs()
    base = os.path.basename(src_path)
    dst = os.path.join(ATTACHMENTS_DIR, f"{uuid.uuid4().hex}_{base}")
    shutil.copy2(src_path, dst)
    return dst


def delete_attachment(path: str) -> None:
    """Безопасно удалить файл вложения, если он существует."""
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


def now_iso() -> str:
    """Текущее время в ISO-формате с точностью до секунд."""
    return datetime.now().isoformat(timespec="seconds")


def parse_iso(s: "str | None") -> "datetime | None":
    """Распарсить ISO-строку; при ошибке вернуть None."""
    if not s:
        return None
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None
