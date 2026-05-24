"""直接 RSS 源采集器"""

import httpx
from typing import Optional

from src.utils.logger import get_logger

logger = get_logger()


class RSSFetcher:
    """直接从 URL 采集 RSS Feed"""

    def __init__(
        self,
        timeout: int = 15,
        user_agent: str = "DailyNewsBot/1.0",
        max_response_size_mb: int = 5,
    ):
        self.timeout = timeout
        self.user_agent = user_agent
        self.max_response_size = max_response_size_mb * 1024 * 1024

    def _make_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=True,
            max_redirects=3,
            headers={
                "User-Agent": self.user_agent,
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            },
            limits=httpx.Limits(
                max_connections=20,
                max_keepalive_connections=10,
            ),
        )

    async def fetch(self, url: str) -> Optional[str]:
        """采集 RSS 内容

        Args:
            url: RSS 地址

        Returns:
            成功返回文本内容，失败返回 None
        """
        async with self._make_client() as client:
            try:
                response = await client.get(url)
                response.raise_for_status()

                # 检查响应大小
                content = response.content
                if len(content) > self.max_response_size:
                    logger.warning(f"响应过大 ({len(content)} bytes), 截断到 {self.max_response_size}")
                    content = content[:self.max_response_size]

                # 编码检测
                try:
                    text = content.decode("utf-8")
                except UnicodeDecodeError:
                    import chardet
                    detected = chardet.detect(content)
                    encoding = detected.get("encoding", "utf-8") or "utf-8"
                    text = content.decode(encoding, errors="replace")
                    logger.info(f"编码检测: {encoding}")

                return text

            except httpx.TimeoutException:
                logger.error(f"[RSS] 超时: {url}")
                return None
            except httpx.HTTPStatusError as e:
                logger.error(f"[RSS] HTTP {e.response.status_code}: {url}")
                return None
            except Exception as e:
                logger.error(f"[RSS] 采集失败 {url}: {e}")
                return None
