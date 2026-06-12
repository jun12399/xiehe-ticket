"""
APScheduler 任务调度引擎
管理定时抢号任务的调度、执行和生命周期
"""
import asyncio
from datetime import datetime
from typing import Dict, Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.memory import MemoryJobStore
from loguru import logger

from ..models.task import Task, TaskStatus
from ..models.log import GrabLog, LogStatus
from ..services.grab_service import grab_service


class SchedulerEngine:
    """抢号任务调度引擎"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler(
            jobstores={"default": MemoryJobStore()},
            timezone="Asia/Shanghai",
        )
        self._job_map: Dict[int, str] = {}  # task_id -> job_id

    def start(self):
        """启动调度器"""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("📅 调度器已启动")

    def shutdown(self):
        """关闭调度器"""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("📅 调度器已关闭")

    async def add_task(self, task: Task) -> bool:
        """添加定时任务"""
        if task.id in self._job_map:
            await self.remove_task(task)

        if task.status != TaskStatus.PENDING:
            return False

        try:
            # 解析 cron 表达式
            cron_parts = task.schedule_cron.strip().split()
            if len(cron_parts) != 5:
                logger.error(f"无效的 cron 表达式: {task.schedule_cron}")
                return False

            trigger = CronTrigger(
                minute=cron_parts[0],
                hour=cron_parts[1],
                day=cron_parts[2],
                month=cron_parts[3],
                day_of_week=cron_parts[4],
                timezone="Asia/Shanghai",
            )

            job = self.scheduler.add_job(
                self._execute_task,
                trigger=trigger,
                args=[task.id],
                id=f"task_{task.id}",
                name=task.name,
                replace_existing=True,
            )

            self._job_map[task.id] = job.id
            logger.info(f"✅ 任务已注册: {task.name} (id={task.id}, cron={task.schedule_cron})")
            return True

        except Exception as e:
            logger.error(f"注册任务失败: {e}")
            return False

    async def update_task(self, task: Task) -> bool:
        """更新调度任务"""
        # 先移除旧的
        await self.remove_task(task)

        # 如果任务仍在等待状态，重新注册
        if task.status == TaskStatus.PENDING:
            return await self.add_task(task)

        return True

    async def remove_task(self, task: Task) -> None:
        """移除调度任务"""
        if task.id in self._job_map:
            job_id = self._job_map.pop(task.id)
            try:
                self.scheduler.remove_job(job_id)
            except Exception:
                pass

    def execute_now(self, task: Task):
        """立即执行任务（手动触发）"""
        self.scheduler.add_job(
            self._execute_task,
            args=[task.id],
            id=f"task_manual_{task.id}_{datetime.utcnow().timestamp()}",
            name=f"{task.name} (手动)",
        )
        logger.info(f"⚡ 手动触发任务: {task.name}")

    async def _execute_task(self, task_id: int):
        """
        执行抢号任务的核心逻辑
        由调度器在指定时间触发
        """
        from ..database import async_session_factory
        from sqlalchemy import select

        async with async_session_factory() as db:
            result = await db.execute(select(Task).where(Task.id == task_id))
            task = result.scalar_one_or_none()

            if not task:
                logger.error(f"任务不存在: {task_id}")
                return

            if task.status == TaskStatus.PAUSED:
                logger.info(f"任务已暂停，跳过: {task.name}")
                return

            # 更新状态为运行中
            task.status = TaskStatus.RUNNING
            task.last_run_at = datetime.utcnow()
            await db.flush()

            # 记录开始日志
            log_entry = GrabLog(
                task_id=task.id,
                account_id=task.account_id,
                status=LogStatus.INFO,
                message=f"🚀 任务开始执行: {task.name}",
            )
            db.add(log_entry)
            await db.flush()

            try:
                # 执行抢号
                result_data = await grab_service.execute(task, db)

                task.status = TaskStatus.SUCCESS
                log_entry = GrabLog(
                    task_id=task.id,
                    account_id=task.account_id,
                    status=LogStatus.SUCCESS,
                    message=f"✅ 抢号成功: {result_data}",
                )
                db.add(log_entry)
                logger.info(f"✅ 抢号成功: task={task.name}")

                # 发送通知
                from ..services.notify_service import notify_service
                await notify_service.send_success_notification(task, result_data)

            except Exception as e:
                task.status = TaskStatus.FAILED
                log_entry = GrabLog(
                    task_id=task.id,
                    account_id=task.account_id,
                    status=LogStatus.ERROR,
                    message=f"❌ 抢号失败: {str(e)}",
                )
                db.add(log_entry)
                logger.error(f"❌ 抢号失败: task={task.name}, error={e}")

                # 发送失败通知
                from ..services.notify_service import notify_service
                await notify_service.send_failure_notification(task, str(e))

            # 更新任务下次运行时间
            if task.id in self._job_map:
                job = self.scheduler.get_job(self._job_map.get(task.id))
                if job and job.next_run_time:
                    task.next_run_at = job.next_run_time

            await db.flush()

            # 推送 WebSocket 更新
            from ..api.ws import ws_manager
            await ws_manager.notify_task_update(task.id, task.status.value)


# 全局单例
scheduler_engine = SchedulerEngine()
