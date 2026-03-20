"""
网络视频内容提取与总结工具 - FastAPI 后端（阶段三：WebSocket 版）
"""

import sys
import os
import uuid
import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional

# Windows 适配：解决 BackgroundTasks 中 subprocess 的 NotImplementedError
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import get_settings
from orchestrator import run_extraction_pipeline, get_task_results

APP_VERSION = "0.1.0"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)
settings = get_settings()


# ─────────────────────────────────────────────
# WebSocket 连接管理器
# ─────────────────────────────────────────────
class ConnectionManager:
    """维护 task_id → WebSocket 的映射，支持按任务广播进度"""

    def __init__(self):
        # task_id -> list of active websockets (支持同一任务多个观察者)
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, task_id: str, ws: WebSocket):
        await ws.accept()
        self._connections.setdefault(task_id, []).append(ws)
        logger.info("WebSocket connected for task=%s", task_id)

    def disconnect(self, task_id: str, ws: WebSocket):
        conns = self._connections.get(task_id, [])
        if ws in conns:
            conns.remove(ws)
        if not conns:
            self._connections.pop(task_id, None)
        logger.info("WebSocket disconnected for task=%s", task_id)

    async def send_progress(self, task_id: str, payload: dict):
        """向该任务的所有 WebSocket 连接发送进度消息"""
        dead: list[WebSocket] = []
        for ws in self._connections.get(task_id, []):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(task_id, ws)


manager = ConnectionManager()


# ─────────────────────────────────────────────
# 内存任务状态（轻量存储，生产可替换 Redis）
# ─────────────────────────────────────────────
task_store: dict[str, dict] = {}


def _make_task(task_id: str) -> dict:
    return {
        "task_id": task_id,
        "status": "pending",
        "progress": 0,
        "message": "任务已创建，等待处理...",
        "transcript": None,
        "summary": None,
        "model_used": None,
        "error": None,
    }


async def _update_task(task_id: str, status: str, progress: int, message: str):
    """更新内存任务状态并通过 WebSocket 推送给所有监听者"""
    if task_id not in task_store:
        return
    task_store[task_id].update(status=status, progress=progress, message=message)

    # 完成时附加结果字段
    if status == "done":
        results = get_task_results(task_id)
        if results:
            task_store[task_id].update(
                transcript=results["transcript"],
                summary=results["summary"],
                model_used=results["model_used"],
            )

    # 推送 WebSocket 消息
    await manager.send_progress(task_id, task_store[task_id])


# ─────────────────────────────────────────────
# 应用生命周期
# ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    audio_dir = settings.audio_output_dir
    os.makedirs(audio_dir, exist_ok=True)
    logger.info("✅ 音频临时目录就绪: %s", audio_dir)
    yield
    logger.info("🛑 服务正在关闭...")


# ─────────────────────────────────────────────
# FastAPI 实例
# ─────────────────────────────────────────────
app = FastAPI(
    title="网络视频内容提取与总结工具",
    description="yt-dlp + ASR + LLM 驱动的视频内容摘要服务，使用 WebSocket 实时推送进度",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────
# 请求/响应模型
# ─────────────────────────────────────────────
class ExtractionRequest(BaseModel):
    url: str
    language: Optional[str] = "zh"
    summary_language: Optional[str] = "中文"


# ─────────────────────────────────────────────
# REST 路由
# ─────────────────────────────────────────────
@app.get("/health", tags=["系统"])
async def health_check():
    return {"status": "ok", "version": APP_VERSION, "comm": "websocket"}


@app.post("/api/tasks", status_code=202, tags=["任务"])
async def create_task(request: ExtractionRequest, background_tasks: BackgroundTasks):
    """
    创建提取任务并立即返回 task_id。
    客户端应随后建立 WebSocket 连接 ws://.../ws/tasks/{task_id} 接收实时进度。
    """
    task_id = str(uuid.uuid4())
    task_store[task_id] = _make_task(task_id)

    # 注册后台流水线任务
    background_tasks.add_task(
        run_extraction_pipeline,
        task_id=task_id,
        url=request.url,
        language=request.language,
        summary_language=request.summary_language,
        update_fn=_update_task,
    )

    logger.info("任务已创建: task_id=%s url=%s", task_id, request.url)
    return {"task_id": task_id, "message": "任务已接受，请通过 WebSocket 跟踪进度"}


@app.get("/api/tasks/{task_id}", tags=["任务"])
async def get_task(task_id: str):
    """HTTP 轮询备用接口（WebSocket 断线时可降级使用）"""
    if task_id not in task_store:
        raise HTTPException(status_code=404, detail=f"任务 {task_id} 不存在")
    return task_store[task_id]


@app.delete("/api/tasks/{task_id}", tags=["任务"])
async def delete_task(task_id: str):
    if task_id not in task_store:
        raise HTTPException(status_code=404, detail=f"任务 {task_id} 不存在")
    del task_store[task_id]
    return {"message": f"任务 {task_id} 已删除"}


# ─────────────────────────────────────────────
# WebSocket 路由
# ─────────────────────────────────────────────
@app.websocket("/ws/tasks/{task_id}")
async def websocket_task_progress(websocket: WebSocket, task_id: str):
    """
    WebSocket 实时进度推送端点。

    连接建立后：
    1. 立即发送当前快照（防止连接前已完成的任务漏推）
    2. 保持连接监听，直到任务结束或客户端断开
    """
    await manager.connect(task_id, websocket)
    try:
        # 立即推送当前状态快照
        if task_id in task_store:
            await websocket.send_json(task_store[task_id])

        # 保持连接，等待任务完成（心跳 ping，防超时断连）
        while True:
            # 检查任务是否已结束
            task = task_store.get(task_id)
            if task and task["status"] in ("done", "error"):
                # 任务结束，主动推送一次最终状态后关闭
                await websocket.send_json(task)
                break

            try:
                # 等待客户端消息（心跳/取消指令），超时后继续循环
                data = await asyncio.wait_for(websocket.receive_text(), timeout=15.0)
                if data == "cancel":
                    logger.info("客户端取消任务: %s", task_id)
                    break
            except asyncio.TimeoutError:
                # 发送心跳 ping
                try:
                    await websocket.send_json({"type": "ping"})
                except Exception:
                    break

    except WebSocketDisconnect:
        logger.info("WebSocket 客户端主动断开: task_id=%s", task_id)
    finally:
        manager.disconnect(task_id, websocket)


# ─────────────────────────────────────────────
# 开发启动入口
# ─────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=False,
        log_level="info",
    )
