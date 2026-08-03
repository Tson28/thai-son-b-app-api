import logging
import os
import smtplib
from email.message import EmailMessage
from typing import Any

from fastapi import BackgroundTasks

logger = logging.getLogger(__name__)


class EmailService:
    def __init__(self) -> None:
        self.smtp_host = os.getenv("SMTP_HOST")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587")) if os.getenv("SMTP_PORT") else None
        self.smtp_username = os.getenv("SMTP_USERNAME")
        self.smtp_password = os.getenv("SMTP_PASSWORD")
        self.smtp_from_email = os.getenv("SMTP_FROM_EMAIL", "noreply@example.com")
        self.use_tls = os.getenv("SMTP_USE_TLS", "true").lower() == "true"

    def schedule_task_assignment_email(
        self,
        background_tasks: BackgroundTasks,
        recipient_email: str,
        task_title: str,
        project_name: str | None = None,
    ) -> None:
        if not recipient_email:
            return
        background_tasks.add_task(
            self.send_task_assignment_email,
            recipient_email,
            task_title,
            project_name,
        )

    def send_task_assignment_email(
        self,
        recipient_email: str,
        task_title: str,
        project_name: str | None = None,
    ) -> None:
        subject = f"You were assigned to task: {task_title}"
        project_text = f" for project {project_name}" if project_name else ""
        body = (
            f"Hello,\n\n"
            f"You have been assigned to the task '{task_title}'{project_text}.\n"
            f"Please review it as soon as possible.\n"
        )

        if self.smtp_host and self.smtp_port and self.smtp_from_email:
            self._send_via_smtp(recipient_email, subject, body)
            return

        logger.info("[EMAIL] %s", body)

    def _send_via_smtp(self, recipient_email: str, subject: str, body: str) -> None:
        try:
            message = EmailMessage()
            message["Subject"] = subject
            message["From"] = self.smtp_from_email
            message["To"] = recipient_email
            message.set_content(body)

            if self.smtp_username and self.smtp_password:
                with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                    if self.use_tls:
                        server.starttls()
                    server.login(self.smtp_username, self.smtp_password)
                    server.send_message(message)
            else:
                with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                    if self.use_tls:
                        server.starttls()
                    server.send_message(message)

            logger.info("Email sent to %s", recipient_email)
        except Exception as exc:  # pragma: no cover - defensive logging
            logger.exception("Failed to send email to %s: %s", recipient_email, exc)
