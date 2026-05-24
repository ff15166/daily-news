"""Markdown 渲染引擎"""

import os
from pathlib import Path

from src.utils.logger import get_logger

logger = get_logger()


def render_markdown(data: dict, output_dir: str, date_str: str) -> Path:
    """从 JSON 数据渲染 Markdown 文件

    Args:
        data: 聚合后的数据 dict
        output_dir: 输出根目录
        date_str: 日期 YYYY-MM-DD

    Returns:
        输出的 Markdown 文件路径
    """
    lines = []
    categories = data.get("categories", {})

    # 标题
    from datetime import datetime
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        title = f"# 📰 每日新闻速览 {dt.year}年{dt.month}月{dt.day}日"
    except ValueError:
        title = f"# 📰 每日新闻速览 {date_str}"

    lines.append(title)
    lines.append("")
    lines.append(f"> 共 {data.get('total_count', 0)} 条 | {data.get('sources_count', 0)} 个来源 | 更新于 {data.get('generated_at', '')}")
    lines.append("")

    # 热门标签
    top_tags = data.get("top_tags", [])
    if top_tags:
        tags_str = " | ".join(f"#{t['tag']}({t['count']})" for t in top_tags)
        lines.append(f"**🏷️ 热门标签:** {tags_str}")
        lines.append("")

    # 热点趋势
    trends = data.get("trends", {})
    if trends and trends.get("rising"):
        lines.append("## 🔥 热点趋势")
        for t in trends["rising"][:5]:
            lines.append(f"- 📈 **{t['tag']}** +{t['change']}条 (昨{t['yesterday']} → 今{t['today']})")
        if trends.get("new"):
            for t in trends["new"][:3]:
                lines.append(f"- 🆕 **{t['tag']}** 新增 {t['count']} 条")
        lines.append("")

    # 分类内容
    for cat_key in ["international", "domestic", "policy", "stock", "tech"]:
        cat = categories.get(cat_key)
        if not cat:
            continue

        lines.append(f"## {cat.get('icon', '')} {cat.get('label', cat_key)} ({cat.get('total_count', 0)}条)")
        lines.append("")

        for sub_name, sub in cat.get("subcategories", {}).items():
            lines.append(f"### ▸ {sub_name} ({sub.get('count', 0)}条)")
            lines.append("")

            for item in sub.get("items", []):
                title_text = item.get("display_title", item.get("title", "无标题"))
                url = item.get("url", "")
                source = item.get("source", {}).get("name", "")
                display_time = item.get("display_time", "")
                display_date = item.get("display_date", "")
                tags = item.get("tags", [])

                # 时间戳
                time_tag = f"{display_date} {display_time}" if display_date else display_time

                # 标签
                tag_str = " ".join(f"#{t}" for t in tags)

                if url:
                    lines.append(f"- [{title_text}]({url})")
                else:
                    lines.append(f"- {title_text}")
                lines.append(f"  *{source} · {time_tag}*")
                if tag_str:
                    lines.append(f"  `{tag_str}`")
                lines.append("")

    # 热搜精选
    hot_search = data.get("hot_search", [])
    if hot_search:
        lines.append("## 🔥 实时热搜")
        for i, item in enumerate(hot_search[:10], 1):
            lines.append(f"{i}. {item.get('title', '')}")
        lines.append("")

    # 页脚
    lines.append("---")
    lines.append(f"*⏰ 数据更新时间: {data.get('generated_at', '')}*")
    lines.append(f"*共 {data.get('total_count', 0)} 条新闻*")

    md_content = "\n".join(lines)

    md_dir = Path(output_dir) / "md"
    md_dir.mkdir(parents=True, exist_ok=True)
    output_path = md_dir / f"{date_str}.md"

    # 原子写入
    tmp_path = output_path.with_suffix(".tmp")
    tmp_path.write_text(md_content, encoding="utf-8")
    os.replace(str(tmp_path), str(output_path))

    logger.info(f"Markdown 生成: {output_path}")
    return output_path
