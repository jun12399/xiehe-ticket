"""
验证码处理服务
支持多种验证码类型：短信验证码、图形验证码、滑块验证码
"""
import asyncio
import base64
from pathlib import Path
from typing import Optional

import httpx
from loguru import logger

from ..config import settings


class CaptchaService:
    """
    验证码处理服务

    策略优先级：
    1. 手动输入（通过 WebSocket 推送到前端）
    2. 第三方打码平台（超级鹰、图鉴等）
    3. AI 识别（本地 OCR）
    """

    # 第三方打码平台配置
    CAPTCHA_PLATFORM = None  # "chaojiying" | "tujian" | None

    async def solve_sms_captcha(self, account_id: int, phone: str) -> Optional[str]:
        """
        处理短信验证码
        主要用于登录时的短信验证

        Returns:
            str: 验证码，如果超时返回 None
        """
        from ..api.ws import ws_manager

        captcha_result = await ws_manager.send_captcha_request({
            "account_id": account_id,
            "phone": phone,
            "captcha_type": "sms",
            "message": f"请输入发送到 {phone} 的短信验证码",
        }, timeout=settings.CAPTCHA_TIMEOUT)

        return captcha_result.get("code")

    async def solve_image_captcha(self, image_path: Path, captcha_type: str = "text") -> Optional[str]:
        """
        处理图形验证码

        Args:
            image_path: 验证码截图路径
            captcha_type: 验证码类型 (text/image/slider)

        Returns:
            str: 验证码结果
        """
        # 策略1: 推送到前端手动输入
        from ..api.ws import ws_manager

        captcha_result = await ws_manager.send_captcha_request({
            "captcha_type": "image",
            "screenshot_url": str(image_path),
            "message": "请输入图形验证码",
        }, timeout=120)

        code = captcha_result.get("code")
        if code:
            return code

        # 策略2: 第三方打码平台
        if self.CAPTCHA_PLATFORM:
            code = await self._solve_via_platform(image_path, captcha_type)
            if code:
                return code

        logger.warning("验证码处理超时或失败")
        return None

    async def _solve_via_platform(self, image_path: Path, captcha_type: str) -> Optional[str]:
        """
        通过第三方打码平台识别

        TODO: 实际接入打码平台（超级鹰/图鉴等）
        """
        # 示例：超级鹰 API
        # https://www.chaojiying.com/api-23.html

        if not image_path.exists():
            return None

        try:
            # 读取图片并转 base64
            with open(image_path, "rb") as f:
                image_base64 = base64.b64encode(f.read()).decode()

            # TODO: 替换为实际打码平台 API 调用
            # async with httpx.AsyncClient() as client:
            #     response = await client.post(
            #         "https://upload.chaojiying.net/Upload/Processing.php",
            #         data={
            #             "user": "username",
            #             "pass": "password",
            #             "softid": "soft_id",
            #             "codetype": "1902",  # 验证码类型
            #             "file_base64": image_base64,
            #         },
            #     )
            #     result = response.json()
            #     if result.get("err_no") == 0:
            #         return result.get("pic_str")

            return None

        except Exception as e:
            logger.error(f"打码平台调用失败: {e}")
            return None


# 全局单例
captcha_service = CaptchaService()
