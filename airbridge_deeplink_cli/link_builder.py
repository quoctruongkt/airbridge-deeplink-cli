from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional
import unicodedata

from .config import AppConfig


@dataclass
class BuildContext:
    story_id: str
    story_name: str


def render_template(template: Optional[str], ctx: BuildContext) -> Optional[str]:
    if not template:
        return None
    return (
        template.replace("{storyId}", ctx.story_id)
        .replace("{storyName}", ctx.story_name)
    )


ALLOWED_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.{}<>|%$!")


def _strip_diacritics(value: str) -> str:
    # Chuẩn hoá để bỏ dấu, đưa về gần ASCII
    normalized = unicodedata.normalize("NFD", value)
    without_marks = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
    return without_marks


def sanitize_campaign_value(value: str) -> str:
    # 1) Bỏ dấu/diacritics để tránh ký tự ngoài ASCII
    ascii_like = _strip_diacritics(value)
    # 2) Giữ lại only tập ký tự cho phép theo thông báo API
    cleaned_chars = [ch for ch in ascii_like if ch in ALLOWED_CHARS]
    # 3) Trim khoảng trắng thừa ở đầu/cuối
    return ("".join(cleaned_chars)).strip()


def build_request_body(cfg: AppConfig, ctx: BuildContext) -> Dict[str, Any]:
    body: Dict[str, Any] = {
        "channel": cfg.channel,
        "campaignParams": {
            # Lọc ký tự không hợp lệ để tránh HTTP 400 invalid_campaign_param
            "campaign": sanitize_campaign_value(ctx.story_name),
            "content": sanitize_campaign_value(ctx.story_id),
        },
        "isReengagement": "OFF",
    }

    deeplink_url = render_template(cfg.deeplink_template, ctx)
    if deeplink_url:
        body["deeplinkUrl"] = deeplink_url

    fallback_paths: Dict[str, Any] = {}
    desktop = render_template(cfg.desktop_fallback, ctx)
    ios = render_template(cfg.ios_fallback, ctx)
    android = render_template(cfg.android_fallback, ctx)

    if desktop:
        fallback_paths["desktop"] = desktop
    if ios:
        fallback_paths["ios"] = ios
    if android:
        fallback_paths["android"] = android

    if fallback_paths:
        body["fallbackPaths"] = fallback_paths

    return body
