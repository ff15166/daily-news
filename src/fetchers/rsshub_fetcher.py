"""RSSHub 代理采集器 — 支持实例链自动切换"""

import httpx
from typing import Optional

from src.utils.logger import get_logger

logger = get_logger()


class RSSHubFetcher:
    """通过 RSSHub 实例采集"""

    def __init__(
        self,
        instances: list[str],
        timeout: int = 15,
        user_agent: str = "DailyNewsBot/1.0",
    ):
        self.instances = instances
        self.timeout = timeout
        self.user_agent = user_agent

    def _make_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=True,
            max_redirects=3,
            headers={
                "User-Agent": self.user_agent,
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            },
        )

    async def fetch(self, route: str) -> Optional[str]:
        """通过 RSSHub 采集

        自动尝试实例链，一个失败切换到下一个

        Args:
            route: RSSHub 路由，如 /bbc/world

        Returns:
            成功返回文本内容，失败返回 None
        """
        if not route.startswith("/"):
            route = "/" + route

        async with self._make_client() as client:
            last_error = None
            for instance in self.instances:
                url = f"{instance}{route}"
                try:
                    response = await client.get(url)
                    if response.status_code == 200:
                        # 编码检测
                        text = response.text
                        logger.debug(f"[RSSHub] {instance}{route} -> 200")
                        return text
                    else:
                        logger.warning(f"[RSSHub] {instance}{route} -> {response.status_code}")
                        last_error = f"HTTP {response.status_code}"
                except httpx.TimeoutException:
                    logger.warning(f"[RSSHub] 超时: {instance}")
                    last_error = "timeout"
                except Exception as e:
                    logger.warning(f"[RSSHub] 错误 {instance}: {e}")
                    last_error = str(e)

            logger.error(f"[RSSHub] 所有实例均失败 ({route})，最后错误: {last_error}")
            return None
