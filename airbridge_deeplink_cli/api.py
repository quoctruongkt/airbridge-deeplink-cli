from __future__ import annotations

import time
from typing import Any, Dict, Optional

import requests

from .config import AppConfig

AIRBRIDGE_ENDPOINT = "https://api.airbridge.io/v1/tracking-links"


class AirbridgeError(Exception):
    pass


def _headers(cfg: AppConfig) -> Dict[str, str]:
    headers = {
        "Authorization": f"Bearer {cfg.api_token}",
        "Content-Type": "application/json",
    }
    if cfg.accept_language:
        headers["Accept-Language"] = cfg.accept_language
    return headers


def create_tracking_link(cfg: AppConfig, body: Dict[str, Any]) -> Dict[str, Any]:
    # Retry đơn giản cho 429/5xx
    backoff = 1.0
    for attempt in range(5):
        resp = requests.post(AIRBRIDGE_ENDPOINT, headers=_headers(cfg), json=body, timeout=30)
        if resp.status_code == 200 or resp.status_code == 201:
            try:
                return resp.json()
            except Exception as exc:  # noqa: BLE001
                raise AirbridgeError(f"Không parse được JSON: {exc}")

        if resp.status_code in (429, 500, 502, 503, 504):
            time.sleep(backoff)
            backoff = min(backoff * 2, 8.0)
            continue

        # 4xx khác: trả về lỗi ngay
        raise AirbridgeError(f"HTTP {resp.status_code}: {resp.text}")

    raise AirbridgeError("Thất bại sau nhiều lần retry")


def extract_short_link(api_response: Dict[str, Any]) -> Optional[str]:
    """Trích xuất short link từ nhiều dạng cấu trúc phản hồi khác nhau.

    Ưu tiên shortUrl, fallback sang link.click.
    Hỗ trợ cả các trường hợp:
      - { data: { shortUrl, link } }
      - { data: { trackingLink: { shortUrl, link } } }
      - { shortUrl, link }
    """
    data = api_response.get("data", api_response)

    # 1) data có trực tiếp shortUrl
    if isinstance(data, dict) and isinstance(data.get("shortUrl"), str) and data.get("shortUrl"):
        return data.get("shortUrl")

    # 2) data.trackingLink.shortUrl
    if isinstance(data, dict) and isinstance(data.get("trackingLink"), dict):
        tl = data["trackingLink"]
        if isinstance(tl.get("shortUrl"), str) and tl.get("shortUrl"):
            return tl.get("shortUrl")
        # fallback link.click trong trackingLink
        if isinstance(tl.get("link"), dict) and isinstance(tl["link"].get("click"), str):
            return tl["link"].get("click")

    # 3) data.link.click
    if isinstance(data, dict) and isinstance(data.get("link"), dict) and isinstance(data["link"].get("click"), str):
        return data["link"].get("click")

    # 4) top-level shortUrl/link (hiếm)
    if isinstance(api_response.get("shortUrl"), str) and api_response.get("shortUrl"):
        return api_response.get("shortUrl")
    if isinstance(api_response.get("link"), dict) and isinstance(api_response["link"].get("click"), str):
        return api_response["link"].get("click")

    return None
