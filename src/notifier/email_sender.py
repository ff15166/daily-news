"""邮件通知器 — QQ 邮箱 SMTP 推送"""

import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import Optional

from src.notifier.base import BaseNotifier
from src.utils.logger import get_logger

logger = get_logger()


class EmailNotifier(BaseNotifier):
    """QQ 邮箱 SMTP 邮件推送"""

    def __init__(self, config: dict):
        self.host = config.get("smtp_host", "smtp.qq.com")
        self.port = config.get("smtp_port", 465)
        self.ssl = config.get("smtp_ssl", True)
        self.user = config.get("smtp_user", "")
        self.password = config.get("smtp_password", "")
        self.recipient = config.get("recipient", "")

    def is_configured(self) -> bool:
        return bool(self.user and self.password and self.recipient)

    async def send(
        self,
        subject: str,
        html_body: str,
        attachment_path: Optional[str] = None,
    ) -> bool:
        """发送邮件

        Args:
            subject: 邮件主题
            html_body: HTML 正文
            attachment_path: 可选附件路径

        Returns:
            发送成功返回 True
        """
        if not self.is_configured():
            logger.warning("邮件未配置，跳过发送")
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = self.user
            msg["To"] = self.recipient
            msg["Subject"] = subject

            # HTML 正文
            msg.attach(MIMEText(html_body, "html", "utf-8"))

            # 附件
            if attachment_path:
                path = Path(attachment_path)
                if path.exists():
                    with open(path, "rb") as f:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header(
                            "Content-Disposition",
                            f'attachment; filename="{path.name}"',
                        )
                        msg.attach(part)

            # 发送
            if self.ssl:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(self.host, self.port, context=context) as server:
                    server.login(self.user, self.password)
                    server.sendmail(self.user, self.recipient, msg.as_string())
            else:
                with smtplib.SMTP(self.host, self.port) as server:
                    server.starttls()
                    server.login(self.user, self.password)
                    server.sendmail(self.user, self.recipient, msg.as_string())

            logger.info(f"邮件发送成功 -> {self.recipient}")
            return True

        except smtplib.SMTPAuthenticationError:
            logger.error("邮件认证失败，请检查 SMTP 授权码")
            return False
        except smtplib.SMTPException as e:
            logger.error(f"邮件发送失败: {e}")
            return False
        except Exception as e:
            logger.error(f"邮件发送异常: {e}")
            return False
