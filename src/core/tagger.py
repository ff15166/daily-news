"""标签模块 — 三层标签提取"""

import json
from pathlib import Path
from typing import Optional

from src.parsers.feed_parser import NewsItem


def extract_tags_by_rules(title: str, summary: str, rules: dict[str, list[str]]) -> list[str]:
    """第一层：关键词规则匹配（零成本，覆盖 70%）"""
    text = f"{title} {summary}".lower()
    tags = []
    for tag, keywords in rules.items():
        for kw in keywords:
            if kw.lower() in text:
                tags.append(tag)
                break
    return tags


def extract_tags_by_tfidf(title: str, summary: str, top_k: int = 5) -> list[str]:
    """第二层：jieba TF-IDF 关键词提取（覆盖 90%）"""
    text = f"{title} {summary}"
    try:
        import jieba.analyse
        tags = jieba.analyse.extract_tags(text, topK=top_k, withWeight=False)
        return [t for t in tags if len(t) >= 2]
    except (ImportError, Exception):
        # jieba 未安装时的降级
        return extract_tags_simple(text, top_k)


def extract_tags_simple(text: str, top_k: int = 5) -> list[str]:
    """无 jieba 时的简单关键词提取（按词频）"""
    import re
    # 简单中文分词：单字过滤，2-4字词
    words = re.findall(r'[\u4e00-\u9fff]{2,4}', text)
    freq = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1
    sorted_words = sorted(freq.items(), key=lambda x: -x[1])
    return [w for w, _ in sorted_words[:top_k]]


def extract_tags(item: NewsItem, tag_rules: dict[str, list[str]]) -> list[str]:
    """三层标签提取主入口

    1. 关键词规则匹配
    2. jieba TF-IDF 提取
    3. 去重合并
    """
    tags = set()

    # 第一层：规则匹配
    rule_tags = extract_tags_by_rules(item.title, item.summary, tag_rules)
    tags.update(rule_tags)

    # 第二层：TF-IDF
    if item.summary:
        tfidf_tags = extract_tags_by_tfidf(item.title, item.summary)
        tags.update(tfidf_tags)

    return sorted(tags)
