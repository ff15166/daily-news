"""
📰 每日新闻速览 — 主程序入口

用法:
    python main.py                    # 完整运行
    python main.py --dry-run          # 试运行，不写文件
    python main.py --date 2026-05-12  # 指定日期
    python main.py --source-only bbc  # 只抓指定源
"""

import argparse
import asyncio
import json
import signal
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

# 确保项目根目录在 sys.path 中
BASE_DIR = Path(__file__).parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.utils.logger import setup_logger, get_logger
from src.utils.health_check import SourceHealthTracker
from src.core.scheduler import FetchScheduler
from src.core.freshness import apply_freshness, FreshnessTier
from src.core.deduplicator import deduplicate, cross_day_dedup
from src.core.tagger import extract_tags
from src.core.aggregator import aggregate_and_rank, get_top_tags
from src.core.trend import compute_trend
from src.core.time_utils import get_tz
from src.parsers.feed_parser import NewsItem, news_item_from_dict
from src.parsers.translator import translate_title, TranslationCache
from src.fetchers.rss_fetcher import RSSFetcher
from src.fetchers.rsshub_fetcher import RSSHubFetcher
from src.storage.store import store_json, ensure_dirs, cleanup_old_files, load_json
from src.renderer.render import render_html
from src.renderer.md_render import render_markdown
from src.notifier.notifier import Notifier
from src.enhancers.incremental import IncrementalUpdater
from src.enhancers.hot_search import HotSearchCollector

# 退出码
EXIT_SUCCESS = 0
EXIT_PARTIAL_FAIL = 1
EXIT_TOTAL_FAIL = 2

TOTAL_TIMEOUT = 600  # 10 分钟总时限

# 全局关闭事件
shutdown_event = asyncio.Event()


def handle_signal(sig, frame):
    logger = get_logger()
    logger.warning("收到终止信号，正在优雅退出...")
    shutdown_event.set()


signal.signal(signal.SIGTERM, handle_signal)
signal.signal(signal.SIGINT, handle_signal)


def load_config() -> tuple[dict, dict, dict]:
    """加载所有配置文件"""
    config_dir = BASE_DIR / "config"

    # settings.json
    settings_path = config_dir / "settings.json"
    if not settings_path.exists():
        raise FileNotFoundError(f"配置文件不存在: {settings_path}")
    settings = json.loads(settings_path.read_text(encoding="utf-8"))

    # sources.json
    sources_path = config_dir / "sources.json"
    if not sources_path.exists():
        raise FileNotFoundError(f"配置文件不存在: {sources_path}")
    sources = json.loads(sources_path.read_text(encoding="utf-8"))

    # tag_rules.json
    tag_rules_path = config_dir / "tag_rules.json"
    if not tag_rules_path.exists():
        tag_rules = {"rules": {}}
    else:
        tag_rules = json.loads(tag_rules_path.read_text(encoding="utf-8"))

    return settings, sources, tag_rules


def parse_rss_feed(content: str, source: dict) -> list[NewsItem]:
    """解析 RSS/Atom Feed 内容为 NewsItem 列表"""
    import feedparser

    feed = feedparser.parse(content)

    # bozo 检查：畸形 Feed 不崩溃
    if feed.bozo and not feed.entries:
        logger = get_logger()
        logger.warning(f"Feed 格式异常 [{source['id']}]: {feed.bozo_exception}")
        return []

    items = []
    for entry in feed.entries:
        # 解析日期
        published = None
        if hasattr(entry, "published"):
            from src.core.time_utils import parse_date
            published = parse_date(entry.published)
        elif hasattr(entry, "updated"):
            from src.core.time_utils import parse_date
            published = parse_date(entry.updated)

        # 清理 HTML 标签的摘要
        summary = ""
        if hasattr(entry, "summary") and entry.summary:
            summary = _strip_html(entry.summary)[:500]
        elif hasattr(entry, "description") and entry.description:
            summary = _strip_html(entry.description)[:500]

        title = ""
        if hasattr(entry, "title"):
            title = entry.title or ""

        url = ""
        if hasattr(entry, "link"):
            url = entry.link or ""

        if not url:
            continue  # 至少要有链接

        item = NewsItem(
            title=title,
            url=url,
            summary=summary,
            published=published,
            source_id=source["id"],
            source_name=source["name"],
            category=source["category"],
            subcategory=source["subcategory"],
            lang=source.get("lang", "zh"),
            priority=source.get("priority", 1),
        )

        items.append(item)

    return items


def _strip_html(text: str) -> str:
    """去除 HTML 标签"""
    import re
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


async def fetch_all_sources(
    settings: dict,
    sources: dict,
    health_tracker: SourceHealthTracker,
    source_filter: Optional[str] = None,
) -> tuple[list[NewsItem], int, int]:
    """并发采集所有源

    Returns:
        (items, success_count, total_count)
    """
    logger = get_logger()

    # 初始化采集器
    concurrency = settings.get("concurrency", {})
    scheduler = FetchScheduler(
        max_concurrent=concurrency.get("max_concurrent", 20),
        per_domain_delay=concurrency.get("per_domain_delay_sec", 0.1),
        request_timeout=concurrency.get("request_timeout_sec", 8),
        max_retries=concurrency.get("max_retries", 0),
        backoff_base=concurrency.get("backoff_base_sec", 1),
    )

    rss_fetcher = RSSFetcher(
        timeout=concurrency.get("request_timeout_sec", 8),
        user_agent=settings.get("http", {}).get(
            "user_agent", "DailyNewsBot/1.0"
        ),
    )

    rsshub_instances = [sources["rsshub_base"]] + sources.get("rsshub_fallbacks", [])
    rsshub_fetcher = RSSHubFetcher(
        instances=rsshub_instances,
        timeout=concurrency.get("request_timeout_sec_rsshub", 8),
    )

    # 准备采集任务
    tasks = []
    for src in sources.get("sources", []):
        if not src.get("enabled", True):
            continue
        if source_filter and src["id"] != source_filter:
            continue

        # 健康检查：连续失败过多则跳过
        if not health_tracker.is_source_healthy(src["id"]):
            logger.warning(f"跳过不健康源 [{src['id']}]: 连续失败过多")
            continue

        if src["type"] == "direct":
            tasks.append((src["url"], src["id"], rss_fetcher.fetch))
        elif src["type"] == "rsshub":
            # RSSHub — 使用闭包捕获 route，忽略 scheduler 传入的 url 参数
            route_path = src.get("route", "").lstrip("/")
            domain = rsshub_instances[0].rstrip("/")
            src_url = f"{domain}/{route_path}"
            async def fetch_rsshub_with_route(_url=None, _route=route_path):
                return await rsshub_fetcher.fetch("/" + _route)
            tasks.append((src_url, src["id"], fetch_rsshub_with_route))

    # 执行采集
    raw_results = await scheduler.fetch_all(tasks)

    # 解析 Feed
    all_items: list[NewsItem] = []
    success_count = 0
    total_count = len(tasks)

    for source_id, content in raw_results:
        source_config = next(
            (s for s in sources.get("sources", []) if s["id"] == source_id),
            None,
        )
        if not source_config:
            continue

        if content:
            try:
                items = parse_rss_feed(content, source_config)
                all_items.extend(items)
                success_count += 1
                health_tracker.record_success(source_id, 0.5)  # 简化：时间未精确记录
            except Exception as e:
                logger.error(f"解析失败 [{source_id}]: {e}")
                health_tracker.record_failure(source_id)
        else:
            health_tracker.record_failure(source_id)

    logger.info(f"采集完成: {success_count}/{total_count} 个源成功, 共 {len(all_items)} 条原始数据")
    return all_items, success_count, total_count


async def main():
    """主入口"""
    parser = argparse.ArgumentParser(description="每日新闻速览")
    parser.add_argument("--dry-run", action="store_true", help="试运行，不写文件")
    parser.add_argument("--date", type=str, help="指定日期 (YYYY-MM-DD)")
    parser.add_argument("--source-only", type=str, help="只抓指定源 (id)")
    parser.add_argument("--incremental", action="store_true", help="增量模式（白天追加）")
    args = parser.parse_args()

    start_time = time.time()
    partial_failures = False

    # 加载配置
    try:
        settings, sources_config, tag_rules = load_config()
    except FileNotFoundError as e:
        print(f"❌ {e}")
        return EXIT_TOTAL_FAIL

    # 初始化日志
    log_dir = settings.get("log_dir", str(BASE_DIR / "logs"))
    log_level = settings.get("log_level", "INFO")
    logger = setup_logger(log_dir, log_level)

    # 输出目录
    output_dir = settings.get("output_dir", str(BASE_DIR / "output"))
    ensure_dirs(output_dir)

    # 日期
    tz = get_tz(settings.get("timezone", "Asia/Shanghai"))
    now = datetime.now(tz)
    date_str = args.date or now.strftime("%Y-%m-%d")

    if args.date:
        logger.info(f"指定日期模式: {date_str}")
    elif args.incremental:
        logger.info(f"增量模式: {date_str}")
    else:
        logger.info(f"完整运行模式: {date_str}")

    # 初始化模块
    health_tracker = SourceHealthTracker(
        cache_file=str(Path(output_dir) / ".." / ".source_health.json")
    )
    translation_cache = TranslationCache(
        cache_file=str(Path(output_dir) / ".." / ".translation_cache.json")
    )

    # 采集
    try:
        async with asyncio.timeout(TOTAL_TIMEOUT):
            raw_items, success_count, total_count = await fetch_all_sources(
                settings, sources_config, health_tracker, args.source_only
            )
    except asyncio.TimeoutError:
        logger.error(f"采集超时 ({TOTAL_TIMEOUT}s)")
        return EXIT_TOTAL_FAIL

    if shutdown_event.is_set():
        logger.warning("采集已终止")
        return EXIT_PARTIAL_FAIL

    # 检查是否完全失败
    if not raw_items:
        logger.error("没有任何数据被采集到")
        if args.dry_run:
            return EXIT_SUCCESS
        return EXIT_TOTAL_FAIL

    if success_count / max(total_count, 1) < 0.4:
        logger.warning(f"大量源失败 ({success_count}/{total_count}), 数据可能严重不完整")
        partial_failures = True
        if success_count / max(total_count, 1) < 0.3:
            logger.error("超过 70% 源失败，中止生成")
            return EXIT_TOTAL_FAIL

    # ---- 处理流程 ----
    items = raw_items

    # 1. 翻译英文标题
    translated_count = 0
    for item in items:
        if item.lang != "zh":
            title_zh, method = translate_title(
                item.title, item.lang, translation_cache
            )
            if method != "skip":
                item.title_zh = title_zh
                item.is_translated = True
                item.translation_method = method
                translated_count += 1
    logger.info(f"翻译: {translated_count} 条")

    # 2. 去重
    dedup_config = settings.get("dedup", {})
    items = deduplicate(
        items,
        output_dir,
        threshold=dedup_config.get("title_similarity_threshold", 0.85),
    )
    logger.info(f"去重后: {len(items)} 条")

    # 3. 跨天去重
    if dedup_config.get("cross_day_dedup", True):
        items = cross_day_dedup(items, output_dir)
        logger.info(f"跨天去重后: {len(items)} 条")

    # 4. 新鲜度过滤与分级
    items = apply_freshness(items, settings.get("timezone", "Asia/Shanghai"))
    logger.info(f"新鲜度过滤后: {len(items)} 条")
    today_count = sum(1 for i in items if i.freshness_tier == FreshnessTier.TODAY)
    logger.info(f"  当天: {today_count} 条 | 昨天: {sum(1 for i in items if i.freshness_tier == FreshnessTier.YESTERDAY)} 条 | 本周: {sum(1 for i in items if i.freshness_tier == FreshnessTier.THIS_WEEK)} 条")

    # 5. 标签提取
    tag_rules_data = tag_rules.get("rules", {})
    for item in items:
        item.tags = extract_tags(item, tag_rules_data)

    # 6. 聚合排序
    limits = settings.get("limits", {})
    grouped, total_final = aggregate_and_rank(items, limits)
    logger.info(f"最终: {total_final} 条")

    # 7. 热搜采集
    hot_search_items = []
    if settings.get("hot_search", {}).get("enabled", False):
        hot_config = sources_config.get("hot_search", {})
        if hot_config.get("enabled", False):
            collector = HotSearchCollector()
            hot_search_items = await collector.collect_all(hot_config.get("sources", {}))
            logger.info(f"热搜: {len(hot_search_items)} 条")

    # 8. 热点趋势
    trends = {}
    if settings.get("hot_trend", {}).get("enabled", False):
        lookback = settings["hot_trend"].get("lookback_days", 7)
        top_n = settings["hot_trend"].get("top_n", 10)
        trends = compute_trend(output_dir, lookback_days=lookback, top_n=top_n)
        if trends.get("rising"):
            logger.info(f"趋势: {len(trends['rising'])} 个上升标签")

    # ---- 生成输出 ----
    if args.dry_run:
        logger.info("试运行模式，不写入文件")
        elapsed = time.time() - start_time
        logger.info(f"试运行完成 | {success_count}/{total_count} 源 | {len(items)} 条 | 耗时: {elapsed:.1f}s")
        return EXIT_SUCCESS

    # 9. 准备输出数据
    generated_at = now.strftime("%H:%M")
    output_data = {
        "schema_version": "2.1",
        "date": date_str,
        "generated_at": generated_at,
        "total_count": total_final,
        "sources_count": success_count,
        "freshness_stats": {
            "today_count": today_count,
            "yesterday_count": sum(1 for i in items if i.freshness_tier == FreshnessTier.YESTERDAY),
            "this_week_count": sum(1 for i in items if i.freshness_tier == FreshnessTier.THIS_WEEK),
            "total_count": len(items),
            "is_mostly_today": today_count > len(items) / 2,
        },
        "health": {
            "total_sources": total_count,
            "success_sources": success_count,
            "failed_sources": [],
            "partial": partial_failures,
        },
        "top_tags": get_top_tags(items, 10),
        "trends": trends,
        "hot_search": hot_search_items,
        "categories": grouped,
    }

    # 10. 增量合并
    if args.incremental:
        updater = IncrementalUpdater(output_dir, date_str)
        existing = updater.load_existing()
        if existing:
            output_data = updater.merge_new_items(existing, output_data)
            # 重新计算聚合数据
            output_data["top_tags"] = get_top_tags(items, 10)

    # 11. 写入 JSON（原子写入）
    json_path = store_json(output_data, output_dir, date_str)

    # 12. 渲染 HTML
    html_path = render_html(output_data, output_dir, date_str)

    # 13. 渲染 Markdown
    md_path = render_markdown(output_data, output_dir, date_str)

    # 14. 邮件通知
    notifier_config = settings.get("notification", {})
    if notifier_config:
        notifier = Notifier(notifier_config)
        html_content = OUTPUT_TEMPLATE.format(
            title=f"每日新闻速览 - {date_str}",
            categories=_render_html_summary(grouped, items),
            stats=f"共 {total_final} 条 · {success_count} 个源 · 当天 {today_count} 条",
        )
        await notifier.send_report(
            html_content=html_content,
            markdown_path=str(md_path) if md_path.exists() else None,
            date_str=date_str,
            stats={"total_count": total_final, "sources": success_count, "today": today_count},
        )

    # 15. 清理旧文件
    cleanup_days = settings.get("cleanup", {}).get("keep_days", 30)
    cleanup_old_files(output_dir, keep_days=cleanup_days)

    # 完成
    elapsed = time.time() - start_time
    logger.info(
        f"✅ 执行完成 | 源: {success_count}/{total_count} | "
        f"去重后: {total_final} 条 | 当天: {today_count} 条 | "
        f"耗时: {elapsed:.1f}s | 输出: {html_path}"
    )

    return EXIT_SUCCESS if not partial_failures else EXIT_PARTIAL_FAIL


def _render_html_summary(categories: dict, items: list) -> str:
    """生成邮件用 HTML 摘要"""
    parts = []
    for cat_key in ["international", "domestic", "policy", "stock", "tech"]:
        cat = categories.get(cat_key)
        if not cat:
            continue
        parts.append(f"<h3>{cat.get('icon', '')} {cat.get('label', cat_key)} ({cat.get('total_count', 0)}条)</h3>")
        for sub_name, sub in cat.get("subcategories", {}).items():
            sub_items = sub.get("items", [])[:5]
            for item in sub_items:
                title = item.get("display_title", item.get("title", ""))
                source = item.get("source", {}).get("name", "")
                tags = " ".join(f"#{t}" for t in item.get("tags", [])[:3])
                parts.append(
                    f'<p style="margin:4px 0;">'
                    f'<a href="{item.get("url", "")}" style="color:#1a73e8;text-decoration:none;">{title}</a>'
                    f'<br><span style="font-size:12px;color:#999;">{source} {tags}</span>'
                    f"</p>"
                )
    return "".join(parts)


# 邮件模板
OUTPUT_TEMPLATE = """<div style="max-width:800px;margin:0 auto;">
  <h2 style="color:#333;border-bottom:2px solid #eee;padding-bottom:8px;">{title}</h2>
  <p style="color:#666;font-size:13px;">{stats}</p>
  {categories}
</div>"""


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
