"""通知基础接口 — 抽象通知器"""

from abc import ABC, abstractmethod
from typing import Optional


class BaseNotifier(ABC):
    """通知器基类"""

    @abstractmethod
    async def send(self, subject: str, html_body: str, attachment_path: Optional[str] = None) -> bool:
        """发送通知"""
        ...

    @abstractmethod
    def is_configured(self) -> bool:
        """检查是否已配置"""
        ...
