from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Task, User
from ..schemas import CLIAddTask, TasksClearResponse
from ..config import CLI_SECRET_KEY
from ..auth import hash_password
from ..websocket import manager
from .tasks import task_to_dict

router = APIRouter(prefix="/cli", tags=["cli"])

def verify_cli_auth(x_cli_secret: Optional[str] = Header(None, alias="X-CLI-Secret")):
    if not x_cli_secret or x_cli_secret != CLI_SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Неверный или отсутствующий секретный ключ CLI"
        )
    return True

def get_or_create_default_user(db: Session, username: str = "student") -> User:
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

@router.post("/clear-completed", response_model=TasksClearResponse)
async def cli_clear_completed(
    username: Optional[str] = None,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_cli_auth)
):
    query = db.query(Task).filter(Task.is_completed == True)
    if username:
        user = db.query(User).filter(User.username == username).first()
        if user:
            query = query.filter(Task.user_id == user.id)

    deleted_count = query.delete(synchronize_session=False)
    db.commit()

    # Рассылка всем клиентам по сокету
    await manager.broadcast({
        "event": "tasks_cleared",
        "data": {"deleted_count": deleted_count, "source": "cli"}
    })

    return {
        "deleted_count": deleted_count,
        "message": f"CLI: Успешно очищено {deleted_count} завершенных задач"
    }

@router.post("/seed")
async def cli_seed_tasks(
    username: Optional[str] = "student",
    db: Session = Depends(get_db),
    _: bool = Depends(verify_cli_auth)
):
    user = get_or_create_default_user(db, username=username)

    sample_tasks = [
        {
            "title": "Сдать лабораторную работу по РИП",
            "description": "Защитить клиент-серверное веб-приложение на FastAPI и React",
            "priority": "high",
            "deadline": datetime.now() + timedelta(days=2),
            "is_completed": False
        },
        {
            "title": "Настроить Docker и Docker Compose",
            "description": "Собрать контейнеры backend, frontend и postgresql",
            "priority": "high",
            "deadline": datetime.now() + timedelta(days=1),
            "is_completed": True
        },
        {
            "title": "Протестировать WebSockets в двух вкладках",
            "description": "Проверить мгновенную синхронизацию задач без перезагрузки",
            "priority": "medium",
            "deadline": datetime.now() + timedelta(days=3),
            "is_completed": False
        },
        {
            "title": "Написать консольную команду CLI",
            "description": "Реализовать очистку и добавление задач через терминал",
            "priority": "medium",
            "deadline": datetime.now() + timedelta(days=4),
            "is_completed": True
        },
        {
            "title": "Подготовиться к коллоквиуму по БД",
            "description": "Повторить транзакции, индексы и нормализацию",
            "priority": "low",
            "deadline": datetime.now() + timedelta(days=7),
            "is_completed": False
        }
    ]

    added_tasks = []
    for item in sample_tasks:
        task = Task(
            title=item["title"],
            description=item["description"],
            priority=item["priority"],
            deadline=item["deadline"],
            is_completed=item["is_completed"],
            user_id=user.id
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        added_tasks.append(task_to_dict(task))

    # Оповещаем WebSocket клиентов
    await manager.broadcast({
        "event": "tasks_seeded",
        "data": {"count": len(added_tasks), "user_id": user.id, "source": "cli"}
    })

    return {
        "status": "success",
        "message": f"Добавлено {len(added_tasks)} тестовых задач для пользователя '{user.username}'",
        "user": user.username,
        "tasks": added_tasks
    }

@router.post("/add")
async def cli_add_task(
    payload: CLIAddTask,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_cli_auth)
):
    username = payload.username or "student"
    user = get_or_create_default_user(db, username=username)

    task = Task(
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        deadline=payload.deadline,
        user_id=user.id,
        is_completed=False
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # Оповещаем WebSocket клиентов
    await manager.broadcast({
        "event": "task_created",
        "data": task_to_dict(task)
    })

    return {
        "status": "success",
        "message": "Задача успешно создана через CLI",
        "task": task_to_dict(task)
    }

@router.get("/tasks")
def cli_list_tasks(
    username: Optional[str] = None,
    db: Session = Depends(get_db),
    _: bool = Depends(verify_cli_auth)
):
    query = db.query(Task)
    if username:
        user = db.query(User).filter(User.username == username).first()
        if user:
            query = query.filter(Task.user_id == user.id)

    tasks = query.order_by(Task.id.asc()).all()
    return [task_to_dict(t) for t in tasks]
