"""
核心抢号服务
实现协和医院自动挂号的完整流程
"""
import asyncio
import json
from datetime import datetime
from typing import Optional

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.account import Account
from ..models.task import Task, TaskStatus
from ..models.log import GrabLog, LogStatus
from ..browser.manager import browser_manager


class GrabService:
    """抢号核心服务"""

    # === 配置常量（需根据协和医院实际页面结构调整） ===
    APPOINTMENT_URL = "https://example.com/appointment"  # TODO: 替换为实际挂号页面URL
    MAX_RETRY_COUNT = 5
    DEFAULT_POLL_INTERVAL = 2  # 秒

    async def execute(self, task: Task, db: AsyncSession) -> dict:
        """
        执行抢号任务

        Args:
            task: 任务模型实例
            db: 数据库会话

        Returns:
            dict: 抢号结果

        Raises:
            Exception: 抢号失败
        """
        # 获取关联账号
        account = task.account if task.account else None
        if not account:
            # 手动查询
            from sqlalchemy import select
            result = await db.execute(select(Account).where(Account.id == task.account_id))
            account = result.scalar_one_or_none()
            if not account:
                raise Exception(f"账号不存在: {task.account_id}")

        # 检查账号登录状态
        from .auth_service import auth_service
        if not await auth_service.check_session(account):
            logger.info(f"账号会话已过期，重新登录: {account.phone}")
            await auth_service.refresh_session(account, db)

        # 获取浏览器实例
        browser = await browser_manager.get_browser(account.id)
        page = await browser.new_page()

        try:
            # === Phase 1: 导航 + 选择 ===
            await self._log(db, task, account, LogStatus.INFO, "📍 正在打开挂号页面...")
            await page.goto(self.APPOINTMENT_URL, wait_until="networkidle")

            # 恢复登录态
            if account.cookies_json:
                cookies = json.loads(account.cookies_json)
                await page.context.add_cookies(cookies)

            # 选择科室
            if task.dept_name:
                await self._log(db, task, account, LogStatus.INFO, f"🔍 选择科室: {task.dept_name}")
                await self._select_department(page, task.dept_name)

            # 选择医生
            if task.doctor_name:
                await self._log(db, task, account, LogStatus.INFO, f"👨‍⚕️ 选择医生: {task.doctor_name}")
                await self._select_doctor(page, task.doctor_name)

            # 选择日期
            if task.target_date:
                await self._log(db, task, account, LogStatus.INFO, f"📅 选择日期: {task.target_date}")
                await self._select_date(page, task.target_date)

            # 选择时段
            if task.time_slot:
                await self._log(db, task, account, LogStatus.INFO, f"🕐 选择时段: {task.time_slot}")
                await self._select_time_slot(page, task.time_slot)

            # === Phase 2: 轮询号源 + 提交 ===
            await self._log(db, task, account, LogStatus.INFO, "⏳ 开始轮询号源...")

            retry_count = min(task.retry_count, self.MAX_RETRY_COUNT)
            poll_interval = task.poll_interval or self.DEFAULT_POLL_INTERVAL

            for attempt in range(1, retry_count + 1):
                await self._log(db, task, account, LogStatus.INFO, f"🔄 第 {attempt}/{retry_count} 次尝试...")

                try:
                    # 检查号源
                    has_available = await self._check_availability(page)
                    if has_available:
                        await self._log(db, task, account, LogStatus.INFO, "🎯 发现可用号源！正在提交...")

                        # 处理可能的图形验证码
                        captcha_handled = await self._handle_captcha(page, db, task, account)
                        if not captcha_handled:
                            continue

                        # 提交预约
                        success = await self._submit_appointment(page)
                        if success:
                            await self._log(db, task, account, LogStatus.SUCCESS, "✅ 预约提交成功！")
                            await page.close()
                            return {
                                "task_id": task.id,
                                "status": "success",
                                "dept": task.dept_name,
                                "doctor": task.doctor_name,
                                "date": task.target_date,
                                "time_slot": task.time_slot,
                            }

                    else:
                        await self._log(db, task, account, LogStatus.INFO, f"暂无号源，等待 {poll_interval} 秒后重试...")
                        await asyncio.sleep(poll_interval)
                        # 刷新页面
                        await page.reload(wait_until="networkidle")

                except Exception as e:
                    await self._log(db, task, account, LogStatus.WARNING, f"第 {attempt} 次尝试异常: {e}")

            # 全部重试失败
            raise Exception(f"经过 {retry_count} 次尝试未能抢到号源")

        except Exception as e:
            await page.close()
            raise

        finally:
            # 确保浏览器上下文不泄漏
            try:
                await page.close()
            except Exception:
                pass

    async def _select_department(self, page, dept_name: str):
        """选择科室"""
        # TODO: 根据协和APP实际页面调整选择器
        try:
            # 等待科室列表加载
            await page.wait_for_selector(".dept-list", timeout=5000)
            # 点击目标科室
            dept_selector = f'text={dept_name}'
            await page.click(dept_selector)
            await page.wait_for_timeout(500)
        except Exception as e:
            logger.warning(f"选择科室失败: {e}")
            # 截图用于调试
            await page.screenshot(path=f"debug_dept_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.png")

    async def _select_doctor(self, page, doctor_name: str):
        """选择医生"""
        # TODO: 根据协和APP实际页面调整选择器
        try:
            await page.wait_for_selector(".doctor-list", timeout=5000)
            doctor_selector = f'text={doctor_name}'
            await page.click(doctor_selector)
            await page.wait_for_timeout(500)
        except Exception as e:
            logger.warning(f"选择医生失败: {e}")

    async def _select_date(self, page, target_date: str):
        """选择日期"""
        # TODO: 根据协和APP实际页面调整选择器
        try:
            date_selector = f'[data-date="{target_date}"]'
            await page.click(date_selector)
            await page.wait_for_timeout(500)
        except Exception:
            # 尝试文本匹配
            try:
                await page.click(f'text={target_date}')
            except Exception as e:
                logger.warning(f"选择日期失败: {e}")

    async def _select_time_slot(self, page, time_slot: str):
        """选择时段（上午/下午）"""
        # TODO: 根据协和APP实际页面调整选择器
        try:
            await page.click(f'text={time_slot}')
            await page.wait_for_timeout(500)
        except Exception as e:
            logger.warning(f"选择时段失败: {e}")

    async def _check_availability(self, page) -> bool:
        """
        检查号源是否可用

        Returns:
            bool: 是否有可用号源
        """
        # TODO: 根据协和APP实际页面调整检测逻辑
        try:
            # 检查是否有可预约的按钮或标识
            available_btn = await page.query_selector('button:has-text("预约"):not([disabled])')
            if available_btn:
                return True

            # 检查"已满"或"无号"标识
            full_text = await page.query_selector('text=/已满|无号|约满/')
            if full_text:
                return False

            # 默认尝试查找
            return available_btn is not None

        except Exception as e:
            logger.warning(f"检查号源异常: {e}")
            return False

    async def _handle_captcha(self, page, db, task, account) -> bool:
        """
        处理图形验证码
        截图 → 推送到前端 → 等待用户输入

        Returns:
            bool: 是否成功处理验证码
        """
        try:
            # 检测是否有验证码元素
            captcha_img = await page.query_selector('img.captcha, img.verify-code, .captcha img')
            if not captcha_img:
                return True  # 无验证码，无需处理

            # 截图
            from pathlib import Path
            screenshot_dir = Path("data/captcha")
            screenshot_dir.mkdir(parents=True, exist_ok=True)
            screenshot_path = screenshot_dir / f"captcha_{task.id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.png"

            await captcha_img.screenshot(path=str(screenshot_path))

            await self._log(
                db, task, account, LogStatus.CAPTCHA_REQUIRED,
                f"需要输入图形验证码，截图: {screenshot_path}"
            )

            # 推送到前端等待输入
            from ..api.ws import ws_manager
            captcha_result = await ws_manager.send_captcha_request({
                "account_id": account.id,
                "task_id": task.id,
                "captcha_type": "image",
                "screenshot_url": f"/static/captcha/{screenshot_path.name}",
                "message": "请输入图形验证码",
            }, timeout=120)

            code = captcha_result.get("code", "")
            if code:
                captcha_input = await page.query_selector('input.captcha-input, input.verify-input')
                if captcha_input:
                    await captcha_input.fill(code)
                    await page.click('button:has-text("确认"), button:has-text("提交")')
                    await page.wait_for_timeout(1000)
                    return True

            return False

        except Exception as e:
            logger.warning(f"验证码处理异常: {e}")
            return True  # 不阻断流程

    async def _submit_appointment(self, page) -> bool:
        """
        提交预约申请

        Returns:
            bool: 是否提交成功
        """
        # TODO: 根据协和APP实际页面调整提交逻辑
        try:
            # 点击预约按钮
            submit_btn = await page.wait_for_selector(
                'button:has-text("预约"):not([disabled]), button:has-text("确认预约")',
                timeout=5000
            )
            await submit_btn.click()

            # 等待结果
            await page.wait_for_timeout(3000)

            # 检查成功提示
            success = await page.query_selector('text=/预约成功|挂号成功|操作成功/')
            if success:
                return True

            # 检查失败提示
            fail = await page.query_selector('text=/失败|已满|超时/')
            if fail:
                logger.warning(f"预约提交失败: {await fail.text_content()}")
                return False

            return success is not None

        except Exception as e:
            logger.error(f"提交预约异常: {e}")
            return False

    async def _log(self, db: AsyncSession, task: Task, account: Account,
                   status: LogStatus, message: str):
        """记录日志到数据库"""
        log_entry = GrabLog(
            task_id=task.id,
            account_id=account.id,
            status=status,
            message=message,
        )
        db.add(log_entry)
        await db.flush()

        # 推送到 WebSocket
        from ..api.ws import ws_manager
        await ws_manager.notify_log({
            "task_id": task.id,
            "account_id": account.id,
            "status": status.value,
            "message": message,
            "created_at": datetime.utcnow().isoformat(),
        })


# 全局单例
grab_service = GrabService()
