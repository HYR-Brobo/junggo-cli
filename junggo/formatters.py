"""터미널 텍스트 출력 및 AI 검수용 Markdown 리포트 포맷터."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .http_utils import format_krw
from .models import ListingDetail, ListingSummary, SpecAnalysis

PLATFORM_LABELS = {
    "daangn": "당근",
    "bunjang": "번장",
}


def _spec_badge(specs: SpecAnalysis | None) -> str:
    if not specs or not specs.is_ssd:
        return ""
    parts: list[str] = []
    if specs.brand and specs.model:
        parts.append(f"{specs.brand} {specs.model}")
    elif specs.model:
        parts.append(specs.model)
    if specs.capacity_label:
        parts.append(specs.capacity_label)
    if specs.interface:
        parts.append(specs.interface)
    if specs.dram:
        parts.append(specs.dram)
    if specs.nand:
        parts.append(specs.nand)
    if specs.price_per_tb is not None:
        parts.append(f"TB당 {format_krw(specs.price_per_tb)}")
    if specs.warnings:
        parts.append(f"주의 {len(specs.warnings)}건")
    return " | ".join(parts)


def format_regions_text(keyword: str, locations: list[dict[str, Any]]) -> str:
    if not locations:
        return f"'{keyword}'에 해당하는 당근 지역을 찾지 못했습니다."
    lines = [f"당근 지역 검색 결과 ('{keyword}', {len(locations)}건):"]
    for loc in locations:
        full = " ".join(
            str(loc.get(k))
            for k in ("name1", "name2", "name3")
            if loc.get(k)
        ) or str(loc.get("name") or "-")
        lines.append(
            f"  - id={loc.get('id')} | {loc.get('name')} ({full}) | depth={loc.get('depth')}"
        )
    return "\n".join(lines)


def format_search_text(
    query: str,
    items: list[ListingSummary],
    meta: dict[str, Any] | None = None,
) -> str:
    lines = [f"검색 결과: '{query}' (총 {len(items)}건)"]
    if meta:
        region_info = meta.get("daangn_region")
        if isinstance(region_info, dict) and region_info.get("name"):
            lines.append(
                f"  당근 적용 지역: {region_info.get('fullName') or region_info.get('name')} (id={region_info.get('id')})"
            )
        errors = meta.get("errors") or {}
        for plat, err in errors.items():
            lines.append(f"  [경고] {PLATFORM_LABELS.get(plat, plat)} 조회 오류: {err}")

    if not items:
        lines.append("  조건에 맞는 매물이 없습니다.")
        return "\n".join(lines)

    for idx, item in enumerate(items, start=1):
        plat = PLATFORM_LABELS.get(item.platform, item.platform)
        loc = f" · {item.region}" if item.region else ""
        fav = f" ♥{item.favorite_count}" if item.favorite_count is not None else ""
        chat = f" 💬{item.chat_count}" if item.chat_count is not None else ""
        tm = f" · {item.updated_label}" if item.updated_label else (
            f" · {item.updated_at[:10]}" if item.updated_at else ""
        )
        lines.append(
            f"[{idx}] [{plat}] {item.title} — {item.price_text}{loc}{fav}{chat}{tm}"
        )
        lines.append(f"    대상: {item.platform}:{item.id} | {item.url}")
        badge = _spec_badge(item.specs)
        if badge:
            lines.append(f"    스펙: {badge}")
        if item.specs and item.specs.warnings:
            lines.append(f"    주의: {' / '.join(item.specs.warnings)}")
    return "\n".join(lines)


def format_detail_text(detail: ListingDetail) -> str:
    plat = PLATFORM_LABELS.get(detail.platform, detail.platform)
    lines = [
        f"[{plat}] {detail.title}",
        f"가격: {detail.price_text} | 상태: {detail.status or '-'} | 컨디션: {detail.condition or '-'}",
        f"지역: {detail.region or '-'} | 카테고리: {detail.category or '-'}",
        f"배송비: {detail.shipping_fee or '-'} | 직거래: {detail.in_person if detail.in_person is not None else '-'}",
        f"URL: {detail.url}",
        f"조회: {detail.view_count if detail.view_count is not None else '-'} | 찜: {detail.favorite_count if detail.favorite_count is not None else '-'} | 채팅: {detail.chat_count if detail.chat_count is not None else '-'}",
    ]
    if detail.seller:
        s = detail.seller
        s_parts = [s.name or "-"]
        if s.manner_temp is not None:
            s_parts.append(f"매너온도 {s.manner_temp}℃")
        if s.review_rating is not None:
            s_parts.append(f"평점 {s.review_rating}")
        if s.sales_count is not None:
            s_parts.append(f"판매 {s.sales_count}회")
        if s.review_count is not None:
            s_parts.append(f"후기 {s.review_count}개")
        if s.other_listings_count is not None:
            s_parts.append(f"다른상품 {s.other_listings_count}개")
        lines.append(f"판매자: {' | '.join(s_parts)}")

    if detail.specs and detail.specs.is_ssd:
        sp = detail.specs
        lines.append("--- SSD 스펙 분석 ---")
        lines.append(
            f"모델: {sp.brand or '-'} {sp.model or '-'} | 용량: {sp.capacity_label or '-'} | "
            f"TB당 가격: {format_krw(sp.price_per_tb)}"
        )
        lines.append(
            f"인터페이스: {sp.interface or '-'} | 폼팩터: {sp.form_factor or '-'} | "
            f"DRAM: {sp.dram or '-'} | NAND: {sp.nand or '-'} | 공식TBW: {sp.rated_tbw or '-'} TB"
        )
        if sp.flags:
            lines.append(f"감지 플래그: {', '.join(sp.flags)}")
        for w in sp.warnings:
            lines.append(f"  [!] {w}")
        for n in sp.notes:
            lines.append(f"  [참고] {n}")

    lines.append(f"--- 본문 ---\n{detail.description or '(본문 없음)'}")
    lines.append(f"--- 사진 ({len(detail.images)}장) ---")
    if detail.local_images:
        for img in detail.local_images:
            if img.local_path:
                lines.append(f"  [{img.index}] {img.local_path} ({img.size_bytes:,} bytes)")
            else:
                lines.append(f"  [{img.index}] 다운로드 실패: {img.error} ({img.url})")
    else:
        for i, url in enumerate(detail.images, start=1):
            lines.append(f"  [{i}] {url}")
    return "\n".join(lines)


def render_inspect_markdown(
    query: str | None,
    details: list[ListingDetail],
    meta: dict[str, Any] | None = None,
) -> str:
    """AI 비전 판독 및 비교용 Markdown 요약 리포트 생성."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    title = f"# 중고 매물 정밀 검수 리포트: {query}" if query else "# 중고 매물 정밀 검수 리포트 (직접 지정)"
    lines = [
        title,
        "",
        f"- 생성 시각: {now}",
        f"- 검수 후보 수: {len(details)}건",
    ]
    if meta:
        region_info = meta.get("daangn_region")
        if isinstance(region_info, dict) and region_info.get("name"):
            lines.append(
                f"- 당근 적용 지역: {region_info.get('fullName') or region_info.get('name')} (id={region_info.get('id')})"
            )
        errors = meta.get("errors") or {}
        if errors:
            for k, v in errors.items():
                lines.append(f"- 조회 경고 ({k}): {v}")

    lines.extend([
        "",
        "## AI 비전 사진 검수 체크리스트 (중고 SSD 기준)",
        "- [ ] **CrystalDiskInfo / Samsung Magician 스크린샷**: 건강 상태(%), 총 쓰기량(TBW), 사용 시간, 전원 횟수, 배드/재할당 섹터, PCIe 링크 속도(예: PCIe 4.0 x4) 확인",
        "- [ ] **제품 라벨·스티커**: 실제 모델명(990 PRO vs OEM PM9A1 등), 용량, 제조년월(DOM), 시리얼, 국내 정식 유통사 스티커 유무 확인",
        "- [ ] **가품/상태 확인**: 라벨 폰트·QR·기판 마감, 방열판 유무, 골드 핑거 파손 여부, 미개봉 씰 훼손 여부 확인",
        "",
        "## 후보 요약표",
        "",
        "| # | 플랫폼 | 제목 | 가격 | 모델/용량 | TB당 가격 | 사진 수 | 주의사항 |",
        "|---:|:---:|---|---:|---|---:|---:|---|",
    ])

    for i, d in enumerate(details, start=1):
        plat = PLATFORM_LABELS.get(d.platform, d.platform)
        sp = d.specs
        model_col = "-"
        ppt_col = "-"
        warn_col = "-"
        if sp and sp.is_ssd:
            model_col = " ".join(x for x in (sp.brand, sp.model, sp.capacity_label) if x) or "-"
            ppt_col = format_krw(sp.price_per_tb)
            if sp.warnings:
                warn_col = "; ".join(sp.warnings)
        ok_imgs = sum(1 for x in d.local_images if x.local_path) if d.local_images else len(d.images)
        safe_title = d.title.replace("|", "\\|")
        lines.append(
            f"| {i} | {plat} | [{safe_title}]({d.url}) | {d.price_text} | {model_col} | {ppt_col} | {ok_imgs}/{len(d.images)} | {warn_col} |"
        )

    for i, d in enumerate(details, start=1):
        plat = PLATFORM_LABELS.get(d.platform, d.platform)
        lines.extend([
            "",
            f"---",
            "",
            f"## {i}. [{plat}] {d.title}",
            "",
            f"- **URL**: {d.url}",
            f"- **ID**: `{d.platform}:{d.id}`",
            f"- **가격**: {d.price_text} (상태: `{d.status or '-'}`, 컨디션: `{d.condition or '-'}`)",
            f"- **지역**: {d.region or '-'} | **배송**: {d.shipping_fee or '-'}",
        ])
        if d.seller:
            s = d.seller
            seller_bits = [f"이름={s.name or '-'}"]
            if s.manner_temp is not None:
                seller_bits.append(f"매너온도={s.manner_temp}℃")
            if s.review_rating is not None:
                seller_bits.append(f"평점={s.review_rating}")
            if s.sales_count is not None:
                seller_bits.append(f"판매={s.sales_count}회")
            if s.review_count is not None:
                seller_bits.append(f"후기={s.review_count}개")
            if s.other_listings_count is not None:
                seller_bits.append(f"다른상품={s.other_listings_count}개")
            lines.append(f"- **판매자**: {', '.join(seller_bits)}")

        if d.specs and d.specs.is_ssd:
            sp = d.specs
            lines.extend([
                f"- **추출 스펙**: {sp.brand or '-'} {sp.model or '-'} / {sp.capacity_label or '-'} / {sp.interface or '-'} / {sp.form_factor or '-'} / DRAM: {sp.dram or '-'} / NAND: {sp.nand or '-'} / 공식TBW: {sp.rated_tbw or '-'}TB / TB당 {format_krw(sp.price_per_tb)}",
            ])
            if sp.flags:
                lines.append(f"- **플래그**: `{', '.join(sp.flags)}`")
            if sp.warnings:
                for w in sp.warnings:
                    lines.append(f"- **경고**: {w}")
            if sp.notes:
                for n in sp.notes:
                    lines.append(f"- **참고**: {n}")

        lines.extend([
            "",
            "### 본문",
            "```text",
            d.description or "(본문 없음)",
            "```",
            "",
            f"### 사진 ({len(d.images)}장)",
        ])
        if d.local_images:
            for img in d.local_images:
                if img.local_path:
                    lines.append(f"- `{img.index:02d}`: `{img.local_path}` ({img.size_bytes:,} bytes)")
                else:
                    lines.append(f"- `{img.index:02d}`: 다운로드 실패 (`{img.error}`) — {img.url}")
        elif d.images:
            for idx, u in enumerate(d.images, start=1):
                lines.append(f"- `{idx:02d}`: {u}")
        else:
            lines.append("- (사진 없음)")

    lines.append("")
    return "\n".join(lines)
