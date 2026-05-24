"""去重模块 — 四层去重"""

import hashlib
import json
from pathlib import Path
from typing import Optional
from difflib import SequenceMatcher

from src.parsers.feed_parser import NewsItem


def title_similarity(a: str, b: str) -> float:
    """计算两个标题的相似度（基于字符）"""
    # 简单中文预处理：去空格和标点
    import re
    a_clean = re.sub(r'[^\w\u4e00-\u9fff]', '', a)
    b_clean = re.sub(r'[^\w\u4e00-\u9fff]', '', b)
    return SequenceMatcher(None, a_clean, b_clean).ratio()


def content_fingerprint(text: str) -> str:
    """简单的内容指纹（前100字哈希）"""
    clean = text.strip()[:100]
    return hashlib.md5(clean.encode("utf-8")).hexdigest()


def deduplicate(items: list[NewsItem], output_dir: str, threshold: float = 0.85) -> list[NewsItem]:
    """四层去重主入口

    1. URL 精确匹配
    2. 标题相似度（阈值 0.85）
    3. 内容摘要指纹
    4. 跨天去重（与前一天输出对比）
    """
    seen_urls: set[str] = set()
    seen_titles: list[str] = []
    seen_fingerprints: set[str] = set()
    result: list[NewsItem] = []

    for item in items:
        # 1. URL 去重
        if item.url and item.url in seen_urls:
            continue

        # 2. 标题相似度去重
        is_duplicate_title = False
        for seen_title in seen_titles:
            if title_similarity(item.title, seen_title) > threshold:
                is_duplicate_title = True
                break
        if is_duplicate_title:
            continue

        # 3. 内容指纹去重
        if item.summary:
            fp = content_fingerprint(item.summary)
            if fp in seen_fingerprints:
                continue
            seen_fingerprints.add(fp)

        # 记录
        if item.url:
            seen_urls.add(item.url)
        seen_titles.append(item.title)
        result.append(item)

    return result


def cross_day_dedup(items: list[NewsItem], output_dir: str) -> list[NewsItem]:
    """与前一天 JSON 输出对比去重

    防旧文章重复出现
    """
    from datetime import datetime, timedelta, timezone
    yesterday = (datetime.now(timezone(timedelta(hours=8))) - timedelta(days=1)).strftime("%Y-%m-%d")
    yesterday_file = Path(output_dir) / "json" / f"{yesterday}.json"

    if not yesterday_file.exists():
        return items

    try:
        yesterday_data = json.loads(yesterday_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return items

    yesterday_urls: set[str] = set()
    yesterday_titles: list[str] = []

    for cat in yesterday_data.get("categories", {}).values():
        for subcat in cat.get("subcategories", {}).values():
            for old_item in subcat.get("items", []):
                if old_item.get("url"):
                    yesterday_urls.add(old_item["url"])
                yesterday_titles.append(old_item.get("title", ""))

    filtered = []
    for item in items:
        if item.url and item.url in yesterday_urls:
            continue
        if any(title_similarity(item.title, t) > 0.9 for t in yesterday_titles):
            continue
        filtered.append(item)

    return filtered
