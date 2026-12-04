"""Вид одной категории: три колонки Kanban + контекстное меню."""

from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget,
    QListWidgetItem, QMessageBox, QMenu,
)

import db
from utils import open_file
from ui.task_dialog import TaskDialog


STATUSES = [
    ("todo", "Не сделано"),
    ("in_progress", "В процессе"),
    ("done", "Выполнено"),
]

RED_OVERDUE = QColor(200, 40, 40)


class CategoryView(QWidget):
    def __init__(self, conn, category, on_back, parent=None):
        super().__init__(parent)
        self.conn = conn
        self.category = category
        self.on_back = on_back

        self.setWindowTitle(f"Категория: {category['name']}")

        root = QVBoxLayout(self)

        # Шапка
        header = QHBoxLayout()
        btn_back = QPushButton("← Назад")
        btn_back.clicked.connect(self.on_back)
        header.addWidget(btn_back)
        title = QLabel(f"<h2>{category['name']}</h2>")
        header.addWidget(title)
        header.addStretch()
        btn_add = QPushButton("+ Новая задача")
        btn_add.clicked.connect(self._add_task)
        header.addWidget(btn_add)
        root.addLayout(header)

        # Колонки по статусам
        cols = QHBoxLayout()
        self.lists: dict[str, QListWidget] = {}
        for status, label in STATUSES:
            col = QVBoxLayout()
            col.addWidget(QLabel(f"<b>{label}</b>"))
            lw = QListWidget()
            lw.setContextMenuPolicy(Qt.CustomContextMenu)
            lw.customContextMenuRequested.connect(
                lambda pos, s=status: self._context_menu(pos, s)
            )
            lw.itemDoubleClicked.connect(
                lambda item, s=status: self._open_task(item, s)
            )
            col.addWidget(lw)
            self.lists[status] = lw
            cols.addLayout(col)
        root.addLayout(cols, 1)

        self.refresh()

    # ----------------- Заполнение -----------------
    def refresh(self):
        for status, _ in STATUSES:
            lw = self.lists[status]
            lw.clear()
            for t in db.list_tasks(self.conn, self.category["id"], status):
                item = QListWidgetItem(self._format_item(t))
                item.setData(Qt.UserRole, t["id"])
                # подсветка просроченных
                if t["deadline"] and status != "done":
                    try:
                        d = date.fromisoformat(t["deadline"])
                        if d < date.today():
                            item.setForeground(RED_OVERDUE)
                    except ValueError:
                        pass
                lw.addItem(item)

    def _format_item(self, t) -> str:
        parts = [t["title"]]
        if t["deadline"]:
            parts.append(f"⏰ {t['deadline']}")
        if t["attachment_path"]:
            parts.append("📎")
        return "  •  ".join(parts)

    # ----------------- Действия -----------------
    def _add_task(self):
        dlg = TaskDialog(self.conn, self.category["id"], parent=self)
        if dlg.exec():
            data = dlg.get_data()
            db.add_task(
                self.conn,
                self.category["id"],
                data["title"],
                data["description"],
                data["deadline"],
                data["attachment_path"],
            )
            self.refresh()

    def _get_task_id(self, item) -> int:
        return item.data(Qt.UserRole)

    def _open_task(self, item, status):
        task_id = self._get_task_id(item)
        task = db.get_task(self.conn, task_id)
        if not task:
            return
        # автооткрытие вложения при двойном клике
        if task["attachment_path"]:
            open_file(task["attachment_path"])

        dlg = TaskDialog(self.conn, self.category["id"], task=task, parent=self)
        if dlg.exec():
            data = dlg.get_data()
            db.update_task(
                self.conn, task_id,
                data["title"], data["description"], data["deadline"],
                data["attachment_path"], data["status"],
            )
            self.refresh()

    def _context_menu(self, pos, status):
        lw = self.lists[status]
        item = lw.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        act_open = menu.addAction("Открыть")
        act_open_att = menu.addAction("Открыть вложение")
        menu.addSeparator()
        act_todo = menu.addAction("→ Не сделано")
        act_prog = menu.addAction("→ В процессе")
        act_done = menu.addAction("→ Выполнено")
        menu.addSeparator()
        act_delete = menu.addAction("Удалить")

        action = menu.exec(lw.mapToGlobal(pos))
        if action is None:
            return
        task_id = self._get_task_id(item)
        task = db.get_task(self.conn, task_id)

        if action == act_open:
            self._open_task(item, status)
        elif action == act_open_att:
            if task and task["attachment_path"]:
                if not open_file(task["attachment_path"]):
                    QMessageBox.warning(self, "Вложение",
                                        "Не удалось открыть файл.")
            else:
                QMessageBox.information(self, "Вложение",
                                        "У задачи нет вложения.")
        elif action == act_todo:
            db.set_task_status(self.conn, task_id, "todo")
            self.refresh()
        elif action == act_prog:
            db.set_task_status(self.conn, task_id, "in_progress")
            self.refresh()
        elif action == act_done:
            db.set_task_status(self.conn, task_id, "done")
            self.refresh()
        elif action == act_delete:
            if QMessageBox.question(
                self, "Удалить",
                f"Удалить задачу «{task['title']}»?"
            ) == QMessageBox.Yes:
                db.delete_task(self.conn, task_id)
                self.refresh()
