"""聚合模块 — 分类聚合与排序"""

from src.parsers.feed_parser import NewsItem
from src.core.freshness import compute_score

# 所有分类及其子分类（全展示，无数据时显示为空）
CATEGORY_SUBCATEGORIES = {
    "international": ["综合国际", "亚太地区", "欧美动态"],
    "domestic": ["时政要闻", "社会民生"],
    "policy": ["国内政策", "国际政策", "央行政策"],
    "stock": ["A股市场", "美股市场", "港股市场", "全球市场", "研报速递"],
    "tech": ["科技资讯", "开发者", "AI / 人工智能", "科学前沿", "数码产品"],
}

CATEGORY_META = {
    "international": {"label": "国际新闻", "icon": "🌍", "color": "#1a73e8"},
    "domestic": {"label": "国内新闻", "icon": "🇨🇳", "color": "#d93025"},
    "policy": {"label": "重大政策", "icon": "📜", "color": "#7b1fa2"},
    "stock": {"label": "股市动态", "icon": "📈", "color": "#e37400"},
    "tech": {"label": "科技圈", "icon": "💻", "color": "#0097a7"},
}


def group_by_category(items: list[NewsItem]) -> dict[str, dict[str, list[NewsItem]]]:
    """按大分类和子分类分组"""
    groups: dict[str, dict[str, list[NewsItem]]] = {}

    for item in items:
        cat = item.category
        sub = item.subcategory
        if cat not in groups:
            groups[cat] = {}
        if sub not in groups[cat]:
            groups[cat][sub] = []
        groups[cat][sub].append(item)

    return groups


def get_top_tags(items: list[NewsItem], top_k: int = 10) -> list[dict]:
    """统计出现频率最高的标签"""
    tag_count: dict[str, int] = {}
    for item in items:
        for tag in item.tags:
            tag_count[tag] = tag_count.get(tag, 0) + 1

    sorted_tags = sorted(tag_count.items(), key=lambda x: -x[1])
    return [{"tag": t, "count": c} for t, c in sorted_tags[:top_k]]


def aggregate_and_rank(items: list[NewsItem], limits: dict) -> dict:
    """聚合排序主入口

    保证所有子分类都显示，无数据的显示为空列表。
    非当天新闻标注日期。

    Args:
        items: 已处理好的 NewsItem 列表
        limits: {max_items_per_subcategory, max_items_per_category, max_total_items}

    Returns:
        完整的分层 JSON 结构
    """
    max_per_sub = limits.get("max_items_per_subcategory", 20)
    max_total = limits.get("max_total_items", 200)

    # 按分类分组
    grouped = group_by_category(items)

    output: dict = {}
    total_count = 0

    for cat_key in ["international", "domestic", "policy", "stock", "tech"]:
        meta = CATEGORY_META.get(cat_key, {"label": cat_key, "icon": "📋", "color": "#666"})
        all_subs = CATEGORY_SUBCATEGORIES.get(cat_key, [])
        cat_total = 0
        subcategories = {}

        for sub_name in all_subs:
            sub_items = grouped.get(cat_key, {}).get(sub_name, [])
            # 按综合评分排序（新 > 旧）
            sub_items.sort(key=compute_score, reverse=True)
            limited = sub_items[:max_per_sub]
            cat_total += len(limited)

            subcategories[sub_name] = {
                "count": len(limited),
                "items": [item.to_dict() for item in limited],
            }

        total_count += min(cat_total, max_total - total_count)

        output[cat_key] = {
            "label": meta["label"],
            "icon": meta["icon"],
            "color": meta["color"],
            "total_count": cat_total,
            "subcategories": subcategories,
        }

    return output, total_count
