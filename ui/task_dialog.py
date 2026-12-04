"""Диалог создания/редактирования задачи."""

import os

from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QTextEdit, QPushButton,
    QLabel, QComboBox, QDateEdit, QCheckBox, QListWidget, QListWidgetItem,
    QFileDialog, QMessageBox,
)

from utils import copy_attachment, open_file


class TaskDialog(QDialog):
    def __init__(self, conn, category_id: int, task=None, parent=None):
        super().__init__(parent)
        self.conn = conn
        self.category_id = category_id
        self.task = task  # sqlite3.Row или None
        self.attachment_path = task["attachment_path"] if task else None

        self.setWindowTitle("Новая задача" if not task else "Редактировать задачу")
        self.resize(560, 620)

        self._build_ui()
        if task:
            self._load_task()

    # ----------------- UI -----------------
    def _build_ui(self):
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Название:"))
        self.title_edit = QLineEdit()
        layout.addWidget(self.title_edit)

        layout.addWidget(QLabel("Описание:"))
        self.desc_edit = QTextEdit()
        self.desc_edit.setFixedHeight(90)
        layout.addWidget(self.desc_edit)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Статус:"))
        self.status_combo = QComboBox()
        self.status_combo.addItem("Не сделано", "todo")
        self.status_combo.addItem("В процессе", "in_progress")
        self.status_combo.addItem("Выполнено", "done")
        row1.addWidget(self.status_combo)
        row1.addSpacing(20)
        row1.addWidget(QLabel("Дедлайн:"))
        self.deadline_cb = QCheckBox("есть")
        row1.addWidget(self.deadline_cb)
        self.deadline_edit = QDateEdit()
        self.deadline_edit.setCalendarPopup(True)
        self.deadline_edit.setDate(QDate.currentDate())
        self.deadline_edit.setEnabled(False)
        row1.addWidget(self.deadline_edit)
        self.deadline_cb.toggled.connect(self.deadline_edit.setEnabled)
        row1.addStretch()
        layout.addLayout(row1)

        # Вложение
        att_row = QHBoxLayout()
        self.att_label = QLabel("Вложение: нет")
        self.att_label.setWordWrap(True)
        att_row.addWidget(self.att_label, 1)

        btn_pick = QPushButton("Выбрать файл")
        btn_pick.clicked.connect(self._pick_attachment)
        att_row.addWidget(btn_pick)

        self.btn_open_att = QPushButton("Открыть")
        self.btn_open_att.setEnabled(False)
        self.btn_open_att.clicked.connect(self._open_attachment)
        att_row.addWidget(self.btn_open_att)

        self.btn_clear_att = QPushButton("Убрать")
        self.btn_clear_att.setEnabled(False)
        self.btn_clear_att.clicked.connect(self._clear_attachment)
        att_row.addWidget(self.btn_clear_att)

        layout.addLayout(att_row)

        # Подзадачи
        layout.addWidget(QLabel("Подзадачи:"))
        self.sub_list = QListWidget()
        layout.addWidget(self.sub_list, 1)

        sub_row = QHBoxLayout()
        self.sub_edit = QLineEdit()
        self.sub_edit.setPlaceholderText("Новая подзадача...")
        self.sub_edit.returnPressed.connect(self._add_subtask)
        sub_row.addWidget(self.sub_edit)
        btn_add_sub = QPushButton("Добавить")
        btn_add_sub.clicked.connect(self._add_subtask)
        sub_row.addWidget(btn_add_sub)
        btn_del_sub = QPushButton("Удалить")
        btn_del_sub.clicked.connect(self._delete_subtask)
        sub_row.addWidget(btn_del_sub)
        layout.addLayout(sub_row)

        # Кнопки ОК/Отмена
        bottom = QHBoxLayout()
        bottom.addStretch()
        btn_ok = QPushButton("Сохранить")
        btn_ok.clicked.connect(self.accept)
        bottom.addWidget(btn_ok)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        bottom.addWidget(btn_cancel)
        layout.addLayout(bottom)

    # ----------------- Загрузка -----------------
    def _load_task(self):
        t = self.task
        self.title_edit.setText(t["title"])
        self.desc_edit.setPlainText(t["description"] or "")
        idx = self.status_combo.findData(t["status"])
        if idx >= 0:
            self.status_combo.setCurrentIndex(idx)
        if t["deadline"]:
            self.deadline_cb.setChecked(True)
            d = QDate.fromString(t["deadline"], "yyyy-MM-dd")
            if d.isValid():
                self.deadline_edit.setDate(d)
        self._refresh_attachment_ui()
        self._reload_subtasks()

    # ----------------- Вложение -----------------
    def _refresh_attachment_ui(self):
        if self.attachment_path and os.path.exists(self.attachment_path):
            self.att_label.setText(
                f"Вложение: {os.path.basename(self.attachment_path)}"
            )
            self.btn_open_att.setEnabled(True)
            self.btn_clear_att.setEnabled(True)
        else:
            self.attachment_path = None
            self.att_label.setText("Вложение: нет")
            self.btn_open_att.setEnabled(False)
            self.btn_clear_att.setEnabled(False)

    def _pick_attachment(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выбрать файл")
        if not path:
            return
        try:
            new_path = copy_attachment(path)
            # если до этого было другое вложение — старый файл станет «осиротевшим»,
            # update_task() почистит его при сохранении
            self.attachment_path = new_path
            self._refresh_attachment_ui()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось прикрепить файл:\n{e}")

    def _open_attachment(self):
        if self.attachment_path:
            if not open_file(self.attachment_path):
                QMessageBox.warning(self, "Вложение", "Не удалось открыть файл.")

    def _clear_attachment(self):
        # просто сбрасываем путь; физически файл будет удалён в update_task()
        self.attachment_path = None
        self._refresh_attachment_ui()

    # ----------------- Подзадачи -----------------
    def _reload_subtasks(self):
        self.sub_list.clear()
        if not self.task:
            return
        from db import list_subtasks
        for s in list_subtasks(self.conn, self.task["id"]):
            item = QListWidgetItem(s["title"])
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if s["done"] else Qt.Unchecked)
            item.setData(Qt.UserRole, s["id"])
            self.sub_list.addItem(item)

    def _add_subtask(self):
        title = self.sub_edit.text().strip()
        if not title:
            return
        if not self.task:
            QMessageBox.information(
                self, "Подзадачи",
                "Сначала сохраните задачу, потом добавляйте подзадачи."
            )
            return
        from db import add_subtask
        add_subtask(self.conn, self.task["id"], title)
        self.sub_edit.clear()
        self._reload_subtasks()

    def _delete_subtask(self):
        item = self.sub_list.currentItem()
        if not item or not self.task:
            return
        from db import delete_subtask
        delete_subtask(self.conn, item.data(Qt.UserRole))
        self._reload_subtasks()

    def _collect_subtasks_state(self):
        """Перед сохранением задачи — синхронизируем чекбоксы с БД."""
        if not self.task:
            return
        from db import toggle_subtask
        for i in range(self.sub_list.count()):
            item = self.sub_list.item(i)
            sid = item.data(Qt.UserRole)
            done = item.checkState() == Qt.Checked
            toggle_subtask(self.conn, sid, done)

    # ----------------- Сохранение -----------------
    def accept(self):
        title = self.title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "Ошибка", "Название задачи пустое.")
            return
        self._collect_subtasks_state()
        super().accept()

    def get_data(self) -> dict:
        deadline = None
        if self.deadline_cb.isChecked():
            deadline = self.deadline_edit.date().toString("yyyy-MM-dd")
        return {
            "title": self.title_edit.text().strip(),
            "description": self.desc_edit.toPlainText().strip(),
            "deadline": deadline,
            "attachment_path": self.attachment_path,
            "status": self.status_combo.currentData(),
        }
