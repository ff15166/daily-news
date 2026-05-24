"""采集调度器 — 异步并发采集，同域串行"""

import asyncio
import random
from typing import Callable, Optional

from src.utils.logger import get_logger

logger = get_logger()


class FetchScheduler:
    """采集调度器，控制并发和域级串行"""

    def __init__(
        self,
        max_concurrent: int = 5,
        per_domain_delay: float = 1.0,
        request_timeout: int = 15,
        max_retries: int = 3,
        backoff_base: float = 2.0,
    ):
        self.max_concurrent = max_concurrent
        self.per_domain_delay = per_domain_delay
        self.request_timeout = request_timeout
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self._domain_locks: dict[str, asyncio.Lock] = {}

    def _get_domain(self, url: str) -> str:
        """从 URL 提取域名"""
        from urllib.parse import urlparse
        return urlparse(url).netloc

    async def fetch_one(
        self,
        url: str,
        source_id: str,
        fetch_func: Callable,
        domain: Optional[str] = None,
    ) -> Optional[str]:
        """带重试和退避的单次采集

        Args:
            url: 采集目标 URL
            source_id: 源标识
            fetch_func: 异步采集函数，签名 async fetch_func(url) -> str
            domain: 域名（为空则自动提取）

        Returns:
            成功返回响应文本，失败返回 None
        """
        if domain is None:
            domain = self._get_domain(url)

        # 域级锁
        if domain not in self._domain_locks:
            self._domain_locks[domain] = asyncio.Lock()

        async with self.semaphore:
            async with self._domain_locks[domain]:
                for attempt in range(self.max_retries + 1):
                    try:
                        response = await fetch_func(url)
                        if response:
                            return response
                    except asyncio.TimeoutError:
                        logger.warning(f"[{source_id}] 超时 (尝试 {attempt + 1}/{self.max_retries + 1})")
                    except Exception as e:
                        logger.warning(f"[{source_id}] 错误: {e} (尝试 {attempt + 1}/{self.max_retries + 1})")

                    if attempt < self.max_retries:
                        wait = self.backoff_base ** attempt + random.uniform(0, 0.5)
                        logger.info(f"[{source_id}] 等待 {wait:.1f}s 后重试...")
                        await asyncio.sleep(wait)

                logger.error(f"[{source_id}] 所有重试均失败")
                return None

    async def fetch_all(
        self,
        tasks: list[tuple[str, str, Callable]],
    ) -> list[tuple[str, Optional[str]]]:
        """并发采集多个源

        Args:
            tasks: [(url, source_id, fetch_func), ...]

        Returns:
            [(source_id, response_or_None), ...]
        """
        logger.info(f"开始采集 {len(tasks)} 个源 (并发 {self.max_concurrent})")

        async def wrapped(url, sid, func):
            result = await self.fetch_one(url, sid, func)
            return sid, result

        coros = [wrapped(url, sid, func) for url, sid, func in tasks]
        results = await asyncio.gather(*coros, return_exceptions=True)

        final: list[tuple[str, Optional[str]]] = []
        for r in results:
            if isinstance(r, BaseException):
                logger.error(f"采集任务异常: {r}")
                continue
            if isinstance(r, tuple):
                final.append(r)

        success = sum(1 for _, resp in final if resp is not None)
        logger.info(f"采集完成: {success}/{len(tasks)} 成功")

        return final
