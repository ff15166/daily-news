"""热搜补充模块 — 从百度/微博/知乎获取实时热搜"""

import json
import re
from typing import Optional

import httpx

from src.utils.logger import get_logger

logger = get_logger()


class HotSearchCollector:
    """实时热搜采集器"""

    def __init__(self, timeout: int = 10):
        self.timeout = timeout

    async def fetch_baidu(self) -> list[dict]:
        """采集百度热搜"""
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                },
            ) as client:
                resp = await client.get("https://top.baidu.com/board?tab=realtime")
                if resp.status_code != 200:
                    return []

                # 从 HTML 提取热搜数据（简单实现）
                html = resp.text
                titles = re.findall(r'"word":"([^"]+)"', html)
                hot_degree = re.findall(r'"hotScore":(\d+)', html)

                results = []
                for i, title in enumerate(titles[:20]):
                    score = int(hot_degree[i]) if i < len(hot_degree) else 0
                    results.append({"title": title, "score": score, "source": "baidu"})

                return results
        except Exception as e:
            logger.warning(f"百度热搜采集失败: {e}")
            return []

    async def fetch_weibo(self) -> list[dict]:
        """采集微博热搜"""
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Referer": "https://weibo.com/",
                },
            ) as client:
                resp = await client.get("https://weibo.com/ajax/side/hotSearch")
                if resp.status_code != 200:
                    return []

                data = resp.json()
                items = []
                for item in data.get("data", {}).get("realtime", [])[:20]:
                    items.append({
                        "title": item.get("word", ""),
                        "score": item.get("raw_hot", 0),
                        "source": "weibo",
                    })
                return items
        except Exception as e:
            logger.warning(f"微博热搜采集失败: {e}")
            return []

    async def fetch_zhihu(self) -> list[dict]:
        """采集知乎热榜"""
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                },
            ) as client:
                resp = await client.get("https://www.zhihu.com/hot")
                if resp.status_code != 200:
                    return []

                # 从 HTML 提取数据
                html = resp.text
                titles = re.findall(r'"title":"([^"]+)"', html)

                results = []
                for i, title in enumerate(titles[:20]):
                    results.append({"title": title, "score": 0, "source": "zhihu"})

                return results
        except Exception as e:
            logger.warning(f"知乎热搜采集失败: {e}")
            return []

    async def collect_all(self, sources: dict[str, str]) -> list[dict]:
        """从所有配置的热搜源采集

        Returns:
            合并去重后的热搜列表
        """
        all_items = []
        for name in sources:
            if name == "baidu":
                all_items.extend(await self.fetch_baidu())
            elif name == "weibo":
                all_items.extend(await self.fetch_weibo())
            elif name == "zhihu":
                all_items.extend(await self.fetch_zhihu())

        # 去重
        seen: set[str] = set()
        unique = []
        for item in all_items:
            title = item.get("title", "").strip()
            if title and title not in seen:
                seen.add(title)
                unique.append(item)

        logger.info(f"热搜采集: 共 {len(unique)} 条 (来自 {len(sources)} 个源)")
        return unique[:10]
