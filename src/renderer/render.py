"""HTML 渲染引擎"""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from src.utils.logger import get_logger

logger = get_logger()


def render_html(
    data: dict,
    output_dir: str,
    date_str: str,
    template_dir: str = None,
) -> Path:
    """从 JSON 数据渲染 HTML 页面

    Args:
        data: 聚合后的数据 dict
        output_dir: 输出根目录
        date_str: 日期 YYYY-MM-DD
        template_dir: 模板目录（默认使用本模块所在目录）

    Returns:
        输出的 HTML 文件路径
    """
    if template_dir is None:
        template_dir = str(Path(__file__).parent)

    env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
    template = env.get_template("template.html")

    # 准备模板数据
    today_count = sum(
        1
        for cat in data.get("categories", {}).values()
        for sub in cat.get("subcategories", {}).values()
        for item in sub.get("items", [])
        if item.get("freshness_tier") == "today"
    )
    recent_count = data.get("total_count", 0) - today_count

    tpl_data = {
        "date_display": _format_date(date_str),
        "date_str": date_str,
        "total_count": data.get("total_count", 0),
        "generated_time": data.get("generated_at", ""),
        "sources_count": data.get("sources_count", 0),
        "categories": data.get("categories", {}),
        "top_tags": data.get("top_tags", []),
        "trends": data.get("trends", {}),
        "today_count": today_count,
        "recent_count": recent_count,
        "is_mostly_today": today_count > (data.get("total_count", 0) / 2),
        "is_partial": data.get("health", {}).get("partial", False),
        "failed_count": len(data.get("health", {}).get("failed_sources", [])),
        "hot_search": data.get("hot_search", []),
        "hot_trend_enabled": bool(data.get("trends", {}).get("rising")),
    }

    html_content = template.render(**tpl_data)

    html_dir = Path(output_dir) / "html"
    html_dir.mkdir(parents=True, exist_ok=True)
    output_path = html_dir / f"{date_str}.html"

    # 原子写入
    tmp_path = output_path.with_suffix(".tmp")
    tmp_path.write_text(html_content, encoding="utf-8")
    import os
    os.replace(str(tmp_path), str(output_path))

    logger.info(f"HTML 生成: {output_path}")
    return output_path


def _format_date(date_str: str) -> str:
    """将 2026-05-12 转为 2026年5月12日 星期二"""
    from datetime import datetime
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
        weekday = weekdays[dt.weekday()]
        return f"{dt.year}年{dt.month}月{dt.day}日 {weekday}"
    except ValueError:
        return date_str
