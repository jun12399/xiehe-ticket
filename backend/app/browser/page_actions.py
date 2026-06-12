"""
页面操作封装
提供反检测的页面交互方法（模拟人类操作）
"""
import random
import asyncio
from typing import Optional

from playwright.async_api import Page, ElementHandle
from loguru import logger


class PageActions:
    """页面操作工具类 — 模拟人类操作以降低被检测风险"""

    @staticmethod
    async def random_delay(min_ms: int = 200, max_ms: int = 800):
        """随机延迟，模拟人类思考时间"""
        delay = random.randint(min_ms, max_ms) / 1000
        await asyncio.sleep(delay)

    @staticmethod
    async def human_click(page: Page, selector: str, timeout: int = 10000):
        """
        模拟人类点击：先移动鼠标到元素附近 → 小幅偏移 → 点击
        """
        element = await page.wait_for_selector(selector, timeout=timeout)
        if not element:
            raise Exception(f"元素未找到: {selector}")

        box = await element.bounding_box()
        if box:
            # 在元素内随机位置点击（模拟不准确定位）
            x = box["x"] + random.uniform(box["width"] * 0.2, box["width"] * 0.8)
            y = box["y"] + random.uniform(box["height"] * 0.2, box["height"] * 0.8)
            await page.mouse.move(x, y)
            await PageActions.random_delay(50, 150)
            await page.mouse.click(x, y)
        else:
            # 降级：直接点击
            await element.click()

        await PageActions.random_delay()

    @staticmethod
    async def human_type(page: Page, selector: str, text: str, timeout: int = 10000):
        """
        模拟人类输入：逐字符输入，每个字符间有随机间隔
        """
        element = await page.wait_for_selector(selector, timeout=timeout)
        if not element:
            raise Exception(f"元素未找到: {selector}")

        await element.click()
        await PageActions.random_delay(100, 300)

        # 清空已有内容
        await element.fill("")

        # 逐字符输入
        for char in text:
            await element.type(char, delay=random.randint(50, 200))

        await PageActions.random_delay()

    @staticmethod
    async def human_scroll(page: Page, distance: Optional[int] = None):
        """
        模拟人类滚动
        """
        if distance is None:
            distance = random.randint(200, 600)

        # 分段滚动
        steps = random.randint(3, 6)
        step_distance = distance // steps

        for _ in range(steps):
            await page.mouse.wheel(0, step_distance + random.randint(-20, 20))
            await PageActions.random_delay(30, 100)

    @staticmethod
    async def safe_wait(page: Page, selector: str, timeout: int = 10000,
                        state: str = "visible") -> Optional[ElementHandle]:
        """
        安全等待元素出现，带超时处理
        """
        try:
            return await page.wait_for_selector(selector, timeout=timeout, state=state)
        except Exception:
            return None

    @staticmethod
    async def take_debug_screenshot(page: Page, name: str = "debug"):
        """调试截图"""
        from pathlib import Path
        from datetime import datetime

        screenshot_dir = Path("data/screenshots")
        screenshot_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filepath = screenshot_dir / f"{name}_{timestamp}.png"
        await page.screenshot(path=str(filepath))
        logger.debug(f"截图已保存: {filepath}")
        return str(filepath)


# 全局单例
page_actions = PageActions()
