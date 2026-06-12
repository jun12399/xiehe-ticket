"""
账号模型
"""
import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Text, Enum
from sqlalchemy.orm import relationship

from ..database import Base


class AccountStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    EXPIRED = "expired"
    LOGGING_IN = "logging_in"


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    password_encrypted = Column(Text, nullable=False)  # Fernet 加密
    patient_name = Column(String(50), nullable=True)
    patient_id_card = Column(String(18), nullable=True)

    # 会话信息
    cookies_json = Column(Text, nullable=True)
    token = Column(Text, nullable=True)
    session_expire_at = Column(DateTime, nullable=True)

    status = Column(Enum(AccountStatus), default=AccountStatus.INACTIVE, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # 关联
    tasks = relationship("Task", back_populates="account", lazy="dynamic")
    logs = relationship("GrabLog", back_populates="account", lazy="dynamic")

    def __repr__(self):
        return f"<Account(id={self.id}, phone={self.phone}, status={self.status})>"
