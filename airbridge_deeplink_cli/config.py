from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


@dataclass
class AppConfig:
    api_token: str
    channel: str
    accept_language: Optional[str] = None
    deeplink_template: Optional[str] = None
    desktop_fallback: Optional[str] = None
    ios_fallback: Optional[str] = None
    android_fallback: Optional[str] = None
    rate_limit_per_sec: int = 40  # dưới 50/s theo tài liệu


def load_config_from_env() -> AppConfig:
    load_dotenv()

    api_token = os.getenv("AIRBRIDGE_API_TOKEN", "").strip()
    channel = os.getenv("AIRBRIDGE_CHANNEL", "").strip()
    accept_language = os.getenv("AIRBRIDGE_ACCEPT_LANGUAGE", None)

    deeplink_template = os.getenv("DEEPLINK_TEMPLATE", None)
    desktop_fallback = os.getenv("DESKTOP_FALLBACK", None)
    ios_fallback = os.getenv("IOS_FALLBACK", None)
    android_fallback = os.getenv("ANDROID_FALLBACK", None)

    if not api_token:
        raise ValueError("Thiếu AIRBRIDGE_API_TOKEN trong môi trường hoặc .env")
    if not channel:
        raise ValueError("Thiếu AIRBRIDGE_CHANNEL trong môi trường hoặc .env")

    return AppConfig(
        api_token=api_token,
        channel=channel,
        accept_language=accept_language,
        deeplink_template=deeplink_template,
        desktop_fallback=desktop_fallback,
        ios_fallback=ios_fallback,
        android_fallback=android_fallback,
    )
