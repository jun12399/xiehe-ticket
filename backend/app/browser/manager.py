"""
Playwright 浏览器池管理器
每个账号维护独立的浏览器上下文（隔离Cookie/Storage）
"""
import asyncio
import json
from pathlib import Path
from typing import Dict, Optional

from loguru import logger
from playwright.async_api import async_playwright, Browser, BrowserContext

from ..config import settings


class BrowserManager:
    """
    浏览器实例管理器

    功能：
    - 浏览器实例池（单例 Browser）
    - 每个账号独立 BrowserContext（隔离Cookie/LocalStorage）
    - 自动持久化会话状态
    - 反检测配置
    """

    def __init__(self):
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._contexts: Dict[int, BrowserContext] = {}  # account_id -> BrowserContext
        self._lock = asyncio.Lock()
        self._session_dir = Path("data/browser_sessions")
        self._session_dir.mkdir(parents=True, exist_ok=True)

    async def _ensure_browser(self) -> Browser:
        """确保浏览器实例存在"""
        if self._browser is None or not self._browser.is_connected():
            async with self._lock:
                if self._browser is None or not self._browser.is_connected():
                    self._playwright = await async_playwright().start()
                    self._browser = await self._playwright.chromium.launch(
                        headless=settings.BROWSER_HEADLESS,
                        slow_mo=settings.BROWSER_SLOW_MO,
                        args=[
                            "--disable-blink-features=AutomationControlled",
                            "--no-sandbox",
                            "--disable-dev-shm-usage",
                            "--disable-gpu",
                            "--window-size=1920,1080",
                        ],
                    )
                    logger.info("🌐 浏览器已启动")
        return self._browser

    async def get_browser(self, account_id: int) -> BrowserContext:
        """
        获取指定账号的浏览器上下文

        每个账号独立的上下文，Cookie/Storage 隔离
        自动恢复上一次的会话状态

        Args:
            account_id: 账号ID

        Returns:
            BrowserContext: 该账号专属的浏览器上下文
        """
        browser = await self._ensure_browser()

        # 如果已有上下文且活跃，直接返回
        if account_id in self._contexts:
            ctx = self._contexts[account_id]
            try:
                # 检查上下文是否仍然有效
                _ = ctx.pages
                return ctx
            except Exception:
                # 上下文已失效，重新创建
                del self._contexts[account_id]

        # 创建新上下文（反检测配置）
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent=(
                "Mozilla/5.0 (Linux; Android 13; SM-S9080) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Mobile Safari/537.36"
            ),
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
            permissions=["geolocation"],
            geolocation={"latitude": 39.9042, "longitude": 116.4074},  # 北京坐标
        )

        # 注入反检测脚本
        await context.add_init_script("""
            // 覆盖 navigator.webdriver 属性
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            // 覆盖 chrome 对象
            window.chrome = {
                runtime: {},
            };
            // 覆盖权限查询
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
            );
        """)

        # 恢复上一次的会话
        session_file = self._session_dir / f"account_{account_id}.json"
        if session_file.exists():
            try:
                with open(session_file, "r") as f:
                    storage_state = json.load(f)
                await context.add_cookies(storage_state.get("cookies", []))
                logger.debug(f"恢复会话: account_id={account_id}")
            except Exception as e:
                logger.warning(f"恢复会话失败: {e}")

        self._contexts[account_id] = context
        return context

    async def save_session(self, account_id: int):
        """保存账号的浏览器会话状态"""
        if account_id not in self._contexts:
            return

        try:
            context = self._contexts[account_id]
            storage_state = await context.storage_state()
            session_file = self._session_dir / f"account_{account_id}.json"
            with open(session_file, "w") as f:
                json.dump(storage_state, f, ensure_ascii=False, indent=2)
            logger.debug(f"保存会话: account_id={account_id}")
        except Exception as e:
            logger.warning(f"保存会话失败: {e}")

    async def close_context(self, account_id: int):
        """关闭指定账号的浏览器上下文"""
        if account_id in self._contexts:
            # 先保存会话
            await self.save_session(account_id)
            try:
                await self._contexts[account_id].close()
            except Exception:
                pass
            del self._contexts[account_id]

    async def close_all(self):
        """关闭所有浏览器资源"""
        # 保存所有会话
        for account_id in list(self._contexts.keys()):
            await self.close_context(account_id)

        if self._browser:
            try:
                await self._browser.close()
            except Exception:
                pass
            self._browser = None

        if self._playwright:
            try:
                await self._playwright.stop()
            except Exception:
                pass
            self._playwright = None

        logger.info("🌐 浏览器已关闭")


# 全局单例
browser_manager = BrowserManager()
