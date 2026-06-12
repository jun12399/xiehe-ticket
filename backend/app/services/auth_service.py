"""
账号登录认证服务
处理协和医院 APP/小程序的登录流程
"""
import json
from datetime import datetime, timedelta
from typing import Optional

from cryptography.fernet import Fernet
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models.account import Account, AccountStatus


class AuthService:
    """登录认证服务"""

    def __init__(self):
        self._fernet = Fernet(settings.ENCRYPTION_KEY.encode() if len(settings.ENCRYPTION_KEY) == 44
                              else Fernet.generate_key())

    def encrypt_password(self, password: str) -> str:
        """加密密码"""
        return self._fernet.encrypt(password.encode()).decode()

    def decrypt_password(self, encrypted: str) -> str:
        """解密密码"""
        return self._fernet.decrypt(encrypted.encode()).decode()

    async def login(self, account: Account, db: AsyncSession) -> dict:
        """
        执行登录流程

        协和医院典型的登录流程：
        1. 打开登录页面
        2. 输入手机号
        3. 点击获取验证码
        4. 等待用户输入短信验证码（通过 WebSocket 推送到前端）
        5. 提交登录
        6. 保存 Cookie / Token

        Args:
            account: 账号模型实例
            db: 数据库会话

        Returns:
            dict: 登录结果信息
        """
        from ..browser.manager import browser_manager

        account.status = AccountStatus.LOGGING_IN
        await db.flush()

        try:
            browser = await browser_manager.get_browser(account.id)

            # === 登录流程（需要根据协和APP实际页面结构调整） ===

            # Step 1: 导航到登录页
            # TODO: 替换为协和医院实际登录URL
            login_url = "https://example.com/login"
            page = await browser.new_page()
            await page.goto(login_url, wait_until="networkidle")

            # Step 2: 输入手机号
            # TODO: 替换为实际的选择器
            phone_input = await page.wait_for_selector('input[placeholder*="手机号"]', timeout=5000)
            await phone_input.fill(account.phone)

            # Step 3: 点击获取验证码
            # TODO: 替换为实际的选择器
            send_code_btn = await page.wait_for_selector('text=获取验证码', timeout=5000)
            await send_code_btn.click()

            # Step 4: 等待验证码（通过 WebSocket 推送到前端）
            from ..api.ws import ws_manager
            captcha_result = await ws_manager.send_captcha_request({
                "account_id": account.id,
                "phone": account.phone,
                "captcha_type": "sms",
                "message": "请输入短信验证码",
            }, timeout=settings.CAPTCHA_TIMEOUT)

            sms_code = captcha_result.get("code", "")
            if not sms_code:
                raise Exception("未收到验证码输入")

            # Step 5: 输入验证码并提交
            # TODO: 替换为实际的选择器
            code_input = await page.wait_for_selector('input[placeholder*="验证码"]', timeout=5000)
            await code_input.fill(sms_code)

            # 输入密码
            password_decrypted = self.decrypt_password(account.password_encrypted)
            # TODO: 替换为实际的选择器
            pwd_input = await page.wait_for_selector('input[type="password"]', timeout=5000)
            await pwd_input.fill(password_decrypted)

            # 点击登录
            # TODO: 替换为实际的选择器
            login_btn = await page.wait_for_selector('button:has-text("登录")', timeout=5000)
            await login_btn.click()

            # 等待登录完成
            await page.wait_for_timeout(3000)

            # Step 6: 保存会话信息
            cookies = await page.context.cookies()
            account.cookies_json = json.dumps(cookies)
            account.token = "placeholder"  # TODO: 从API响应中提取实际token
            account.session_expire_at = datetime.utcnow() + timedelta(hours=2)
            account.status = AccountStatus.ACTIVE

            await page.close()
            logger.info(f"✅ 登录成功: {account.phone}")

            return {"phone": account.phone, "status": "active"}

        except Exception as e:
            account.status = AccountStatus.INACTIVE
            await db.flush()
            logger.error(f"❌ 登录失败: {account.phone}, error={e}")
            raise

    async def check_session(self, account: Account) -> bool:
        """
        检查账号会话是否有效
        如果过期，返回 False
        """
        if not account.session_expire_at:
            return False
        if account.session_expire_at < datetime.utcnow():
            account.status = AccountStatus.EXPIRED
            return False
        return account.status == AccountStatus.ACTIVE

    async def refresh_session(self, account: Account, db: AsyncSession) -> bool:
        """
        刷新会话（重新登录）
        """
        try:
            await self.login(account, db)
            return True
        except Exception:
            return False


# 全局单例
auth_service = AuthService()
