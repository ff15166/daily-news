"""多渠道通知分发器 — 统一入口"""

from typing import Optional

from src.notifier.base import BaseNotifier
from src.notifier.email_sender import EmailNotifier
from src.utils.logger import get_logger

logger = get_logger()


def build_email_html(html_content: str, date_str: str, stats: dict) -> str:
    """构建邮件 HTML 正文（内联 CSS）"""
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:-apple-system,'Microsoft YaHei',sans-serif;max-width:800px;margin:0 auto;padding:20px;background:#f8f9fa;">
  <h1 style="text-align:center;color:#333;">📰 每日新闻速览</h1>
  <p style="text-align:center;color:#666;font-size:14px;">{date_str} | 共 {stats.get('total_count', 0)} 条</p>
  {html_content}
  <hr style="border:none;border-top:1px solid #eee;">
  <p style="text-align:center;color:#999;font-size:12px;">自动生成 · 数据来源: 40+ RSS 源</p>
</body>
</html>"""


class Notifier:
    """统一通知分发器"""

    def __init__(self, config: dict):
        self.config = config
        self.notifiers: list[BaseNotifier] = []

        # 邮件
        if config.get("email_enabled"):
            email_config = config.get("channels", {}).get("email", {})
            notifier = EmailNotifier(email_config)
            if notifier.is_configured():
                self.notifiers.append(notifier)
                logger.info("邮件通知已启用")

        # Telegram（占位）
        if config.get("telegram_enabled"):
            logger.info("Telegram 通知（待实现）")

        # Signal（占位）
        if config.get("signal_enabled"):
            logger.info("Signal 通知（待实现）")

    async def send_report(
        self,
        html_content: str,
        markdown_path: Optional[str],
        date_str: str,
        stats: dict,
    ) -> bool:
        """发送每日报告到所有已配置的渠道

        Args:
            html_content: HTML 正文
            markdown_path: 附件 MD 路径
            date_str: 日期
            stats: 统计信息

        Returns:
            至少一个渠道发送成功返回 True
        """
        if not self.notifiers:
            logger.info("未配置通知渠道")
            return True

        subject = f"📰 每日新闻速览 - {date_str}"
        html_body = build_email_html(html_content, date_str, stats)

        results = []
        for notifier in self.notifiers:
            try:
                ok = await notifier.send(subject, html_body, markdown_path)
                results.append(ok)
            except Exception as e:
                logger.error(f"通知发送失败 ({type(notifier).__name__}): {e}")
                results.append(False)

        success = any(results)
        if not success:
            logger.warning("所有通知渠道均发送失败")
        return success
