"""
抢号任务模型
"""
import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Text, Enum, ForeignKey
from sqlalchemy.orm import relationship

from ..database import Base


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    PAUSED = "paused"
    WAITING_CAPTCHA = "waiting_captcha"


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)

    # 目标信息
    dept_name = Column(String(100), nullable=True)  # 科室名称
    doctor_name = Column(String(50), nullable=True)  # 医生名称
    target_date = Column(String(20), nullable=True)  # 目标日期 YYYY-MM-DD
    time_slot = Column(String(50), nullable=True)  # 时段（上午/下午）

    # 调度配置
    schedule_cron = Column(String(100), nullable=False)  # cron 表达式，如 "0 7 * * 1-5"
    time_range_start = Column(String(10), nullable=True)  # 放号开始时间 HH:MM
    time_range_end = Column(String(10), nullable=True)  # 放号结束时间 HH:MM

    # 策略
    retry_count = Column(Integer, default=3)  # 最大重试次数
    retry_interval = Column(Integer, default=5)  # 重试间隔秒数
    poll_interval = Column(Integer, default=2)  # 轮询间隔秒数

    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    last_run_at = Column(DateTime, nullable=True)
    next_run_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # 关联
    account = relationship("Account", back_populates="tasks")
    logs = relationship("GrabLog", back_populates="task", lazy="dynamic")

    def __repr__(self):
        return f"<Task(id={self.id}, name={self.name}, status={self.status})>"
