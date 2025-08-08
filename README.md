# Airbridge Deeplink CLI

CLI Python tạo Airbridge Tracking Links từ CSV có cột `storyId`, `storyName`.

Tham chiếu API: [Create Tracking Link](https://help.airbridge.io/en/references/tracking-link#create-tracking-link)

## Cài đặt

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Cấu hình

Tạo file `.env`:

```
AIRBRIDGE_API_TOKEN=your_token_here
AIRBRIDGE_CHANNEL=my-channel
AIRBRIDGE_ACCEPT_LANGUAGE=vi

# Template deeplink mặc định theo yêu cầu
DEEPLINK_TEMPLATE=monkeystory://list_profile/unity/LRCMainScene/story-{storyId}

# Fallbacks tuỳ chọn
DESKTOP_FALLBACK=https://example.com/story/{storyId}
IOS_FALLBACK=itunes-appstore
ANDROID_FALLBACK=google-play
```

## Chạy

- Dùng hộp thoại chọn file CSV:

```bash
python -m airbridge_deeplink_cli.cli create-links
```

- Headless:

```bash
python -m airbridge_deeplink_cli.cli create-links \
  --input "/abs/path/input.csv" \
  --channel "my-channel" \
  --deeplink-template "monkeystory://list_profile/unity/LRCMainScene/story-{storyId}"
```

- Dry run (không gọi API):

```bash
python -m airbridge_deeplink_cli.cli create-links --input "/abs/path/input.csv" --dry-run --limit 3
```

## Đầu vào/Đầu ra CSV

- Đầu vào bắt buộc có cột `storyId`, `storyName`.
- Đầu ra giữ nguyên cột gốc và thêm:
  - `link`: short link trả về (ưu tiên `shortUrl`, fallback `link.click`)
  - `error`: thông tin lỗi nếu có
