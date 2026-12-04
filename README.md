# TaskBoard

Локальный канбан-борд задач для десктопа. Категории → задачи в трёх статусах (Не сделано / В процессе / Выполнено) → подзадачи, дедлайны, вложения (PDF, и т.д.), автоудаление выполненных задач старше 7 дней.

## Стек

- Python 3.10+
- PySide6 (Qt6)
- SQLite (встроен в стандартную библиотеку Python)

## Установка и запуск

1. **Клонируйте репозиторий:**
   ```bash
   git clone https://github.com/ТВОЙ_НИК/TaskBoard.git
   cd TaskBoard

    Создайте виртуальное окружение и активируйте его:

        Windows (Git Bash / PowerShell):
        bash

        python -m venv .venv
        source .venv/Scripts/activate   # Для Git Bash
        # или
        .\.venv\Scripts\Activate.ps1    # Для PowerShell

        macOS / Linux:
        bash

        python3 -m venv .venv
        source .venv/bin/activate

    Установите зависимости:
    bash

    pip install -r requirements.txt

    Запустите приложение:
    bash

    python main.py

При первом запуске автоматически создадутся:

    taskboard.db — база данных SQLite

    attachments/ — папка для копий прикреплённых файлов

Сборка в .exe (Windows)

    Установите PyInstaller: pip install pyinstaller

    Выполните сборку:
    bash

    pyinstaller --noconfirm --onefile --windowed --icon="icon.ico" --name="TaskBoard" main.py

    Готовый файл TaskBoard.exe появится в папке dist/.

Возможности

    Главное меню — список категорий. Двойной клик — войти в категорию.

    Категория — три колонки Kanban: Не сделано / В процессе / Выполнено.

    Диалог задачи — название, описание, статус, дедлайн, вложение, подзадачи.

    Подсветка просроченных — задачи с прошедшим дедлайном подсвечиваются красным.

    Автоудаление — выполненные задачи старше 7 дней удаляются (вместе с файлами).

    Вложения — файлы копируются в attachments/ и открываются системным просмотрщиком.