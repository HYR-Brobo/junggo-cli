"""당근마켓·번개장터 공용 데이터 모델."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class SellerInfo:
    name: str | None = None
    id: str | None = None
    profile_url: str | None = None
    manner_temp: float | None = None
    review_rating: float | None = None
    review_count: int | None = None
    sales_count: int | None = None
    follower_count: int | None = None
    join_date: str | None = None
    other_listings_count: int | None = None
    crawl_restricted: bool | None = None


@dataclass
class DownloadedImage:
    index: int
    url: str
    local_path: str | None = None
    content_type: str | None = None
    size_bytes: int = 0
    error: str | None = None


@dataclass
class SpecAnalysis:
    is_ssd: bool = False
    brand: str | None = None
    model: str | None = None
    capacity_gb: int | None = None
    capacity_label: str | None = None
    price_per_tb: int | None = None
    interface: str | None = None
    form_factor: str | None = None
    dram: str | None = None
    nand: str | None = None
    oem: bool | None = None
    rated_tbw: int | None = None
    flags: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class ListingSummary:
    platform: str
    id: str
    title: str
    price: int | None = None
    price_text: str = "-"
    status: str | None = None
    region: str | None = None
    url: str = ""
    thumbnail_url: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    updated_label: str | None = None
    favorite_count: int | None = None
    chat_count: int | None = None
    snippet: str | None = None
    is_ad: bool = False
    instant_buy: bool | None = None
    specs: SpecAnalysis | None = None


@dataclass
class ListingDetail(ListingSummary):
    description: str | None = None
    condition: str | None = None
    category: str | None = None
    shipping_fee: str | None = None
    free_shipping: bool | None = None
    in_person: bool | None = None
    view_count: int | None = None
    keywords: list[str] = field(default_factory=list)
    seller: SellerInfo | None = None
    images: list[str] = field(default_factory=list)
    local_images: list[DownloadedImage] = field(default_factory=list)
    raw_extra: dict[str, Any] = field(default_factory=dict)


def to_dict(obj: Any) -> Any:
    """Dataclass 및 중첩 구조를 JSON 직렬화 가능한 dict/list로 변환."""
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    if isinstance(obj, list):
        return [to_dict(x) for x in obj]
    if isinstance(obj, dict):
        return {k: to_dict(v) for k, v in obj.items()}
    return obj
