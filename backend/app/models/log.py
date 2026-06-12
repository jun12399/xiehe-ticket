"""
运行日志模型
"""
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Text, Enum, ForeignKey
from sqlalchemy.orm import relationship

from ..database import Base

import enum


class LogStatus(str, enum.Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    CAPTCHA_REQUIRED = "captcha_required"


class GrabLog(Base):
    __tablename__ = "grab_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False, index=True)

    status = Column(Enum(LogStatus), default=LogStatus.INFO, nullable=False)
    message = Column(Text, nullable=True)
    screenshot_path = Column(String(500), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # 关联
    task = relationship("Task", back_populates="logs")
    account = relationship("Account", back_populates="logs")

    def __repr__(self):
        return f"<GrabLog(id={self.id}, status={self.status}, created_at={self.created_at})>"
