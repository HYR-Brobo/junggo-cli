"""당근마켓 지역 해석, 검색 및 상세(Remix SSR) 파서."""

from __future__ import annotations

import hashlib
import re
import urllib.parse
from typing import Any

from .http_utils import (
    extract_remix_context,
    format_krw,
    http_get_json,
    http_get_text,
    parse_price,
)
from .models import ListingDetail, ListingSummary, SellerInfo

DAANGN_BASE = "https://www.daangn.com"

DAANGN_HTML_HEADERS = {
    "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8",
    "Referer": "https://www.daangn.com/",
}


def resolve_regions(keyword: str) -> list[dict[str, Any]]:
    """당근마켓 지역 키워드 검색 API로 후보 동네 목록 반환."""
    q = urllib.parse.quote(keyword.strip())
    url = f"{DAANGN_BASE}/kr/api/v1/regions/keyword?keyword={q}"
    data = http_get_json(url, headers={"Accept": "application/json"})
    locs = data.get("locations") or []
    if not isinstance(locs, list):
        return []
    return [loc for loc in locs if isinstance(loc, dict)]


def pick_best_region(keyword: str) -> dict[str, Any]:
    """지역명으로 가장 적합한 당근 지역 1개를 선택."""
    locs = resolve_regions(keyword)
    if not locs:
        raise ValueError(f"당근마켓에서 지역을 찾을 수 없습니다: {keyword}")

    norm = keyword.strip()
    exact_name = [
        loc
        for loc in locs
        if norm in (loc.get("name"), loc.get("name3"), loc.get("name2"), loc.get("name1"))
    ]
    if exact_name:
        depth3_exact = [loc for loc in exact_name if loc.get("depth") == 3]
        return (depth3_exact or exact_name)[0]

    depth3 = [loc for loc in locs if loc.get("depth") == 3]
    if depth3:
        return depth3[0]
    return locs[0]


def normalize_daangn_url(target: str) -> str:
    """당근 매물 URL/경로/프리픽스('daangn:', 'dg:')를 전체 URL로 정규화."""
    cleaned = target.strip()
    for prefix in ("daangn:", "dg:"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip()
            break

    if cleaned.startswith("http://") or cleaned.startswith("https://"):
        return cleaned
    if cleaned.startswith("/"):
        return f"{DAANGN_BASE}{cleaned}"
    if cleaned.startswith("kr/"):
        return f"{DAANGN_BASE}/{cleaned}"
    return f"{DAANGN_BASE}/kr/buy-sell/{cleaned.strip('/')}/"


def extract_daangn_short_id(url_or_id: str) -> str:
    """당근 slug URL에서 파일명 안전한 짧은 ID 추출."""
    stripped = url_or_id.strip().split("?", 1)[0].rstrip("/")
    last_seg = stripped.rsplit("/", 1)[-1] if "/" in stripped else stripped
    last_seg = urllib.parse.unquote(last_seg)
    m = re.search(r"-([a-zA-Z0-9]{6,20})$", last_seg)
    if m:
        return m.group(1)
    safe = re.sub(r"[^a-zA-Z0-9_-]", "", last_seg)
    if safe and len(safe) <= 32:
        return safe
    return hashlib.sha1(url_or_id.encode("utf-8")).hexdigest()[:12]


def _extract_region_text(region_obj: Any) -> str | None:
    if not isinstance(region_obj, dict):
        return None
    parts = [region_obj.get("name1"), region_obj.get("name2"), region_obj.get("name3")]
    joined = " ".join(str(p).strip() for p in parts if p)
    if joined:
        return joined
    name = region_obj.get("name")
    return str(name).strip() if name else None


def _extract_images(raw_images: Any) -> list[str]:
    urls: list[str] = []
    if not isinstance(raw_images, list):
        return urls
    for entry in raw_images:
        if isinstance(entry, str) and entry.strip():
            urls.append(entry.strip())
        elif isinstance(entry, dict):
            u = entry.get("url") or entry.get("originUrl") or entry.get("src")
            if isinstance(u, str) and u.strip():
                urls.append(u.strip())
    return urls


def parse_daangn_search_context(
    ctx: dict[str, Any],
    *,
    only_on_sale: bool = True,
    limit: int = 20,
) -> tuple[list[ListingSummary], dict[str, Any]]:
    """window.__remixContext dict에서 당근 검색 결과 파싱."""
    loader_data = ctx.get("state", {}).get("loaderData", {})
    shell = loader_data.get("routes/_buy-sell-shell")
    articles: list[dict[str, Any]] = []
    search_region: Any = None

    if isinstance(shell, dict) and isinstance(shell.get("buySellArticles"), list):
        articles = shell["buySellArticles"]
        search_region = shell.get("searchRegion")
    else:
        legacy = loader_data.get("routes/kr.buy-sell._index", {})
        if isinstance(legacy, dict):
            all_page = legacy.get("allPage") or {}
            if isinstance(all_page, dict) and isinstance(all_page.get("fleamarketArticles"), list):
                articles = all_page["fleamarketArticles"]
            search_region = legacy.get("region")

    items: list[ListingSummary] = []
    for art in articles:
        if not isinstance(art, dict):
            continue
        status = art.get("status")
        if only_on_sale and status != "Ongoing":
            continue

        href = art.get("href") or art.get("webUrl") or art.get("id") or ""
        if not href:
            continue
        full_url = normalize_daangn_url(str(href))
        price = parse_price(art.get("price"))
        region_dict = art.get("region") if isinstance(art.get("region"), dict) else {}
        region_name = region_dict.get("name") or _extract_region_text(region_dict)

        items.append(
            ListingSummary(
                platform="daangn",
                id=extract_daangn_short_id(full_url),
                title=str(art.get("title") or "").strip(),
                price=price,
                price_text=format_krw(price),
                status=str(status) if status is not None else None,
                region=str(region_name) if region_name else None,
                url=full_url,
                thumbnail_url=art.get("thumbnail"),
                created_at=art.get("createdAt"),
                updated_at=art.get("boostedAt") or art.get("createdAt"),
                snippet=art.get("content"),
                is_ad=False,
                instant_buy=art.get("isInstantBuyAvailable"),
            )
        )
        if len(items) >= limit:
            break

    meta = {
        "effective_region": search_region,
        "raw_article_count": len(articles),
    }
    return items, meta


def parse_daangn_detail_context(ctx: dict[str, Any], source_url: str) -> ListingDetail:
    """window.__remixContext dict에서 당근 상세 매물 정보 파싱."""
    loader_data = ctx.get("state", {}).get("loaderData", {})
    product: dict[str, Any] | None = None

    primary = loader_data.get("routes/_buy-sell-shell.kr.buy-sell.$buy_sell_id")
    if isinstance(primary, dict) and isinstance(primary.get("product"), dict):
        product = primary["product"]
    else:
        for val in loader_data.values():
            if not isinstance(val, dict):
                continue
            for key in ("product", "article", "buySellArticle"):
                if isinstance(val.get(key), dict) and (
                    "title" in val[key] or "content" in val[key] or "images" in val[key]
                ):
                    product = val[key]
                    break
            if product is not None:
                break

    if product is None:
        raise ValueError(f"당근 상세 페이지에서 매물 데이터를 찾지 못했습니다: {source_url}")

    price = parse_price(product.get("price"))
    images = _extract_images(product.get("images"))
    region_text = _extract_region_text(product.get("region"))
    category_raw = product.get("category")
    category_name = (
        category_raw.get("name")
        if isinstance(category_raw, dict)
        else (str(category_raw) if category_raw else None)
    )

    seller_raw = product.get("seller")
    seller: SellerInfo | None = None
    if isinstance(seller_raw, dict):
        other_articles = seller_raw.get("articles")
        seller_id = seller_raw.get("id")
        manner_raw = seller_raw.get("score")
        try:
            manner_temp = float(manner_raw) if manner_raw is not None else None
        except (TypeError, ValueError):
            manner_temp = None
        seller = SellerInfo(
            name=seller_raw.get("nickname"),
            id=str(seller_id) if seller_id else None,
            profile_url=normalize_daangn_url(str(seller_id)) if seller_id else None,
            manner_temp=manner_temp,
            other_listings_count=len(other_articles) if isinstance(other_articles, list) else None,
            crawl_restricted=seller_raw.get("webCrawlNotAllowed"),
        )

    keywords_raw = product.get("keywords") or []
    keywords = [str(k) for k in keywords_raw if k]

    raw_extra: dict[str, Any] = {}
    if product.get("dbId") is not None:
        raw_extra["dbId"] = product.get("dbId")
    if product.get("properties"):
        raw_extra["properties"] = product.get("properties")
    if product.get("regions"):
        raw_extra["regions"] = product.get("regions")

    canonical_url = normalize_daangn_url(str(product.get("id") or source_url))

    return ListingDetail(
        platform="daangn",
        id=extract_daangn_short_id(canonical_url),
        title=str(product.get("title") or "").strip(),
        price=price,
        price_text=format_krw(price),
        status=product.get("status"),
        region=region_text,
        url=canonical_url,
        thumbnail_url=images[0] if images else None,
        created_at=product.get("createdAt"),
        updated_at=product.get("boostedAt") or product.get("createdAt"),
        snippet=(product.get("content") or "")[:160] or None,
        is_ad=False,
        instant_buy=product.get("isInstantBuyAvailable"),
        description=product.get("content"),
        category=str(category_name) if category_name else None,
        view_count=product.get("viewCount"),
        favorite_count=product.get("favoriteCount"),
        chat_count=product.get("chatCount"),
        keywords=keywords,
        seller=seller,
        images=images,
        raw_extra=raw_extra,
    )


def search_daangn(
    query: str,
    *,
    region: str | None = None,
    only_on_sale: bool = True,
    limit: int = 20,
) -> tuple[list[ListingSummary], dict[str, Any]]:
    """당근마켓 중고거래 검색 실행."""
    params: list[tuple[str, str]] = []
    resolved_region: dict[str, Any] | None = None

    if region:
        resolved_region = pick_best_region(region)
        params.append(("in", f"{resolved_region['name']}-{resolved_region['id']}"))
    params.append(("q", query))
    if only_on_sale:
        params.append(("only_on_sale", "true"))

    url = f"{DAANGN_BASE}/kr/search/buy-sell/?{urllib.parse.urlencode(params)}"
    final_url, html = http_get_text(url, headers=DAANGN_HTML_HEADERS)
    ctx = extract_remix_context(html)
    items, meta = parse_daangn_search_context(ctx, only_on_sale=only_on_sale, limit=limit)
    meta["source_url"] = final_url
    if resolved_region is not None:
        meta["requested_region"] = resolved_region
    return items, meta


def detail_daangn(target: str) -> ListingDetail:
    """당근마켓 단건 상세 정보 및 전체 이미지 URL 조회."""
    url = normalize_daangn_url(target)
    final_url, html = http_get_text(url, headers=DAANGN_HTML_HEADERS)
    ctx = extract_remix_context(html)
    return parse_daangn_detail_context(ctx, final_url)
