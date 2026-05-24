"""日志模块 — 文件轮转 + 控制台输出"""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logger(log_dir: str = "logs", level: str = "INFO", name: str = "daily-news") -> logging.Logger:
    """配置并返回日志器

    Args:
        log_dir: 日志目录路径
        level: 日志级别 (DEBUG|INFO|WARNING|ERROR)
        name: 日志器名称

    Returns:
        配置好的 logging.Logger 实例
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # 避免重复添加 handler
    if logger.handlers:
        return logger

    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    # 文件日志: 最大 10MB, 保留 7 天
    file_handler = RotatingFileHandler(
        str(log_path / "daily-news.log"),
        maxBytes=10 * 1024 * 1024,
        backupCount=7,
        encoding="utf-8",
    )
    file_handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))

    # 控制台日志
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    ))

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger


def get_logger(name: str = "daily-news") -> logging.Logger:
    """获取已配置的日志器"""
    return logging.getLogger(name)
