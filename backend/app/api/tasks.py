"""
抢号任务管理 API
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

from ..database import get_db
from ..models.task import Task, TaskStatus
from ..models.account import Account
from ..scheduler.engine import scheduler_engine

router = APIRouter()


# --- Schema ---

class TaskCreate(BaseModel):
    account_id: int = Field(..., description="关联账号ID")
    name: str = Field(..., description="任务名称")
    dept_name: Optional[str] = Field(None, description="目标科室")
    doctor_name: Optional[str] = Field(None, description="目标医生")
    target_date: Optional[str] = Field(None, description="目标日期 YYYY-MM-DD")
    time_slot: Optional[str] = Field(None, description="时段（上午/下午）")
    schedule_cron: str = Field("0 7 * * 1-5", description="Cron 表达式")
    time_range_start: Optional[str] = Field(None, description="放号开始时间 HH:MM")
    time_range_end: Optional[str] = Field(None, description="放号结束时间 HH:MM")
    retry_count: int = Field(3, description="最大重试次数")
    retry_interval: int = Field(5, description="重试间隔秒数")
    poll_interval: int = Field(2, description="轮询间隔秒数")


class TaskUpdate(BaseModel):
    name: Optional[str] = None
    dept_name: Optional[str] = None
    doctor_name: Optional[str] = None
    target_date: Optional[str] = None
    time_slot: Optional[str] = None
    schedule_cron: Optional[str] = None
    time_range_start: Optional[str] = None
    time_range_end: Optional[str] = None
    retry_count: Optional[int] = None
    retry_interval: Optional[int] = None
    poll_interval: Optional[int] = None
    status: Optional[TaskStatus] = None


class TaskResponse(BaseModel):
    id: int
    account_id: int
    name: str
    dept_name: Optional[str]
    doctor_name: Optional[str]
    target_date: Optional[str]
    time_slot: Optional[str]
    schedule_cron: str
    time_range_start: Optional[str]
    time_range_end: Optional[str]
    retry_count: int
    retry_interval: int
    poll_interval: int
    status: TaskStatus
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Routes ---

@router.post("", response_model=TaskResponse, status_code=201)
async def create_task(data: TaskCreate, db: AsyncSession = Depends(get_db)):
    """创建抢号任务"""
    # 验证账号存在
    result = await db.execute(select(Account).where(Account.id == data.account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=400, detail="账号不存在")

    task = Task(**data.model_dump(), status=TaskStatus.PENDING)
    db.add(task)
    await db.flush()
    await db.refresh(task)

    # 注册到调度器
    if task.status == TaskStatus.PENDING:
        await scheduler_engine.add_task(task)

    return task


@router.get("", response_model=List[TaskResponse])
async def list_tasks(
    status: Optional[TaskStatus] = None,
    account_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
):
    """获取任务列表"""
    query = select(Task)
    if status:
        query = query.where(Task.status == status)
    if account_id:
        query = query.where(Task.account_id == account_id)
    query = query.order_by(Task.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """获取单个任务详情"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    data: TaskUpdate,
    db: AsyncSession = Depends(get_db),
):
    """更新任务"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(task, key, value)

    await db.flush()
    await db.refresh(task)

    # 更新调度器中的任务
    await scheduler_engine.update_task(task)

    return task


@router.delete("/{task_id}")
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """删除任务"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 从调度器移除
    await scheduler_engine.remove_task(task)

    await db.delete(task)
    return {"detail": "任务已删除"}


@router.post("/{task_id}/trigger")
async def trigger_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """手动触发一次任务执行"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task.status == TaskStatus.RUNNING:
        raise HTTPException(status_code=400, detail="任务正在运行中")

    # 异步执行
    scheduler_engine.execute_now(task)
    return {"detail": "任务已触发，请查看日志"}
