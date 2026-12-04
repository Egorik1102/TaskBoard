"""Главное окно: меню категорий + переключение на категорию."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget,
    QListWidgetItem, QMessageBox, QInputDialog, QStackedWidget,
)

import db
from ui.category_view import CategoryView


class MainWindow(QWidget):
    def __init__(self, conn):
        super().__init__()
        self.conn = conn
        self.setWindowTitle("TaskBoard")
        self.resize(1000, 650)

        self.stack = QStackedWidget()
        root = QVBoxLayout(self)
        root.addWidget(self.stack)

        # Главное меню категорий
        self.menu_widget = QWidget()
        menu_layout = QVBoxLayout(self.menu_widget)
        title = QLabel("<h1>Мои категории</h1>")
        menu_layout.addWidget(title)

        self.cat_list = QListWidget()
        self.cat_list.itemDoubleClicked.connect(self._open_category)
        menu_layout.addWidget(self.cat_list, 1)

        buttons = QHBoxLayout()
        btn_add = QPushButton("+ Новая категория")
        btn_add.clicked.connect(self._add_category)
        buttons.addWidget(btn_add)

        btn_rename = QPushButton("Переименовать")
        btn_rename.clicked.connect(self._rename_category)
        buttons.addWidget(btn_rename)

        btn_del = QPushButton("Удалить")
        btn_del.clicked.connect(self._delete_category)
        buttons.addWidget(btn_del)

        buttons.addStretch()
        menu_layout.addLayout(buttons)

        self.stack.addWidget(self.menu_widget)

        self._refresh_categories()

        # Автоочистка раз в час
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._cleanup)
        self.timer.start(60 * 60 * 1000)

    # ----------------- Категории -----------------
    def _refresh_categories(self):
        self.cat_list.clear()
        for c in db.list_categories(self.conn):
            item = QListWidgetItem(c["name"])
            item.setData(Qt.UserRole, c["id"])
            self.cat_list.addItem(item)

    def _selected_category(self):
        item = self.cat_list.currentItem()
        if not item:
            return None
        cid = item.data(Qt.UserRole)
        for c in db.list_categories(self.conn):
            if c["id"] == cid:
                return c
        return None

    def _add_category(self):
        name, ok = QInputDialog.getText(self, "Новая категория", "Название:")
        if ok and name.strip():
            try:
                db.add_category(self.conn, name.strip())
                self._refresh_categories()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", str(e))

    def _rename_category(self):
        c = self._selected_category()
        if not c:
            return
        name, ok = QInputDialog.getText(
            self, "Переименовать", "Новое название:", text=c["name"]
        )
        if ok and name.strip():
            try:
                db.rename_category(self.conn, c["id"], name.strip())
                self._refresh_categories()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", str(e))

    def _delete_category(self):
        c = self._selected_category()
        if not c:
            return
        if QMessageBox.question(
            self, "Удалить категорию",
            f"Удалить категорию «{c['name']}» и все её задачи?"
        ) != QMessageBox.Yes:
            return
        db.delete_category(self.conn, c["id"])
        self._refresh_categories()

    def _open_category(self, item):
        cid = item.data(Qt.UserRole)
        cat = None
        for c in db.list_categories(self.conn):
            if c["id"] == cid:
                cat = c
                break
        if not cat:
            return
        view = CategoryView(self.conn, cat, on_back=self._go_back)
        self.stack.addWidget(view)
        self.stack.setCurrentWidget(view)

    def _go_back(self):
        cur = self.stack.currentWidget()
        self.stack.setCurrentWidget(self.menu_widget)
        if cur is not self.menu_widget:
            self.stack.removeWidget(cur)
            cur.deleteLater()
        self._refresh_categories()

    # ----------------- Автоочистка -----------------
    def _cleanup(self):
        try:
            n = db.cleanup_old_done(self.conn, days=7)
            if n:
                self._refresh_categories()
        except Exception:
            pass

    def closeEvent(self, event):
        try:
            self.conn.close()
        except Exception:
            pass
        super().closeEvent(event)
