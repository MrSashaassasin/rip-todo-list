from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Task, User
from ..schemas import TaskCreate, TaskUpdate, TaskResponse, TasksClearResponse
from ..auth import get_current_user
from ..websocket import manager

router = APIRouter(prefix="/tasks", tags=["tasks"])

def task_to_dict(task: Task) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "is_completed": task.is_completed,
        "priority": task.priority,
        "deadline": task.deadline.isoformat() if task.deadline else None,
        "user_id": task.user_id,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
    }

@router.get("", response_model=List[TaskResponse])
def get_tasks(
    filter_status: Optional[str] = Query(None, alias="status", pattern="^(all|active|completed)$"),
    priority: Optional[str] = Query(None, pattern="^(low|medium|high)$"),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Task).filter(Task.user_id == current_user.id)

    if filter_status == "active":
        query = query.filter(Task.is_completed == False)
    elif filter_status == "completed":
        query = query.filter(Task.is_completed == True)

    if priority:
        query = query.filter(Task.priority == priority)

    if search:
        query = query.filter(
            (Task.title.ilike(f"%{search}%")) | (Task.description.ilike(f"%{search}%"))
        )

    tasks = query.order_by(Task.is_completed.asc(), Task.id.desc()).all()
    return tasks

@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_in: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = Task(
        title=task_in.title,
        description=task_in.description,
        priority=task_in.priority,
        deadline=task_in.deadline,
        user_id=current_user.id,
        is_completed=False
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # Уведомление через WebSocket в реальном времени
    await manager.broadcast({
        "event": "task_created",
        "data": task_to_dict(task)
    })

    return task

@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return task

@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    task_in: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    update_data = task_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    # Уведомление через WebSocket в реальном времени
    await manager.broadcast({
        "event": "task_updated",
        "data": task_to_dict(task)
    })

    return task

@router.delete("/{task_id}", status_code=status.HTTP_200_OK)
async def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    db.delete(task)
    db.commit()

    # Уведомление через WebSocket в реальном времени
    await manager.broadcast({
        "event": "task_deleted",
        "data": {"id": task_id, "user_id": current_user.id}
    })

    return {"message": "Задача успешно удалена", "id": task_id}

@router.post("/clear-completed", response_model=TasksClearResponse)
async def clear_completed_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    deleted_count = db.query(Task).filter(
        Task.user_id == current_user.id,
        Task.is_completed == True
    ).delete(synchronize_session=False)

    db.commit()

    # Уведомление через WebSocket в реальном времени
    await manager.broadcast({
        "event": "tasks_cleared",
        "data": {"deleted_count": deleted_count, "user_id": current_user.id}
    })

    return {
        "deleted_count": deleted_count,
        "message": f"Удалено {deleted_count} выполненных задач"
    }
