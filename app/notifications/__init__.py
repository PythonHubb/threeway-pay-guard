from app.config import Settings
from app.notifications.base import AlertMessage, DeliveryResult, NotificationChannel
from app.notifications.email_channel import EmailChannel
from app.notifications.telegram import TelegramBotApi, TelegramChannel, TelegramError


def channels_from_settings(settings: Settings) -> list[NotificationChannel]:
    """Both real channels. A channel without settings reports NOT_CONFIGURED instead of pretending."""
    return [
        TelegramChannel(settings.telegram_bot_token, settings.telegram_chat_id),
        EmailChannel(settings.smtp_host, settings.smtp_port, settings.smtp_user, settings.smtp_password,
                     settings.alert_email_to),
    ]


__all__ = ["AlertMessage", "DeliveryResult", "EmailChannel", "NotificationChannel", "TelegramBotApi", "TelegramChannel",
           "TelegramError", "channels_from_settings"]
