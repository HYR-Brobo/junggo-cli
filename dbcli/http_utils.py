"""HTTP 요청, Remix SSR 컨텍스트 파싱, 이미지 포맷 판별 유틸리티."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
BACKOFF_SECONDS = (0.6, 1.5)


class HttpRequestError(RuntimeError):
    """HTTP 요청 실패 예외."""

    def __init__(self, url: str, message: str, status: int | None = None) -> None:
        super().__init__(f"{message} ({url})")
        self.url = url
        self.status = status


def http_get_bytes(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 2,
) -> tuple[str, str | None, bytes]:
    """GET 요청으로 최종 URL, Content-Type, 응답 바이트를 반환."""
    merged_headers = {"User-Agent": DEFAULT_USER_AGENT}
    if headers:
        merged_headers.update(headers)

    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=merged_headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return (
                    resp.geturl(),
                    resp.headers.get("Content-Type"),
                    resp.read(),
                )
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code in RETRYABLE_STATUS_CODES and attempt < retries:
                delay = BACKOFF_SECONDS[min(attempt, len(BACKOFF_SECONDS) - 1)]
                time.sleep(delay)
                continue
            raise HttpRequestError(url, f"HTTP {exc.code}: {exc.reason}", status=exc.code) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_exc = exc
            if attempt < retries:
                delay = BACKOFF_SECONDS[min(attempt, len(BACKOFF_SECONDS) - 1)]
                time.sleep(delay)
                continue
            raise HttpRequestError(url, f"Network error: {exc}") from exc

    raise HttpRequestError(url, f"Request failed: {last_exc}")


def http_get_text(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 2,
) -> tuple[str, str]:
    """GET 요청으로 (최종 URL, UTF-8 텍스트) 반환."""
    final_url, _, data = http_get_bytes(url, headers=headers, timeout=timeout, retries=retries)
    return final_url, data.decode("utf-8", errors="replace")


def http_get_json(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 2,
) -> Any:
    """GET 요청으로 JSON 파싱 결과 반환."""
    req_headers = {"Accept": "application/json, text/plain, */*"}
    if headers:
        req_headers.update(headers)
    final_url, text = http_get_text(url, headers=req_headers, timeout=timeout, retries=retries)
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise HttpRequestError(final_url, f"Invalid JSON response: {exc}") from exc


def extract_remix_context(html: str) -> dict[str, Any]:
    """HTML 내 window.__remixContext JSON 객체를 raw_decode로 안전하게 추출."""
    marker = "window.__remixContext"
    idx = html.find(marker)
    if idx == -1:
        raise ValueError("window.__remixContext not found in HTML")

    eq_idx = html.find("=", idx + len(marker))
    if eq_idx == -1:
        raise ValueError("Assignment '=' after window.__remixContext not found")

    brace_idx = html.find("{", eq_idx)
    if brace_idx == -1:
        raise ValueError("Opening '{' for window.__remixContext JSON not found")

    decoder = json.JSONDecoder()
    obj, _ = decoder.raw_decode(html, brace_idx)
    if not isinstance(obj, dict):
        raise ValueError("Decoded window.__remixContext is not a JSON object")
    return obj


def sniff_image_ext(data: bytes, content_type: str | None = None) -> str:
    """바이트 매직 시그니처 우선, 폴백 Content-Type으로 실제 이미지 확장자 판별."""
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"

    if content_type:
        ct = content_type.split(";", 1)[0].strip().lower()
        mapping = {
            "image/webp": ".webp",
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/png": ".png",
            "image/gif": ".gif",
        }
        if ct in mapping:
            return mapping[ct]

    return ".bin"


def parse_price(value: Any) -> int | None:
    """'50000.0', '50000', 50000, '', None 등 다양한 가격 표현을 정수 원화로 파싱."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value) if value >= 0 else None
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "").replace("원", "")
        if not cleaned:
            return None
        try:
            num = int(float(cleaned))
            return num if num >= 0 else None
        except ValueError:
            return None
    return None


def format_krw(price: int | None) -> str:
    """정수 가격을 한국 원화 문자열로 포맷."""
    if price is None:
        return "-"
    return f"{price:,}원"
