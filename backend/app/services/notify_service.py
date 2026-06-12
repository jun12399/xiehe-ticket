"""
消息推送服务
支持企业微信、Server酱、WebSocket 实时通知
"""
import json
from typing import Optional

import httpx
from loguru import logger

from ..config import settings


class NotifyService:
    """消息推送服务"""

    async def send_success_notification(self, task, result_data: dict):
        """发送抢号成功通知"""
        message = (
            f"🎉 **抢号成功！**\n"
            f"任务：{task.name}\n"
            f"科室：{task.dept_name or '未指定'}\n"
            f"医生：{task.doctor_name or '未指定'}\n"
            f"日期：{task.target_date or '未指定'}\n"
            f"时段：{task.time_slot or '未指定'}\n"
            f"详情：{json.dumps(result_data, ensure_ascii=False)}\n"
            f"请尽快确认预约！"
        )

        await self._send_all(message, "success")

    async def send_failure_notification(self, task, error: str):
        """发送抢号失败通知"""
        message = (
            f"❌ **抢号失败**\n"
            f"任务：{task.name}\n"
            f"科室：{task.dept_name or '未指定'}\n"
            f"医生：{task.doctor_name or '未指定'}\n"
            f"原因：{error}\n"
            f"请检查状态或手动操作"
        )

        await self._send_all(message, "error")

    async def send_captcha_notification(self, account_id: int, phone: str):
        """发送验证码提醒"""
        message = (
            f"📱 **需要输入验证码**\n"
            f"账号：{phone}\n"
            f"请打开管理页面输入收到的验证码"
        )

        await self._send_all(message, "captcha")

    async def _send_all(self, message: str, level: str = "info"):
        """通过所有已配置的渠道发送通知"""
        results = await asyncio.gather(
            self._send_wecom(message),
            self._send_server_chan(message),
            self._send_websocket(message, level),
            return_exceptions=True,
        )

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                channels = ["wecom", "serverchan", "websocket"]
                logger.warning(f"通知渠道 [{channels[i]}] 发送失败: {result}")

    async def _send_wecom(self, message: str):
        """企业微信机器人通知"""
        if not settings.WECOM_WEBHOOK_URL:
            return

        async with httpx.AsyncClient() as client:
            await client.post(
                settings.WECOM_WEBHOOK_URL,
                json={
                    "msgtype": "markdown",
                    "markdown": {"content": message},
                },
                timeout=10,
            )

    async def _send_server_chan(self, message: str):
        """Server酱通知（推送到微信）"""
        if not settings.SERVER_CHAN_KEY:
            return

        async with httpx.AsyncClient() as client:
            await client.post(
                f"https://sctapi.ftqq.com/{settings.SERVER_CHAN_KEY}.send",
                json={
                    "title": "协和抢票通知",
                    "desp": message,
                },
                timeout=10,
            )

    async def _send_websocket(self, message: str, level: str):
        """WebSocket 推送"""
        from ..api.ws import ws_manager
        await ws_manager.broadcast({
            "type": "notification",
            "level": level,
            "message": message,
        }, channel="status")


# 允许 asyncio.gather
import asyncio

# 全局单例
notify_service = NotifyService()
