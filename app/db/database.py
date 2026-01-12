from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy.engine import Engine
import os
from pathlib import Path
from dotenv import load_dotenv

# 确保从 backend 目录加载 .env 文件
# __file__ = backend/app/db/database.py
# parent = backend/app/db
# parent.parent = backend/app
# parent.parent.parent = backend
import logging
logger = logging.getLogger(__name__)
env_path = Path(__file__).parent.parent.parent / ".env"
if not env_path.exists():
    # 如果找不到，尝试从当前工作目录
    env_path = Path(".env")
logger.info(f"Loading .env from: {env_path.absolute()}, exists: {env_path.exists()}")
load_dotenv(dotenv_path=env_path)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./werewolf_arena.db")

engine: Engine = create_engine(
    DATABASE_URL, 
    echo=False, 
    connect_args={
        "check_same_thread": False,
        "timeout": 10.0  # 设置超时时间，避免长时间锁定
    },
    pool_pre_ping=True  # 连接池预检查
)


def get_session():
    with Session(engine) as session:
        yield session


def init_db():
    SQLModel.metadata.create_all(engine)
