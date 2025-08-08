from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import List, Dict
import json

try:
    # Tkinter có sẵn trong macOS Python framework, nhưng tuỳ môi trường.
    import tkinter as tk
    from tkinter import filedialog
except Exception:  # noqa: BLE001
    tk = None
    filedialog = None

from .config import AppConfig, load_config_from_env
from .csv_io import read_rows, write_rows
from .link_builder import BuildContext, build_request_body
from .api import create_tracking_link, extract_short_link, AirbridgeError


def pick_input_file() -> str:
    if tk is None or filedialog is None:
        raise RuntimeError("Môi trường không hỗ trợ Tkinter. Hãy dùng --input để chỉ định file.")
    root = tk.Tk()
    root.withdraw()
    fpath = filedialog.askopenfilename(
        title="Chọn file CSV đầu vào",
        filetypes=[("CSV files", "*.csv")],
    )
    root.destroy()
    if not fpath:
        raise RuntimeError("Bạn đã huỷ chọn file.")
    return fpath


def _single_quote_shell(s: str) -> str:
    # Quote để nhét chuỗi vào giữa '...'
    return s.replace("'", "'\"'\"'")


def _print_curl(cfg: AppConfig, body: Dict[str, object], show_token: bool = False) -> None:
    from .api import AIRBRIDGE_ENDPOINT  # import cục bộ để tránh vòng tham chiếu

    json_str = json.dumps(body, ensure_ascii=False)
    data_quoted = _single_quote_shell(json_str)

    auth_value = f"Bearer {cfg.api_token}" if (show_token and cfg.api_token) else "Bearer ***"

    headers = [
        "-H 'Content-Type: application/json'",
        f"-H 'Authorization: {auth_value}'",
    ]
    if cfg.accept_language:
        headers.append(f"-H 'Accept-Language: {cfg.accept_language}'")

    header_str = " \\\n  ".join(headers)
    curl_cmd = (
        f"curl -X POST '{AIRBRIDGE_ENDPOINT}' \\\n  {header_str} \\\n  -d '{data_quoted}'"
    )
    print(curl_cmd)


def _mask_token(token: str) -> str:
    if not token:
        return "(empty)"
    n = len(token)
    if n <= 8:
        return token[:2] + "*" * max(0, n - 4) + token[-2:]
    return f"{token[:4]}...{token[-4:]} (len={n})"


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="airbridge-deeplink-cli", description="Tạo Airbridge Tracking Links từ CSV")
    parser.add_argument("create-links", nargs="?", help="Tạo link từ CSV")
    parser.add_argument("--input", dest="input_path", help="Đường dẫn CSV đầu vào")
    parser.add_argument("--output", dest="output_path", help="Đường dẫn CSV đầu ra")
    parser.add_argument("--channel", dest="channel", help="Override channel từ env")
    parser.add_argument("--accept-language", dest="accept_language", help="Accept-Language header")
    parser.add_argument("--deeplink-template", dest="deeplink_template", help="Template deeplink, vd: monkeystory://list_profile/unity/LRCMainScene/story-{storyId}")
    parser.add_argument("--desktop-fallback", dest="desktop_fallback", help="Fallback desktop")
    parser.add_argument("--ios-fallback", dest="ios_fallback", help="Fallback iOS")
    parser.add_argument("--android-fallback", dest="android_fallback", help="Fallback Android")
    parser.add_argument("--limit", type=int, default=None, help="Giới hạn số dòng xử lý")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ in body, không gọi API")
    parser.add_argument("--print-curl", action="store_true", help="In câu lệnh curl tương ứng (mask token)")
    parser.add_argument("--print-curl-with-token", action="store_true", help="In curl kèm token thật (chỉ dùng khi bạn chấp nhận lộ token trong log)")
    parser.add_argument("--debug-auth", action="store_true", help="In log kiểm tra token/channel từ env (mask token)")
    parser.add_argument("--api-token", dest="api_token", help="Override API token từ env/.env (khuyến nghị chỉ dùng tạm)")

    args = parser.parse_args(argv)

    try:
        cfg: AppConfig | None = None
        try:
            cfg = load_config_from_env()
        except Exception as env_exc:  # noqa: BLE001
            if not args.dry_run:
                raise
            # Cho phép dry-run không cần env
            cfg = AppConfig(
                api_token="",
                channel=args.channel or "dummy-channel",
                accept_language=args.accept_language,
                deeplink_template=args.deeplink_template,
                desktop_fallback=args.desktop_fallback,
                ios_fallback=args.ios_fallback,
                android_fallback=args.android_fallback,
            )

        # allow override
        if args.channel:
            cfg.channel = args.channel
        if args.accept_language:
            cfg.accept_language = args.accept_language
        if args.deeplink_template:
            cfg.deeplink_template = args.deeplink_template
        if args.desktop_fallback:
            cfg.desktop_fallback = args.desktop_fallback
        if args.ios_fallback:
            cfg.ios_fallback = args.ios_fallback
        if args.android_fallback:
            cfg.android_fallback = args.android_fallback
        if args.api_token is not None:
            cfg.api_token = args.api_token

        if not cfg.deeplink_template:
            # default theo yêu cầu người dùng
            cfg.deeplink_template = "monkeystory://list_profile/unity/LRCMainScene/story-{storyId}"

        if args.debug_auth:
            print(
                "[auth] channel=\"%s\", token=%s, accept_language=\"%s\""
                % (cfg.channel, _mask_token(cfg.api_token), cfg.accept_language or "")
            )

        input_path = args.input_path or pick_input_file()
        rows, headers = read_rows(input_path)
        if args.limit:
            rows = rows[: args.limit]

        total = len(rows)
        output_rows: List[Dict[str, str]] = []
        for idx, row in enumerate(rows, start=1):
            story_id = str(row.get("storyId", "")).strip()
            story_name = str(row.get("storyName", "")).strip()

            if not story_id:
                print(f"[{idx}/{total}] Bỏ qua: storyId trống")
                continue

            ctx = BuildContext(story_id=story_id, story_name=story_name)
            body = build_request_body(cfg, ctx)

            if args.print_curl or args.dry_run:
                _print_curl(cfg, body, show_token=args.print_curl_with_token)

            if args.dry_run:
                print(f"[{idx}/{total}] (dry-run) tạo link cho storyId='{story_id}', storyName='{story_name}'")
                row["link"] = "(dry-run)"
                row["error"] = ""
                output_rows.append(row)
                continue

            print(f"[{idx}/{total}] Gọi API tạo link cho storyId='{story_id}', storyName='{story_name}'...")
            try:
                resp = create_tracking_link(cfg, body)
                link = extract_short_link(resp) or ""
                row["link"] = link
                row["error"] = "" if link else "Không tìm thấy short link trong phản hồi"
                status = "thành công" if link else "thiếu short link"
                print(f"→ {status}: {link if link else '(no-link)'}")
            except AirbridgeError as e:  # noqa: PERF203
                row["link"] = ""
                row["error"] = str(e)
                print(f"→ lỗi: {e}")

            output_rows.append(row)

            # rate limit nhẹ nhàng cho an toàn
            time.sleep(1.0 / max(1, cfg.rate_limit_per_sec))

        input_p = Path(input_path)
        output_path = args.output_path or str(input_p.with_name(input_p.stem + "_with_links.csv"))
        write_rows(output_path, headers, output_rows)
        print(f"Đã ghi: {output_path}")
        return 0

    except Exception as exc:  # noqa: BLE001
        print(f"Lỗi: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
