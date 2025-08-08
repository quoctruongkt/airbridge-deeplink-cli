from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, List, Dict, Tuple

REQUIRED_COLUMNS = ["storyId", "storyName"]


def read_rows(csv_path: str) -> Tuple[List[Dict[str, str]], List[str]]:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {csv_path}")

    with path.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        _validate_headers(headers)
        rows: List[Dict[str, str]] = [row for row in reader]
        return rows, headers  # headers để bảo toàn cột gốc


def _validate_headers(headers: Iterable[str]) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        raise ValueError(
            f"CSV thiếu các cột bắt buộc: {', '.join(missing)}. Yêu cầu: {', '.join(REQUIRED_COLUMNS)}"
        )


def write_rows(csv_path: str, headers: List[str], rows: List[Dict[str, str]]) -> None:
    path = Path(csv_path)
    # Đảm bảo cột 'link' nằm cuối cùng sau cột gốc
    final_headers = [h for h in headers if h]
    if "link" not in final_headers:
        final_headers.append("link")
    if "error" not in final_headers:
        final_headers.append("error")

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=final_headers)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
