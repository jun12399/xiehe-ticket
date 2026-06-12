"""
WebSocket 实时通信
用于验证码推送、任务状态实时更新
"""
import json
import asyncio
from typing import Dict, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {
            "captcha": set(),   # 验证码推送
            "status": set(),    # 任务状态推送
            "logs": set(),      # 日志实时推送
        }

    async def connect(self, websocket: WebSocket, channel: str = "status"):
        await websocket.accept()
        if channel in self.active_connections:
            self.active_connections[channel].add(websocket)

    def disconnect(self, websocket: WebSocket, channel: str = "status"):
        if channel in self.active_connections:
            self.active_connections[channel].discard(websocket)

    async def broadcast(self, message: dict, channel: str = "status"):
        """向指定频道广播消息"""
        if channel not in self.active_connections:
            return
        dead = set()
        for connection in self.active_connections[channel]:
            try:
                await connection.send_json(message)
            except Exception:
                dead.add(connection)
        self.active_connections[channel] -= dead

    async def send_captcha_request(self, captcha_data: dict, timeout: int = 120) -> dict:
        """
        发送验证码请求并等待用户响应
        返回用户输入的验证码
        """
        future: asyncio.Future = asyncio.get_event_loop().create_future()

        # 注册等待回调（通过 broadcast 发送，由前端特定处理）
        captcha_data["type"] = "captcha_request"
        await self.broadcast(captcha_data, channel="captcha")

        # TODO: 实现验证码回调机制
        # 简单方案：通过 HTTP 回调接口返回验证码
        # 复杂方案：WebSocket 双向通信，等待前端返回
        return {}

    async def notify_task_update(self, task_id: int, status: str, message: str = ""):
        """推送任务状态更新"""
        await self.broadcast({
            "type": "task_update",
            "task_id": task_id,
            "status": status,
            "message": message,
        }, channel="status")

    async def notify_log(self, log_entry: dict):
        """推送新日志"""
        await self.broadcast({
            "type": "new_log",
            "data": log_entry,
        }, channel="logs")


# 全局单例
ws_manager = ConnectionManager()


@router.websocket("/captcha")
async def captcha_websocket(websocket: WebSocket):
    """验证码推送通道"""
    await ws_manager.connect(websocket, channel="captcha")
    try:
        while True:
            data = await websocket.receive_json()
            # 处理前端返回的验证码
            if data.get("type") == "captcha_response":
                # TODO: 通知等待中的验证码请求
                pass
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, channel="captcha")


@router.websocket("/status")
async def status_websocket(websocket: WebSocket):
    """任务状态推送通道"""
    await ws_manager.connect(websocket, channel="status")
    try:
        while True:
            # 保持连接，接收心跳
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, channel="status")


@router.websocket("/logs")
async def logs_websocket(websocket: WebSocket):
    """日志实时推送通道"""
    await ws_manager.connect(websocket, channel="logs")
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, channel="logs")
