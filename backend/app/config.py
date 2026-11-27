import os

# Абсолютный путь к папке backend/ (чтобы локальная SQLite БД была единой для сервера и CLI)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SQLITE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'todo.db')}"

DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_SQLITE_URL)
SECRET_KEY = os.getenv("SECRET_KEY", "rip-super-secret-key-student-2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

# Секретный ключ для авторизации внутренних уведомлений от CLI
CLI_SECRET_KEY = os.getenv("CLI_SECRET_KEY", "cli-internal-access-key-rip")

CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8080",
    "http://localhost",
    "*"
]
