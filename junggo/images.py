"""매물 상세 이미지 전체 다운로드 모듈 (매직 바이트 확장자 자동 판별)."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .http_utils import http_get_bytes, sniff_image_ext
from .models import DownloadedImage, ListingDetail

IMAGE_ACCEPT = "image/avif,image/webp,image/apng,image/*,*/*;q=0.8"


def _sanitize_id(raw_id: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", raw_id).strip("_")
    return safe or "item"


def _download_one(
    idx: int,
    url: str,
    target_dir: Path,
    platform: str,
    timeout: int = 25,
) -> DownloadedImage:
    referer = "https://m.bunjang.co.kr/" if platform == "bunjang" else "https://www.daangn.com/"
    headers = {"Accept": IMAGE_ACCEPT, "Referer": referer}
    try:
        _, content_type, data = http_get_bytes(url, headers=headers, timeout=timeout, retries=2)
        ext = sniff_image_ext(data, content_type)
        file_path = target_dir / f"{idx:02d}{ext}"
        file_path.write_bytes(data)
        return DownloadedImage(
            index=idx,
            url=url,
            local_path=str(file_path.resolve()),
            content_type=content_type,
            size_bytes=len(data),
        )
    except Exception as exc:
        return DownloadedImage(
            index=idx,
            url=url,
            error=str(exc),
        )


def download_listing_images(
    detail: ListingDetail,
    out_dir: Path | str,
    *,
    max_images: int = 0,
    max_workers: int = 4,
) -> list[DownloadedImage]:
    """매물의 모든 상세 이미지를 로컬 디렉토리에 병렬 저장하고 결과를 detail.local_images에 기록."""
    urls = detail.images
    if max_images > 0:
        urls = urls[:max_images]

    if not urls:
        detail.local_images = []
        return []

    target_dir = Path(out_dir) / f"{detail.platform}_{_sanitize_id(detail.id)}"
    target_dir.mkdir(parents=True, exist_ok=True)

    workers = max(1, min(max_workers, len(urls)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [
            pool.submit(_download_one, idx, url, target_dir, detail.platform)
            for idx, url in enumerate(urls, start=1)
        ]
        results = [f.result() for f in futures]

    results.sort(key=lambda img: img.index)
    detail.local_images = results
    return results
