"""新鲜度模块 — 新鲜度分级、日期标注、排序评分"""

import math
from datetime import datetime, timedelta, timezone
from typing import Optional

from src.parsers.feed_parser import NewsItem
from src.core.time_utils import get_tz


class FreshnessTier:
    TODAY = "today"
    YESTERDAY = "yesterday"
    THIS_WEEK = "this_week"
    OLD = "old"


def classify_freshness(published: Optional[datetime], tz_name: str = "Asia/Shanghai") -> str:
    """根据发布时间判断新鲜度等级"""
    if not published:
        return FreshnessTier.TODAY

    tz = get_tz(tz_name)
    now = datetime.now(tz)

    # 确保 published 有时区
    if published.tzinfo is None:
        published = published.replace(tzinfo=tz)
    else:
        published = published.astimezone(tz)

    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday_start = today_start - timedelta(days=1)
    week_start = today_start - timedelta(days=7)

    if published >= today_start:
        return FreshnessTier.TODAY
    elif published >= yesterday_start:
        return FreshnessTier.YESTERDAY
    elif published >= week_start:
        return FreshnessTier.THIS_WEEK
    else:
        return FreshnessTier.OLD


def compute_score(item: NewsItem) -> float:
    """综合排序分数：越新越高，来源优先级越高

    公式: freshness_score * 0.5 + priority_score * 0.3 + tier_bonus
    """
    tz = get_tz("Asia/Shanghai")
    now = datetime.now(tz)

    if item.published:
        if item.published.tzinfo is None:
            pub = item.published.replace(tzinfo=tz)
        else:
            pub = item.published.astimezone(tz)
        age_hours = (now - pub).total_seconds() / 3600
    else:
        age_hours = 0

    # 时间衰减：指数衰减，12小时半衰期
    freshness_score = math.exp(-age_hours / 12)

    # 来源优先级（1=最高）
    priority_score = 1.0 / max(item.priority, 1)

    # 新鲜度等级加分
    tier_bonus_map = {
        FreshnessTier.TODAY: 0.3,
        FreshnessTier.YESTERDAY: 0.1,
        FreshnessTier.THIS_WEEK: 0.0,
    }
    bonus = tier_bonus_map.get(item.freshness_tier, 0.0)

    return freshness_score * 0.5 + priority_score * 0.3 + bonus


def apply_freshness(items: list[NewsItem], tz_name: str = "Asia/Shanghai") -> list[NewsItem]:
    """对条目列表做新鲜度处理

    - 过滤超过 7 天的文章
    - 设置 freshness_tier / display_time / display_date
    - 无时间戳视为当天
    """
    from src.core.time_utils import format_display_time

    tz = get_tz(tz_name)
    result = []

    for item in items:
        tier = classify_freshness(item.published, tz_name)
        if tier == FreshnessTier.OLD:
            continue  # 丢弃

        item.freshness_tier = tier
        display_time, display_date = format_display_time(item.published, tier, tz)
        item.display_time = display_time
        item.display_date = display_date
        result.append(item)

    return result
