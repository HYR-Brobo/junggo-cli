"""번개장터 검색 및 상세(v8 search + v1 detail API) 클라이언트."""

from __future__ import annotations

import re
import urllib.parse
from typing import Any

from .http_utils import format_krw, http_get_json, parse_price
from .models import ListingDetail, ListingSummary, SellerInfo

BUNJANG_API_BASE = "https://api.bunjang.co.kr"

BUNJANG_HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ko-KR,ko;q=0.9",
    "Origin": "https://m.bunjang.co.kr",
    "Referer": "https://m.bunjang.co.kr/",
}

CONDITION_LABELS = {
    "NEW": "새상품",
    "LIKE_NEW": "사용감 없음",
    "LIGHTLY_USED": "사용감 적음",
    "USED": "사용감 있음",
}

SORT_MAP = {
    "latest": "latest",
    "date": "latest",
    "score": "score",
    "price_asc": "price_asc",
    "price_desc": "price_desc",
}


def parse_bunjang_pid(target: str) -> str:
    """번개장터 PID, URL, 프리픽스('bunjang:', 'bj:')에서 숫자 상품 ID 추출."""
    cleaned = target.strip()
    for prefix in ("bunjang:", "bj:"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip()
            break

    m = re.search(r"/products/(\d+)", cleaned)
    if m:
        return m.group(1)
    if re.fullmatch(r"\d+", cleaned):
        return cleaned
    raise ValueError(f"번개장터 상품 ID(PID) 또는 URL을 해석할 수 없습니다: {target}")


def expand_bunjang_images(
    template: str | None,
    image_count: int | None,
    resolution: int = 1200,
) -> list[str]:
    """번개장터 imageUrl 템플릿({cnt}, {res})과 imageCount로 전체 사진 URL 목록 생성."""
    if not template or not isinstance(template, str):
        return []
    count = int(image_count or 0)
    res_str = str(resolution)
    if "{cnt}" in template and count > 0:
        return [
            template.replace("{cnt}", str(i)).replace("{res}", res_str)
            for i in range(1, count + 1)
        ]
    return [template.replace("{cnt}", "1").replace("{res}", res_str)]


def parse_bunjang_search_payload(
    payload: dict[str, Any],
    *,
    only_on_sale: bool = True,
    include_ads: bool = False,
    limit: int = 20,
) -> tuple[list[ListingSummary], dict[str, Any]]:
    """번개장터 v8 검색 JSON 응답 파싱."""
    blocks = payload.get("data", {}).get("searchSpec", {}).get("uiBlockList", [])
    search_resp: dict[str, Any] | None = None
    if isinstance(blocks, list):
        for block in blocks:
            if isinstance(block, dict) and isinstance(block.get("searchResponse"), dict):
                search_resp = block["searchResponse"]
                break

    if search_resp is None:
        return [], {"total_count": 0, "raw_count": 0}

    raw_items = search_resp.get("data") or []
    items: list[ListingSummary] = []

    for item in raw_items:
        if not isinstance(item, dict):
            continue
        if item.get("type") != "PRODUCT":
            continue
        is_ad = bool(item.get("ad"))
        if not include_ads and is_ad:
            continue
        status = item.get("status")
        if only_on_sale and status and status != "SELLING":
            continue

        pid = str(item.get("pid") or "").strip()
        if not pid:
            continue
        price = parse_price(item.get("price"))
        thumb = item.get("productImage")
        if isinstance(thumb, str) and thumb:
            thumb = thumb.replace("{res}", "640").replace("{cnt}", "1")
        else:
            thumb = None

        shop = item.get("shop") if isinstance(item.get("shop"), dict) else {}
        region_str = item.get("location") or shop.get("location")

        items.append(
            ListingSummary(
                platform="bunjang",
                id=pid,
                title=str(item.get("name") or "").strip(),
                price=price,
                price_text=format_krw(price),
                status=str(status) if status is not None else None,
                region=str(region_str) if region_str else None,
                url=f"https://m.bunjang.co.kr/products/{pid}",
                thumbnail_url=thumb,
                updated_at=item.get("updatedAt"),
                updated_label=item.get("updatedBefore"),
                favorite_count=item.get("favoriteCount"),
                chat_count=item.get("buntalkCount"),
                is_ad=is_ad,
            )
        )
        if len(items) >= limit:
            break

    meta = {
        "total_count": search_resp.get("totalCount", len(items)),
        "raw_count": len(raw_items),
    }
    return items, meta


def _extract_trade_text(trades: Any, title: str) -> str | None:
    if not isinstance(trades, list):
        return None
    for entry in trades:
        if not isinstance(entry, dict) or entry.get("title") != title:
            continue
        contents = entry.get("contents")
        if isinstance(contents, list) and contents:
            vals = [str(x).strip() for x in contents if x]
            if vals:
                return ", ".join(vals)
        content = entry.get("content")
        if isinstance(content, dict):
            main = content.get("main")
            if isinstance(main, dict) and main.get("text"):
                return str(main["text"]).strip()
            sub = content.get("sub")
            if isinstance(sub, list) and sub and isinstance(sub[0], dict) and sub[0].get("text"):
                return str(sub[0]["text"]).strip()
    return None


def parse_bunjang_detail_payload(payload: dict[str, Any], pid: str) -> ListingDetail:
    """번개장터 v1 detail/web JSON 응답 파싱 (전체 고해상도 이미지 URL 포함)."""
    data = payload.get("data") or {}
    prod = data.get("product") or {}
    shop = data.get("shop") or {}

    if not isinstance(prod, dict) or not prod:
        raise ValueError(f"번개장터 상세 상품 데이터가 비어 있습니다 (pid={pid})")

    resolved_pid = str(prod.get("pid") or pid)
    price = parse_price(prod.get("price"))
    images = expand_bunjang_images(prod.get("imageUrl"), prod.get("imageCount"), resolution=1200)

    metrics = prod.get("metrics") if isinstance(prod.get("metrics"), dict) else {}
    trade = prod.get("trade") if isinstance(prod.get("trade"), dict) else {}
    trades = prod.get("trades")
    geo = prod.get("geo") if isinstance(prod.get("geo"), dict) else {}

    categories = prod.get("categories") if isinstance(prod.get("categories"), list) else []
    category_path = " > ".join(
        str(c.get("name")).strip()
        for c in categories
        if isinstance(c, dict) and c.get("name")
    )
    if not category_path and isinstance(prod.get("category"), dict):
        category_path = str(prod["category"].get("name") or "")

    raw_keywords = prod.get("keywords") or []
    keywords: list[str] = []
    for kw in raw_keywords:
        if isinstance(kw, str) and kw.strip():
            keywords.append(kw.strip())
        elif isinstance(kw, dict) and kw.get("keyword"):
            keywords.append(str(kw["keyword"]).strip())

    shipping_fee = _extract_trade_text(trades, "배송비")
    if not shipping_fee and isinstance(trade.get("shippingSpecs"), dict):
        default_spec = trade["shippingSpecs"].get("DEFAULT")
        if isinstance(default_spec, dict) and default_spec.get("fee") is not None:
            fee_val = parse_price(default_spec["fee"])
            if fee_val is not None:
                shipping_fee = format_krw(fee_val)

    location = _extract_trade_text(trades, "직거래 희망 장소") or (
        str(geo["address"]).strip() if geo.get("address") else None
    )

    raw_cond = str(prod.get("condition") or "").strip()
    condition = CONDITION_LABELS.get(raw_cond, raw_cond or None)

    uid = shop.get("uid")
    other_cnt = data.get("shopProductCount")
    if other_cnt is None:
        other_cnt = shop.get("productCount")

    seller = SellerInfo(
        name=shop.get("name"),
        id=str(uid) if uid is not None else None,
        profile_url=f"https://m.bunjang.co.kr/shop/{uid}/products" if uid is not None else None,
        review_rating=shop.get("reviewRating"),
        review_count=shop.get("reviewCount"),
        sales_count=shop.get("salesCount"),
        follower_count=shop.get("followerCount"),
        join_date=shop.get("joinDate"),
        other_listings_count=other_cnt,
    )

    desc = prod.get("description")
    desc_clean = desc.strip() if isinstance(desc, str) else None

    raw_extra: dict[str, Any] = {}
    for k in ("originPrice", "qty", "inspectionStatus", "options", "brand", "imageCount"):
        if prod.get(k) not in (None, [], {}):
            raw_extra[k] = prod.get(k)

    return ListingDetail(
        platform="bunjang",
        id=resolved_pid,
        title=str(prod.get("name") or f"Listing {resolved_pid}").strip(),
        price=price,
        price_text=format_krw(price),
        status=prod.get("saleStatus"),
        region=location,
        url=f"https://m.bunjang.co.kr/products/{resolved_pid}",
        thumbnail_url=images[0] if images else None,
        updated_at=prod.get("updatedAt"),
        updated_label=prod.get("updatedBefore"),
        favorite_count=metrics.get("favoriteCount"),
        chat_count=metrics.get("buntalkCount"),
        snippet=(desc_clean or "")[:160] or None,
        is_ad=bool(prod.get("ad")),
        description=desc_clean,
        condition=condition,
        category=category_path or None,
        shipping_fee=shipping_fee,
        free_shipping=trade.get("freeShipping"),
        in_person=trade.get("inPerson"),
        view_count=metrics.get("viewCount"),
        keywords=keywords,
        seller=seller,
        images=images,
        raw_extra=raw_extra,
    )


def search_bunjang(
    query: str,
    *,
    sort: str = "latest",
    only_on_sale: bool = True,
    include_ads: bool = False,
    limit: int = 20,
) -> tuple[list[ListingSummary], dict[str, Any]]:
    """번개장터 상품 검색 실행."""
    mapped_sort = SORT_MAP.get(sort, "latest")
    # 광고/판매완료 필터링을 감안해 여유분 요청
    fetch_size = min(max(limit * 2, 20), 100)
    params = urllib.parse.urlencode(
        {
            "q": query,
            "sort": mapped_sort,
            "size": str(fetch_size),
        }
    )
    url = f"{BUNJANG_API_BASE}/api/search/v8/pw/product/specs/keyword?{params}"
    payload = http_get_json(url, headers=BUNJANG_HEADERS)
    items, meta = parse_bunjang_search_payload(
        payload,
        only_on_sale=only_on_sale,
        include_ads=include_ads,
        limit=limit,
    )
    meta["source_url"] = url
    return items, meta


def detail_bunjang(target: str) -> ListingDetail:
    """번개장터 단건 상세 정보 및 전체 이미지 URL 조회."""
    pid = parse_bunjang_pid(target)
    url = f"{BUNJANG_API_BASE}/api/pms/v1/products/{urllib.parse.quote(pid)}/detail/web"
    payload = http_get_json(url, headers=BUNJANG_HEADERS)
    return parse_bunjang_detail_payload(payload, pid)
