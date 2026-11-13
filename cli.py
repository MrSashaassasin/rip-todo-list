#!/usr/bin/env python3
"""
Консольная утилита управления задачами (CLI) для лабораторной работы РИП.
Позволяет просматривать, добавлять, наполнять тестовыми данными и очищать задачи.
При работающем сервере отправляет уведомления через WebSockets.
"""

import os
import sys
import argparse
import json
from datetime import datetime, timedelta

# Попытка использовать requests, при отсутствии — fallback на urllib
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    import urllib.request
    import urllib.error
    HAS_REQUESTS = False

API_URL = os.getenv("API_URL", "http://localhost:8000")
CLI_SECRET = os.getenv("CLI_SECRET_KEY", "cli-internal-access-key-rip")

def call_api(endpoint: str, method: str = "GET", data: dict = None):
    url = f"{API_URL}{endpoint}"
    headers = {
        "X-CLI-Secret": CLI_SECRET,
        "Content-Type": "application/json"
    }

    if HAS_REQUESTS:
        try:
            if method == "GET":
                resp = requests.get(url, headers=headers, timeout=2)
            elif method == "POST":
                resp = requests.post(url, headers=headers, json=data, timeout=2)
            if resp.status_code in [200, 201]:
                return True, resp.json()
            return False, f"Ошибка API ({resp.status_code}): {resp.text}"
        except Exception as e:
            return False, str(e)
    else:
        try:
            req_data = json.dumps(data).encode("utf-8") if data else None
            req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=2) as response:
                result = json.loads(response.read().decode("utf-8"))
                return True, result
        except Exception as e:
            return False, str(e)

# Прямая работа с БД (на случай, если сервер выключен)
def direct_db_operation(operation: str, **kwargs):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
    backend_dir = os.path.join(current_dir, "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

    try:
        from backend.app.database import SessionLocal, Base, engine
        from backend.app.models import Task, User
        from backend.app.auth import hash_password
    except ImportError:
        from app.database import SessionLocal, Base, engine
        from app.models import Task, User
        from app.auth import hash_password

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        username = kwargs.get("username", "student")
        user = db.query(User).filter(User.username == username).first()
        if not user:
            user = User(
                username=username,
                email=f"{username}@bmstu.ru",
                hashed_password=hash_password("password123")
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        if operation == "clear-completed":
            count = db.query(Task).filter(Task.user_id == user.id, Task.is_completed == True).delete()
            db.commit()
            return f"База данных: удалено {count} завершенных задач для пользователя '{user.username}'."

        elif operation == "seed":
            sample_tasks = [
                ("Сдать лабораторную работу по РИП", "Защитить проект на FastAPI и React", "high", False),
                ("Настроить Docker и Docker Compose", "Собрать контейнеры backend, frontend, postgresql", "high", True),
                ("Протестировать WebSockets", "Проверить синхронизацию в двух браузерах", "medium", False),
                ("Написать CLI команду", "Очистка и создание задач из консоли", "medium", True),
                ("Подготовиться к сессии", "Повторить лекции и конспекты", "low", False),
            ]
            added = 0
            for title, desc, prio, done in sample_tasks:
                t = Task(
                    title=title,
                    description=desc,
                    priority=prio,
                    is_completed=done,
                    user_id=user.id,
                    deadline=datetime.now() + timedelta(days=3)
                )
                db.add(t)
                added += 1
            db.commit()
            return f"База данных: добавлено {added} тестовых задач для '{user.username}'."

        elif operation == "add":
            t = Task(
                title=kwargs["title"],
                description=kwargs.get("description"),
                priority=kwargs.get("priority", "medium"),
                is_completed=False,
                user_id=user.id
            )
            db.add(t)
            db.commit()
            db.refresh(t)
            return f"База данных: задача #{t.id} '{t.title}' успешно создана."

        elif operation == "list":
            tasks = db.query(Task).filter(Task.user_id == user.id).all()
            return tasks
    finally:
        db.close()


def cmd_list(args):
    success, res = call_api(f"/api/cli/tasks?username={args.user}")
    tasks = []
    if success:
        tasks = res
        print(f"[*] Получено с сервера ({API_URL}) для пользователя '{args.user}':")
    else:
        print("[!] Сервер недоступен, читаем напрямую из SQLite/БД...")
        tasks = direct_db_operation("list", username=args.user)

    if not tasks:
        print("Список задач пуст.")
        return

    print("-" * 75)
    print(f"{'ID':<4} | {'Статус':<11} | {'Приоритет':<9} | {'Название':<35} | {'Дедлайн'}")
    print("-" * 75)
    for t in tasks:
        if isinstance(t, dict):
            status = "[x] Готово" if t.get("is_completed") else "[ ] В работе"
            tid = t.get("id")
            prio = t.get("priority", "medium")
            title = (t.get("title")[:32] + "...") if len(t.get("title", "")) > 35 else t.get("title", "")
            dl = t.get("deadline") or "-"
            if dl != "-" and "T" in dl:
                dl = dl.split("T")[0]
        else:
            status = "[x] Готово" if t.is_completed else "[ ] В работе"
            tid = t.id
            prio = t.priority
            title = (t.title[:32] + "...") if len(t.title) > 35 else t.title
            dl = t.deadline.strftime("%Y-%m-%d") if t.deadline else "-"

        print(f"{tid:<4} | {status:<11} | {prio:<9} | {title:<35} | {dl}")
    print("-" * 75)


def cmd_add(args):
    payload = {
        "title": args.title,
        "description": args.desc,
        "priority": args.priority,
        "username": args.user
    }
    success, res = call_api("/api/cli/add", method="POST", data=payload)
    if success:
        print(f"[OK] {res.get('message', 'Задача добавлена')}")
        print(f"[WS] WebSocket уведомление отправлено всем активным веб-клиентам!")
    else:
        print("[!] Сервер недоступен, выполняем запись напрямую в БД...")
        msg = direct_db_operation("add", title=args.title, description=args.desc, priority=args.priority, username=args.user)
        print(f"[OK] {msg}")


def cmd_clear_completed(args):
    success, res = call_api(f"/api/cli/clear-completed?username={args.user}", method="POST")
    if success:
        print(f"[OK] {res.get('message')}")
        print(f"[WS] WebSocket уведомление отправлено! Завершенные задачи удалены у всех открытых клиентов.")
    else:
        print("[!] Сервер недоступен, очищаем напрямую в локальной БД...")
        msg = direct_db_operation("clear-completed", username=args.user)
        print(f"[OK] {msg}")


def cmd_seed(args):
    success, res = call_api(f"/api/cli/seed?username={args.user}", method="POST")
    if success:
        print(f"[OK] {res.get('message')}")
        print(f"[WS] WebSocket уведомление отправлено! Список задач обновлен в браузере в реальном времени.")
    else:
        print("[!] Сервер недоступен, наполняем напрямую в БД...")
        msg = direct_db_operation("seed", username=args.user)
        print(f"[OK] {msg}")


def main():
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="Консольная утилита управления задачами (Лабораторная работа РИП)"
    )
    subparsers = parser.add_subparsers(dest="command", help="Команды")

    # Команда list
    p_list = subparsers.add_parser("list", help="Вывести список задач в консоль")
    p_list.add_argument("--user", default="student", help="Имя пользователя (по умолчанию: student)")

    # Команда add
    p_add = subparsers.add_parser("add", help="Создать новую задачу")
    p_add.add_argument("title", help="Название задачи")
    p_add.add_argument("--desc", default="", help="Описание задачи")
    p_add.add_argument("--priority", choices=["low", "medium", "high"], default="medium", help="Приоритет")
    p_add.add_argument("--user", default="student", help="Имя пользователя (по умолчанию: student)")

    # Команда clear-completed
    p_clear = subparsers.add_parser("clear-completed", help="Очистить все выполненные задачи из БД")
    p_clear.add_argument("--user", default="student", help="Имя пользователя (по умолчанию: student)")

    # Команда seed
    p_seed = subparsers.add_parser("seed", help="Заполнить БД тестовыми задачами")
    p_seed.add_argument("--user", default="student", help="Имя пользователя (по умолчанию: student)")

    args = parser.parse_args()

    if args.command == "list":
        cmd_list(args)
    elif args.command == "add":
        cmd_add(args)
    elif args.command == "clear-completed":
        cmd_clear_completed(args)
    elif args.command == "seed":
        cmd_seed(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
