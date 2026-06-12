"""
应用配置管理
支持环境变量 + YAML 配置文件两种方式
"""
import os
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel


class Settings(BaseModel):
    """应用全局配置"""
    # 基础路径
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_DIR: Path = BASE_DIR / "data"

    # 数据库
    DATABASE_URL: str = f"sqlite+aiosqlite:///{DATA_DIR / 'xiehe.db'}"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # 服务
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # 安全
    SECRET_KEY: str = "change-me-in-production-xiehe-ticket-secret"
    ENCRYPTION_KEY: str = "xiehe-ticket-fernet-key-change-me"

    # 浏览器
    BROWSER_HEADLESS: bool = True
    BROWSER_SLOW_MO: int = 200  # 操作间隔毫秒，模拟人类操作

    # 验证码
    CAPTCHA_TIMEOUT: int = 120  # 验证码等待超时秒数

    # 通知
    WECOM_WEBHOOK_URL: Optional[str] = None  # 企业微信机器人
    SERVER_CHAN_KEY: Optional[str] = None  # Server酱 Key

    # 日志
    LOG_LEVEL: str = "INFO"
    LOG_DIR: Path = BASE_DIR / "logs"

    class Config:
        extra = "allow"


def load_config(config_file: Optional[str] = None) -> Settings:
    """加载配置：YAML 文件优先，环境变量覆盖"""
    load_dotenv()

    settings = Settings()

    # 尝试加载 YAML 配置文件
    if config_file:
        config_path = Path(config_file)
    else:
        config_path = Path(os.getenv("CONFIG_FILE", settings.BASE_DIR / "config.yaml"))

    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            yaml_config = yaml.safe_load(f)
            if yaml_config:
                for key, value in yaml_config.items():
                    if hasattr(settings, key.upper()):
                        setattr(settings, key.upper(), value)

    # 环境变量覆盖
    for field_name in settings.model_fields:
        env_value = os.getenv(field_name)
        if env_value is not None:
            setattr(settings, field_name, env_value)

    # 确保必要目录存在
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    settings.LOG_DIR.mkdir(parents=True, exist_ok=True)

    return settings


# 全局单例
settings = load_config()
