"""统一新闻条目数据结构"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional
import hashlib


@dataclass
class NewsItem:
    """统一新闻条目，所有解析器输出的标准格式"""
    id: str = ""  # SHA256(title)
    title: str = ""
    title_zh: Optional[str] = None
    url: str = ""
    source_id: str = ""
    source_name: str = ""
    category: str = ""
    subcategory: str = ""
    tags: list[str] = field(default_factory=list)
    entities: list[str] = field(default_factory=list)
    published: Optional[datetime] = None
    freshness_tier: str = "today"
    display_time: str = ""
    display_date: Optional[str] = None
    summary: str = ""
    summary_zh: Optional[str] = None
    lang: str = "zh"
    is_translated: bool = False
    translation_method: Optional[str] = None
    priority: int = 1
    fetched_at: datetime = field(default_factory=lambda: datetime.now())

    def __post_init__(self):
        if not self.id and self.title:
            self.id = hashlib.sha256(self.title.encode("utf-8")).hexdigest()[:16]

    def to_dict(self) -> dict:
        """转为可 JSON 序列化的字典，包含 computed properties"""
        d = asdict(self)
        # datetime 转 ISO 字符串
        if isinstance(d.get("published"), datetime):
            d["published"] = d["published"].isoformat()
        if isinstance(d.get("fetched_at"), datetime):
            d["fetched_at"] = d["fetched_at"].isoformat()
        # 显式添加 property 字段（dataclass.asdict 不会序列化 property）
        d["display_title"] = self.display_title
        d["display_summary"] = self.display_summary
        return d

    @property
    def display_title(self) -> str:
        """获取展示标题（中文优先）"""
        if self.lang == "zh":
            return self.title
        if self.title_zh:
            return self.title_zh
        return self.title

    @property
    def display_summary(self) -> str:
        """获取展示摘要"""
        if self.lang == "zh":
            return self.summary
        if self.summary_zh:
            return self.summary_zh
        return ""


def news_item_from_dict(d: dict) -> NewsItem:
    """从字典恢复 NewsItem"""
    published = d.get("published")
    if isinstance(published, str):
        from src.core.time_utils import parse_date
        d["published"] = parse_date(published)
    fetched_at = d.get("fetched_at")
    if isinstance(fetched_at, str):
        from src.core.time_utils import parse_date
        d["fetched_at"] = parse_date(fetched_at) or datetime.now()
    return NewsItem(**d)
