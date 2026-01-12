from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from .api.routes import router
from .db.database import init_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化数据库
    init_db()
    yield
    # 关闭时清理（如果需要）


app = FastAPI(
    title="LLM Werewolf Arena",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含路由（必须在 CORS 之后）
app.include_router(router)

# 添加一个简单的 WebSocket 测试端点
@app.websocket("/ws/test")
async def websocket_test(websocket: WebSocket):
    """简单的 WebSocket 测试端点"""
    await websocket.accept()
    logger.info("Test WebSocket connected")
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(f"Echo: {data}")
    except Exception as e:
        logger.error(f"Test WebSocket error: {e}")
        await websocket.close()


@app.get("/")
async def root():
    return {"message": "LLM Werewolf Arena API"}


@app.get("/health")
async def health():
    """健康检查端点"""
    try:
        # 测试数据库连接
        from .db.database import engine
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {"status": "error", "message": str(e)}, 500
