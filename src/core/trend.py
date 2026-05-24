"""热点趋势模块 — 跨天标签频率对比"""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional


def load_day_tags(output_dir: str, date_str: str) -> dict[str, int]:
    """加载某天的标签统计"""
    json_path = Path(output_dir) / "json" / f"{date_str}.json"
    if not json_path.exists():
        return {}

    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}

    tag_counts: dict[str, int] = {}
    for cat in data.get("categories", {}).values():
        for sub in cat.get("subcategories", {}).values():
            for item in sub.get("items", []):
                for tag in item.get("tags", []):
                    tag_counts[tag] = tag_counts.get(tag, 0) + 1

    return tag_counts


def compute_trend(
    output_dir: str,
    lookback_days: int = 7,
    top_n: int = 10,
) -> dict:
    """计算热点趋势

    对比今天 vs 昨天的标签频率，找出上升/下降最快的标签

    Returns:
        {
            "rising": [{"tag": "AI", "today": 20, "yesterday": 5, "change": 15, "change_pct": 300}, ...],
            "falling": [...],
            "new": [{"tag": "标签名", "count": 3}, ...],  # 昨天没有今天有的标签
        }
    """
    tz = timezone(timedelta(hours=8))
    today = datetime.now(tz).strftime("%Y-%m-%d")

    yesterday = (datetime.now(tz) - timedelta(days=1)).strftime("%Y-%m-%d")
    last_week = (datetime.now(tz) - timedelta(days=lookback_days)).strftime("%Y-%m-%d")

    today_tags = load_day_tags(output_dir, today)
    yesterday_tags = load_day_tags(output_dir, yesterday)
    week_avg_tags: dict[str, float] = {}

    # 计算过去一周的平均标签频率
    for i in range(1, lookback_days + 1):
        day = (datetime.now(tz) - timedelta(days=i)).strftime("%Y-%m-%d")
        day_tags = load_day_tags(output_dir, day)
        for tag, count in day_tags.items():
            week_avg_tags[tag] = week_avg_tags.get(tag, 0) + count

    # 归一化到日均
    for tag in week_avg_tags:
        week_avg_tags[tag] /= lookback_days

    rising = []
    falling = []
    new_tags = []

    for tag, today_count in today_tags.items():
        yesterday_count = yesterday_tags.get(tag, 0)
        week_avg = week_avg_tags.get(tag, 0)

        change = today_count - yesterday_count
        change_pct = ((today_count - max(yesterday_count, week_avg)) / max(max(yesterday_count, week_avg), 1)) * 100

        entry = {
            "tag": tag,
            "today": today_count,
            "yesterday": yesterday_count,
            "week_avg": round(week_avg, 1),
            "change": change,
            "change_pct": round(change_pct, 1),
        }

        if yesterday_count == 0 and today_count > 0:
            new_tags.append({"tag": tag, "count": today_count})
        elif change > 0:
            rising.append(entry)
        elif change < 0:
            falling.append(entry)

    # 排序
    rising.sort(key=lambda x: -x["change_pct"])
    falling.sort(key=lambda x: x["change_pct"])
    new_tags.sort(key=lambda x: -x["count"])

    return {
        "rising": rising[:top_n],
        "falling": falling[:top_n],
        "new": new_tags[:top_n],
        "date": today,
    }
