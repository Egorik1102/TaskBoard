"""Точка входа в приложение TaskBoard."""

import sys

from PySide6.QtWidgets import QApplication

import db
from utils import ensure_dirs
from ui.main_window import MainWindow


def main():
    ensure_dirs()
    db.init_db()

    # автоочистка выполненных задач старше 7 дней при старте
    conn = db.connect()
    try:
        db.cleanup_old_done(conn, days=7)
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("TaskBoard")
    win = MainWindow(conn)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
