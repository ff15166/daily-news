"""存储模块 — JSON 原子写入与清理"""

import json
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from src.utils.logger import get_logger

logger = get_logger()


def store_json(data: dict, output_dir: str, date_str: str) -> Path:
    """原子写入 JSON 文件

    先写临时文件，再 os.replace() 原子替换

    Args:
        data: 要写入的数据
        output_dir: 输出根目录
        date_str: 日期字符串 YYYY-MM-DD

    Returns:
        写入的文件路径
    """
    json_dir = Path(output_dir) / "json"
    json_dir.mkdir(parents=True, exist_ok=True)
    target_path = json_dir / f"{date_str}.json"

    # 临时文件
    tmp_path = target_path.with_suffix(".tmp")
    tmp_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 原子替换
    os.replace(str(tmp_path), str(target_path))
    logger.info(f"数据写入: {target_path}")
    return target_path


def load_json(output_dir: str, date_str: str) -> Optional[dict]:
    """加载指定日期的 JSON 数据"""
    json_path = Path(output_dir) / "json" / f"{date_str}.json"
    if not json_path.exists():
        return None
    try:
        return json.loads(json_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        logger.error(f"JSON 加载失败 {json_path}: {e}")
        return None


def load_previous_day_json(output_dir: str) -> Optional[dict]:
    """加载前一天的 JSON（用于跨天去重）"""
    tz = timezone(timedelta(hours=8))
    yesterday = (datetime.now(tz) - timedelta(days=1)).strftime("%Y-%m-%d")
    return load_json(output_dir, yesterday)


def cleanup_old_files(output_dir: str, keep_days: int = 30):
    """清理超过 keep_days 天的旧 JSON/HTML/MD 文件"""
    tz = timezone(timedelta(hours=8))
    cutoff = datetime.now(tz) - timedelta(days=keep_days)
    removed = 0

    for subdir in ["json", "html", "md"]:
        dir_path = Path(output_dir) / subdir
        if not dir_path.exists():
            continue

        for file in dir_path.iterdir():
            if not file.is_file():
                continue
            try:
                date_str = file.stem
                file_date = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=tz)
                if file_date < cutoff:
                    file.unlink()
                    removed += 1
                    logger.info(f"清理旧文件: {file}")
            except ValueError:
                continue  # 非日期命名的文件跳过

    if removed:
        logger.info(f"清理完成: 共删除 {removed} 个旧文件")


def ensure_dirs(output_dir: str):
    """确保输出目录存在"""
    for subdir in ["json", "html", "md"]:
        Path(output_dir, subdir).mkdir(parents=True, exist_ok=True)
