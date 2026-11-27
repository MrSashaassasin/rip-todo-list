from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .config import CORS_ORIGINS
from .database import engine, Base
from .websocket import manager
from .routers import auth, tasks, internal

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Создаем таблицы при старте приложения
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(
    title="To-Do List API",
    description="Backend API для менеджера задач (РИП)",
    version="1.0.0",
    lifespan=lifespan
)

# Настройка CORS для работы с React фронтендом
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Публичные маршруты REST API (отображаются в Swagger /docs)
app.include_router(auth.router, prefix="/api")
app.include_router(tasks.router, prefix="/api")

# Внутренние служебные маршруты (СКРЫТЫ из Swagger / OpenAPI документации)
app.include_router(internal.router, prefix="/api", include_in_schema=False)

@app.get("/")
def root():
    return {
        "status": "ok",
        "service": "To-Do List Backend",
        "docs_url": "/docs"
    }

@app.get("/api/health")
def health_check():
    return {"status": "healthy"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket эндпоинт для real-time синхронизации задач
    """
    await manager.connect(websocket)
    try:
        while True:
            # Слушаем сообщения от клиента (например, ping/pong)
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)
