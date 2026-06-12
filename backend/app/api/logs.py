"""
运行日志 API
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from ..database import get_db
from ..models.log import GrabLog, LogStatus

router = APIRouter()


class LogResponse(BaseModel):
    id: int
    task_id: int
    account_id: int
    status: LogStatus
    message: Optional[str]
    screenshot_path: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class LogListResponse(BaseModel):
    total: int
    items: List[LogResponse]


@router.get("", response_model=LogListResponse)
async def list_logs(
    task_id: Optional[int] = Query(None, description="按任务ID筛选"),
    account_id: Optional[int] = Query(None, description="按账号ID筛选"),
    status: Optional[LogStatus] = Query(None, description="按状态筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: AsyncSession = Depends(get_db),
):
    """获取日志列表（分页）"""
    query = select(GrabLog)

    if task_id:
        query = query.where(GrabLog.task_id == task_id)
    if account_id:
        query = query.where(GrabLog.account_id == account_id)
    if status:
        query = query.where(GrabLog.status == status)

    # 总数
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # 分页
    query = query.order_by(GrabLog.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    items = result.scalars().all()

    return LogListResponse(total=total, items=items)


@router.get("/{log_id}", response_model=LogResponse)
async def get_log(log_id: int, db: AsyncSession = Depends(get_db)):
    """获取单条日志详情"""
    result = await db.execute(select(GrabLog).where(GrabLog.id == log_id))
    log = result.scalar_one_or_none()
    if not log:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="日志不存在")
    return log


@router.delete("")
async def clear_logs(
    task_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """清空日志"""
    from sqlalchemy import delete
    query = delete(GrabLog)
    if task_id:
        query = query.where(GrabLog.task_id == task_id)
    result = await db.execute(query)
    await db.flush()
    return {"detail": f"已清空 {result.rowcount} 条日志"}
