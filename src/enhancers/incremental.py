"""增量更新模块 — 支持白天多次抓取追加"""

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from src.utils.logger import get_logger

logger = get_logger()


class IncrementalUpdater:
    """增量更新管理器

    白天每2-3小时增量抓取，追加到当天 JSON
    最终HTML可随时打开看"到目前为止"的新闻
    """

    def __init__(self, output_dir: str, date_str: Optional[str] = None):
        self.output_dir = output_dir
        tz = timezone(timedelta(hours=8))
        now = datetime.now(tz)
        self.date_str = date_str or now.strftime("%Y-%m-%d")
        self.json_path = Path(output_dir) / "json" / f"{self.date_str}.json"

    def load_existing(self) -> Optional[dict]:
        """加载当天已有数据（若有）"""
        if self.json_path.exists():
            try:
                return json.loads(self.json_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError) as e:
                logger.warning(f"增量加载失败: {e}")
                return None
        return None

    def merge_new_items(self, existing_data: dict, new_data: dict) -> dict:
        """将新数据合并到已有数据中

        去重策略：已有的 URL 不重复添加
        """
        if not existing_data:
            return new_data

        # 收集已有 URL
        existing_urls: set[str] = set()
        for cat in existing_data.get("categories", {}).values():
            for sub in cat.get("subcategories", {}).values():
                for item in sub.get("items", []):
                    if item.get("url"):
                        existing_urls.add(item["url"])

        # 合并新条目
        for cat_key, new_cat in new_data.get("categories", {}).items():
            if cat_key not in existing_data.get("categories", {}):
                existing_data.setdefault("categories", {})[cat_key] = new_cat
                continue

            for sub_name, new_sub in new_cat.get("subcategories", {}).items():
                if sub_name not in existing_data["categories"][cat_key].get("subcategories", {}):
                    existing_data["categories"][cat_key].setdefault("subcategories", {})[sub_name] = new_sub
                    continue

                existing_sub = existing_data["categories"][cat_key]["subcategories"][sub_name]
                existing_items = existing_sub.setdefault("items", [])
                new_items = new_sub.get("items", [])

                for item in new_items:
                    if item.get("url") and item["url"] not in existing_urls:
                        existing_items.append(item)
                        existing_urls.add(item["url"])

                # 更新计数
                existing_sub["count"] = len(existing_items)

            # 更新分类总数
            existing_data["categories"][cat_key]["total_count"] = sum(
                sub.get("count", 0)
                for sub in existing_data["categories"][cat_key].get("subcategories", {}).values()
            )

        # 更新元数据
        existing_data["total_count"] = sum(
            cat.get("total_count", 0)
            for cat in existing_data.get("categories", {}).values()
        )
        existing_data["generated_at"] = datetime.now(
            timezone(timedelta(hours=8))
        ).strftime("%H:%M")

        logger.info(f"增量合并完成: 总计 {existing_data['total_count']} 条")
        return existing_data

    def should_fetch_now(self, schedule_hours: list[int]) -> bool:
        """判断当前时间是否需要增量抓取"""
        tz = timezone(timedelta(hours=8))
        current_hour = datetime.now(tz).hour
        return current_hour in schedule_hours

    def get_next_fetch_hour(self, schedule_hours: list[int]) -> Optional[int]:
        """获取下一个计划抓取时间"""
        tz = timezone(timedelta(hours=8))
        current_hour = datetime.now(tz).hour
        for h in sorted(schedule_hours):
            if h > current_hour:
                return h
        return None
