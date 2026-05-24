"""时间处理工具 — 相对时间、时区转换、日期格式化"""

from datetime import datetime, timedelta, timezone
from typing import Optional


def get_tz(tz_name: str = "Asia/Shanghai") -> timezone:
    """获取时区对象。简易实现，固定 +8。
    生产环境可改用 pytz 或 zoneinfo (Python 3.9+)。
    """
    if tz_name in ("Asia/Shanghai", "Asia/Taipei", "Asia/Hong_Kong", "Asia/Macau"):
        return timezone(timedelta(hours=8))
    if tz_name in ("Asia/Tokyo", "Asia/Seoul"):
        return timezone(timedelta(hours=9))
    if tz_name in ("Europe/London",):
        return timezone(timedelta(hours=1))
    if tz_name in ("America/New_York",):
        return timezone(timedelta(hours=-5))
    if tz_name in ("America/Los_Angeles",):
        return timezone(timedelta(hours=-8))
    # 默认 UTC
    return timezone.utc


def now_in_tz(tz_name: str = "Asia/Shanghai") -> datetime:
    """获取指定时区的当前时间"""
    return datetime.now(get_tz(tz_name))


def parse_date(date_str: Optional[str]) -> Optional[datetime]:
    """解析各种常见的日期格式为 datetime 对象

    支持的格式:
        - ISO 8601: 2026-05-12T08:00:00+08:00
        - RFC 2822: Tue, 12 May 2026 08:00:00 +0800
        - 简单日期: 2026-05-12 08:00:00
        - 常见 RSS 格式
    """
    if not date_str:
        return None

    date_str = date_str.strip()

    # ISO 8601
    try:
        from datetime import datetime as dt
        dt_obj = dt.fromisoformat(date_str.replace("Z", "+00:00"))
        return dt_obj
    except (ValueError, AttributeError):
        pass

    # RFC 2822 / RSS 标准格式
    import email.utils
    parsed = email.utils.parsedate_to_datetime(date_str)
    if parsed:
        return parsed

    # 尝试常见格式
    formats = [
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%a, %d %b %Y %H:%M:%S %z",
        "%a, %d %b %Y %H:%M:%S %Z",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).replace(tzinfo=get_tz())
        except ValueError:
            continue

    return None


def format_display_time(published: Optional[datetime], freshness_tier: str, tz: timezone) -> tuple[str, Optional[str]]:
    """生成展示用时间和日期文本

    Returns:
        (display_time: str, display_date: Optional[str])
    """
    if not published:
        return "未知", None

    local_time = published.astimezone(tz)
    time_str = local_time.strftime("%H:%M")

    if freshness_tier == "today":
        return time_str, None
    elif freshness_tier == "yesterday":
        return f"昨天 {time_str}", None
    elif freshness_tier == "this_week":
        date_str = local_time.strftime("%m月%d日")
        return time_str, date_str
    else:
        return time_str, local_time.strftime("%m月%d日")
