"""
协和医院自动抢票工具 - FastAPI 主入口
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import init_db, close_db
from .api import accounts, tasks, logs, ws
from .scheduler.engine import scheduler_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    await init_db()
    scheduler_engine.start()
    print(f"✅ 协和抢票服务已启动: http://{settings.HOST}:{settings.PORT}")
    yield
    # 关闭时
    scheduler_engine.shutdown()
    await close_db()


app = FastAPI(
    title="协和医院自动抢票工具",
    description="支持多账号、定时自动抢号、验证码回调的智能抢票系统",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件（截图等）
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(settings.DATA_DIR)), name="static")

# 注册路由
app.include_router(accounts.router, prefix="/api/accounts", tags=["账号管理"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["任务管理"])
app.include_router(logs.router, prefix="/api/logs", tags=["运行日志"])
app.include_router(ws.router, prefix="/ws", tags=["WebSocket"])


@app.get("/")
async def root():
    """健康检查"""
    return {"service": "协和医院自动抢票工具", "version": "1.0.0", "status": "running"}


@app.get("/api/health")
async def health():
    """健康检查接口"""
    return {"status": "ok"}
