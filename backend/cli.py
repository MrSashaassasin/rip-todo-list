#!/usr/bin/env python3
"""
Консольная утилита управления задачами (CLI) для дисциплины РИП.
Работает напрямую с базой данных через SQLAlchemy.
При запущенном бэкенде отправляет служебное уведомление для мгновенной
синхронизации веб-клиентов через WebSockets.
"""

import os
import sys
import argparse
import json
import urllib.request
import urllib.error
from datetime import datetime, timedelta

# Добавляем пути к модулям бэкенда для прямого доступа к моделям и БД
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

API_URL = os.getenv("API_URL", "http://localhost:8000")
CLI_SECRET = os.getenv("CLI_SECRET_KEY", "cli-internal-access-key-rip")

def notify_websocket_server(event: str, data: dict = None) -> bool:
    """
    Служебная отправка сигнала серверу для трансляции в WebSocket.
    Эндпоинт /api/internal/broadcast является внутренним и скрыт из Swagger.
    """
    url = f"{API_URL}/api/internal/broadcast"
    headers = {
        "X-Internal-Secret": CLI_SECRET,
        "Content-Type": "application/json"
    }
    payload = json.dumps({"event": event, "data": data or {}}).encode("utf-8")
    try:
        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=1.5):
            return True
    except Exception:
        return False

def get_or_create_user(db, username: str) -> User:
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
    return user

def cmd_list(args):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == args.user).first()
        if not user:
            print(f"Пользователь '{args.user}' не найден в базе данных.")
            return

        tasks = db.query(Task).filter(Task.user_id == user.id).order_by(Task.is_completed.asc(), Task.id.desc()).all()
        if not tasks:
            print(f"Список задач пользователя '{args.user}' пуст.")
            return

        print("-" * 75)
        print(f"{'ID':<4} | {'Статус':<11} | {'Приоритет':<9} | {'Название':<35} | {'Дедлайн'}")
        print("-" * 75)
        for t in tasks:
            status = "[x] Готово" if t.is_completed else "[ ] В работе"
            title = (t.title[:32] + "...") if len(t.title) > 35 else t.title
            dl = t.deadline.strftime("%Y-%m-%d") if t.deadline else "-"
            print(f"{t.id:<4} | {status:<11} | {t.priority:<9} | {title:<35} | {dl}")
        print("-" * 75)
    finally:
        db.close()

def cmd_add(args):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = get_or_create_user(db, args.user)
        task = Task(
            title=args.title,
            description=args.desc if args.desc else None,
            priority=args.priority,
            is_completed=False,
            user_id=user.id
        )
        db.add(task)
        db.commit()
        db.refresh(task)

        print(f"[OK] Задача #{task.id} '{task.title}' успешно создана в базе данных.")

        # Оповещение WebSocket клиентов
        task_data = {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "is_completed": task.is_completed,
            "priority": task.priority,
            "deadline": task.deadline.isoformat() if task.deadline else None,
            "user_id": task.user_id
        }
        if notify_websocket_server("task_created", task_data):
            print("[WS] Оповещение успешно отправлено подключенным веб-клиентам!")
    finally:
        db.close()

def cmd_clear_completed(args):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == args.user).first()
        if not user:
            print(f"Пользователь '{args.user}' не найден.")
            return

        count = db.query(Task).filter(Task.user_id == user.id, Task.is_completed == True).delete(synchronize_session=False)
        db.commit()

        print(f"[OK] База данных: удалено {count} выполненных задач для пользователя '{user.username}'.")

        # Оповещение WebSocket клиентов
        if notify_websocket_server("tasks_cleared", {"deleted_count": count, "user_id": user.id}):
            print("[WS] Оповещение отправлено: список задач обновлен во всех открытых вкладках.")
    finally:
        db.close()

def cmd_seed(args):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = get_or_create_user(db, args.user)

        sample_tasks = [
            ("Сдать лабораторную работу по РИП", "Защитить клиент-серверное приложение на FastAPI и React", "high", False, 2),
            ("Настроить Docker и Docker Compose", "Собрать 3 отдельных контейнера: backend, frontend, postgresql", "high", True, 1),
            ("Протестировать WebSockets в двух вкладках", "Проверить мгновенную синхронизацию задач без перезагрузки", "medium", False, 3),
            ("Написать консольную команду CLI", "Реализовать консольное управление напрямую с базой данных", "medium", True, 4),
            ("Подготовиться к защите проекта", "Повторить архитектуру клиент-сервер и авторизацию JWT", "low", False, 7),
        ]

        added = 0
        for title, desc, prio, done, days in sample_tasks:
            t = Task(
                title=title,
                description=desc,
                priority=prio,
                is_completed=done,
                user_id=user.id,
                deadline=datetime.now() + timedelta(days=days)
            )
            db.add(t)
            added += 1

        db.commit()
        print(f"[OK] База данных: успешно добавлено {added} тестовых задач для '{user.username}'.")

        # Оповещение WebSocket клиентов
        if notify_websocket_server("tasks_seeded", {"count": added, "user_id": user.id}):
            print("[WS] Оповещение отправлено: задачи мгновенно отобразились на клиенте.")
    finally:
        db.close()

def main():
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="Консольная утилита управления задачами (Лабораторная работа РИП)"
    )
    subparsers = parser.add_subparsers(dest="command", help="Команды")

    # list
    p_list = subparsers.add_parser("list", help="Вывести список задач в консоль")
    p_list.add_argument("--user", default="student", help="Имя пользователя (по умолчанию: student)")

    # add
    p_add = subparsers.add_parser("add", help="Создать новую задачу напрямую в БД")
    p_add.add_argument("title", help="Название задачи")
    p_add.add_argument("--desc", default="", help="Описание задачи")
    p_add.add_argument("--priority", choices=["low", "medium", "high"], default="medium", help="Приоритет")
    p_add.add_argument("--user", default="student", help="Имя пользователя (по умолчанию: student)")

    # clear-completed
    p_clear = subparsers.add_parser("clear-completed", help="Очистить выполненные задачи из БД")
    p_clear.add_argument("--user", default="student", help="Имя пользователя (по умолчанию: student)")

    # seed
    p_seed = subparsers.add_parser("seed", help="Наполнить БД тестовыми задачами")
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
