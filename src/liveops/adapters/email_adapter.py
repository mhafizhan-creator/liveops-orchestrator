"""Email adapter for LiveOps Orchestrator."""
import smtplib
import ssl
from typing import Any


class EmailAdapter:
    """SMTP-based email sender with TLS and batch delivery."""

    def __init__(
        self,
        webhook_url: str = "",
        smtp_host: str = "smtp.example.com",
        port: int = 587,
        **kwargs: Any,
    ) -> None:
        self.webhook_url = webhook_url or kwargs.get("webhook_url", "")
        self.smtp_host = smtp_host or kwargs.get("smtp_host", "")
        self.port = port or (465 if not kwargs.get("use_tls") else 25)

    def send(self, event_id: str, payload: dict[str, Any], **kwargs: Any) -> tuple[bool, int]:
        """Send email via SMTP."""
        try:
            recipients = list(payload.keys()) or []
            subject = payload.get("subject", "LiveOps Alert")
            body = payload.get("body", str(payload))

            ctx = ssl.create_default_context() if self.port == 465 else None
            with smtplib.SMTP(self.smtp_host, self.port, timeout=10) as smtp:
                smtp.starttls(context=ctx)
                msg = f"Subject: {subject}\n\n{body}"
                smtp.sendmail("no-reply@liveops.local", ";".join(recipients), msg)

            return True, 200

        except smtplib.SMTPException as e:
            if str(e).startswith("[SSL") or "CERTIFICATE" in str(e):
                raise SystemExit(f"Email cert error: {e}")
            return False, 503


__all__ = ["EmailAdapter"]
