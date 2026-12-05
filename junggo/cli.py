"""당근·번개장터 통합 CLI 진입점 (`junggo`)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .bunjang import detail_bunjang, search_bunjang
from .daangn import detail_daangn, resolve_regions, search_daangn
from .formatters import (
    format_detail_text,
    format_regions_text,
    format_search_text,
    render_inspect_markdown,
)
from .images import download_listing_images
from .models import ListingDetail, ListingSummary, to_dict
from .specs import analyze_ssd_specs


def _configure_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def detect_target_platform(target: str) -> str:
    """URL, 프리픽스, 숫자 ID를 보고 플랫폼('daangn' 또는 'bunjang') 자동 판별."""
    s = target.strip()
    low = s.lower()
    if low.startswith(("daangn:", "dg:")) or "daangn.com" in low or "/kr/buy-sell/" in low:
        return "daangn"
    if low.startswith(("bunjang:", "bj:")) or "bunjang.co.kr" in low or re.fullmatch(r"\d+", s):
        return "bunjang"
    raise ValueError(
        f"플랫폼을 판별할 수 없습니다: {target}\n"
        "당근 URL(/kr/buy-sell/...) 또는 번장 URL(/products/...)/숫자 PID/daangn:.../bunjang:... 형식을 사용하세요."
    )


def _timestamp_epoch(value: str | None) -> float:
    if not value:
        return 0.0
    try:
        iso = value.strip()
        if iso.endswith("Z"):
            iso = iso[:-1] + "+00:00"
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except ValueError:
        return 0.0


def filter_and_sort_listings(
    items: list[ListingSummary],
    *,
    min_price: int | None = None,
    max_price: int | None = None,
    exclude: list[str] | None = None,
    sort: str = "latest",
) -> list[ListingSummary]:
    """가격 범위·제외 키워드 필터링 및 통합 정렬."""
    exclude_terms = [w.strip().lower() for w in (exclude or []) if w.strip()]
    filtered: list[ListingSummary] = []

    for item in items:
        if min_price is not None and (item.price is None or item.price < min_price):
            continue
        if max_price is not None and (item.price is None or item.price > max_price):
            continue
        if exclude_terms:
            haystack = f"{item.title}\n{item.snippet or ''}".lower()
            if any(term in haystack for term in exclude_terms):
                continue
        filtered.append(item)

    if sort == "price_asc":
        filtered.sort(key=lambda x: (x.price is None, x.price if x.price is not None else 0))
    elif sort == "price_desc":
        filtered.sort(key=lambda x: (x.price is None, -(x.price if x.price is not None else 0)))
    elif sort == "score":
        filtered.sort(
            key=lambda x: (x.favorite_count or 0) + (x.chat_count or 0) * 2,
            reverse=True,
        )
    else:  # latest
        filtered.sort(
            key=lambda x: _timestamp_epoch(x.updated_at or x.created_at),
            reverse=True,
        )

    return filtered


def _parse_exclude_arg(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def fetch_detail_for_target(target: str, *, include_specs: bool = True) -> ListingDetail:
    platform = detect_target_platform(target)
    if platform == "daangn":
        detail = detail_daangn(target)
    else:
        detail = detail_bunjang(target)

    if include_specs:
        detail.specs = analyze_ssd_specs(detail.title, detail.description, detail.price)
    return detail


def _run_unified_search(
    query: str,
    *,
    platform: str,
    region: str | None,
    min_price: int | None,
    max_price: int | None,
    exclude: list[str],
    include_sold: bool,
    include_ads: bool,
    sort: str,
    limit: int,
    with_specs: bool,
) -> tuple[list[ListingSummary], dict[str, Any]]:
    only_on_sale = not include_sold
    combined: list[ListingSummary] = []
    meta: dict[str, Any] = {"errors": {}}

    per_platform_limit = max(limit * 2, 20)

    if platform in ("all", "daangn"):
        try:
            dg_items, dg_meta = search_daangn(
                query,
                region=region,
                only_on_sale=only_on_sale,
                limit=per_platform_limit,
            )
            combined.extend(dg_items)
            if dg_meta.get("effective_region"):
                meta["daangn_region"] = dg_meta["effective_region"]
            if dg_meta.get("source_url"):
                meta["daangn_source"] = dg_meta["source_url"]
        except Exception as exc:
            meta["errors"]["daangn"] = str(exc)

    if platform in ("all", "bunjang"):
        try:
            bj_items, bj_meta = search_bunjang(
                query,
                sort=sort,
                only_on_sale=only_on_sale,
                include_ads=include_ads,
                limit=per_platform_limit,
            )
            combined.extend(bj_items)
            if bj_meta.get("total_count") is not None:
                meta["bunjang_total_count"] = bj_meta["total_count"]
            if bj_meta.get("source_url"):
                meta["bunjang_source"] = bj_meta["source_url"]
        except Exception as exc:
            meta["errors"]["bunjang"] = str(exc)

    ranked = filter_and_sort_listings(
        combined,
        min_price=min_price,
        max_price=max_price,
        exclude=exclude,
        sort=sort,
    )[:limit]

    if with_specs:
        for item in ranked:
            item.specs = analyze_ssd_specs(item.title, item.snippet, item.price)

    return ranked, meta


def _cmd_regions(args: argparse.Namespace) -> int:
    locs = resolve_regions(args.keyword)
    if args.json:
        print(json.dumps({"keyword": args.keyword, "count": len(locs), "locations": locs}, ensure_ascii=False, indent=2))
    else:
        print(format_regions_text(args.keyword, locs))
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    exclude = _parse_exclude_arg(args.exclude)
    items, meta = _run_unified_search(
        args.query,
        platform=args.platform,
        region=args.region,
        min_price=args.min_price,
        max_price=args.max_price,
        exclude=exclude,
        include_sold=args.include_sold,
        include_ads=args.include_ads,
        sort=args.sort,
        limit=args.limit,
        with_specs=args.specs,
    )

    payload = {
        "query": args.query,
        "count": len(items),
        "meta": meta,
        "items": to_dict(items),
    }

    if args.json:
        rendered = json.dumps(payload, ensure_ascii=False, indent=2)
    else:
        rendered = format_search_text(args.query, items, meta)

    print(rendered)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_content = (
            json.dumps(payload, ensure_ascii=False, indent=2)
            if (args.json or out_path.suffix.lower() == ".json")
            else rendered
        )
        out_path.write_text(out_content, encoding="utf-8")

    return 0


def _cmd_detail(args: argparse.Namespace) -> int:
    detail = fetch_detail_for_target(args.target, include_specs=args.specs)
    if args.download_images:
        download_listing_images(
            detail,
            Path(args.download_images),
            max_images=args.max_images,
        )

    if args.json:
        print(json.dumps(to_dict(detail), ensure_ascii=False, indent=2))
    else:
        print(format_detail_text(detail))
    return 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    if not args.query and not args.targets:
        raise ValueError("검색어(query) 또는 --targets 중 하나는 반드시 지정해야 합니다.")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    meta: dict[str, Any] = {"errors": {}, "detail_errors": []}
    target_list: list[str] = []

    if args.targets:
        target_list = list(args.targets)
    else:
        exclude = _parse_exclude_arg(args.exclude)
        candidates, meta = _run_unified_search(
            args.query,
            platform=args.platform,
            region=args.region,
            min_price=args.min_price,
            max_price=args.max_price,
            exclude=exclude,
            include_sold=args.include_sold,
            include_ads=args.include_ads,
            sort=args.sort,
            limit=args.limit,
            with_specs=True,
        )
        meta["detail_errors"] = []
        meta["search_candidate_count"] = len(candidates)
        picked = candidates[: args.top]
        target_list = [c.url for c in picked]

    details: list[ListingDetail] = []
    for tgt in target_list:
        try:
            det = fetch_detail_for_target(tgt, include_specs=True)
            if not args.no_images and det.images:
                download_listing_images(det, out_dir, max_images=args.max_images)
            details.append(det)
        except Exception as exc:
            meta["detail_errors"].append({"target": tgt, "error": str(exc)})

    manifest_path = (out_dir / "manifest.json").resolve()
    summary_path = (out_dir / "summary.md").resolve()

    manifest = {
        "query": args.query,
        "count": len(details),
        "out_dir": str(out_dir.resolve()),
        "manifest_path": str(manifest_path),
        "summary_path": str(summary_path),
        "meta": meta,
        "items": to_dict(details),
    }

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    summary_md = render_inspect_markdown(args.query, details, meta)
    summary_path.write_text(summary_md, encoding="utf-8")

    if args.json:
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
    else:
        print(f"검수 완료: {len(details)}건 수집")
        print(f"  manifest: {manifest_path}")
        print(f"  summary : {summary_path}")
        for idx, d in enumerate(details, start=1):
            ok_cnt = sum(1 for x in d.local_images if x.local_path)
            plat = "당근" if d.platform == "daangn" else "번장"
            sp = d.specs
            sp_str = ""
            if sp and sp.is_ssd:
                sp_str = f" | {sp.model or '-'} {sp.capacity_label or '-'}"
                if sp.price_per_tb is not None:
                    sp_str += f" (TB당 {sp.price_per_tb:,}원)"
            print(f"  [{idx}] [{plat}] {d.title} — {d.price_text}{sp_str} | 사진 {ok_cnt}/{len(d.images)}장")
        if meta["detail_errors"]:
            print(f"  상세 조회 실패 {len(meta['detail_errors'])}건: {meta['detail_errors']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="junggo",
        description="당근마켓·번개장터 통합 매물 검색, 상세 조회, 전체 사진 다운로드 및 SSD 스펙 분석 CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # regions
    p_reg = sub.add_parser("regions", help="당근마켓 지역명(동/구/시) 검색 및 지역 ID 확인")
    p_reg.add_argument("keyword", help="지역 키워드 (예: 판교동, 강남구)")
    p_reg.add_argument("--json", action="store_true", help="JSON 출력")
    p_reg.set_defaults(func=_cmd_regions)

    # search
    p_search = sub.add_parser("search", help="당근마켓 + 번개장터 통합 매물 검색")
    p_search.add_argument("query", help="검색어 (예: '삼성 990 pro 2tb')")
    p_search.add_argument("--platform", choices=("all", "daangn", "bunjang"), default="all")
    p_search.add_argument("--region", help="당근마켓 검색 지역명 (예: 강남구, 판교동)")
    p_search.add_argument("--min-price", type=int, help="최소 가격(원)")
    p_search.add_argument("--max-price", type=int, help="최대 가격(원)")
    p_search.add_argument("--exclude", help="제목/요약 제외 키워드 (쉼표 구분)")
    p_search.add_argument("--include-sold", action="store_true", help="예약중/판매완료 매물 포함")
    p_search.add_argument("--include-ads", action="store_true", help="번개장터 광고 매물 포함")
    p_search.add_argument(
        "--sort",
        choices=("latest", "price_asc", "price_desc", "score"),
        default="latest",
        help="정렬 기준",
    )
    p_search.add_argument("--limit", type=int, default=20, help="최대 반환 매물 수 (기본 20)")
    p_search.add_argument("--specs", action="store_true", help="제목/요약 기반 SSD 스펙 자동 분석 포함")
    p_search.add_argument("--json", action="store_true", help="JSON 출력")
    p_search.add_argument("--out", help="결과 저장 파일 경로")
    p_search.set_defaults(func=_cmd_search)

    # detail
    p_det = sub.add_parser("detail", help="단건 매물 상세 본문·판매자·전체 사진 조회/다운로드")
    p_det.add_argument("target", help="매물 URL, 번장 PID, 또는 daangn:... / bunjang:... ID")
    p_det.add_argument("--download-images", metavar="DIR", help="전체 고해상도 사진 저장 폴더")
    p_det.add_argument("--max-images", type=int, default=0, help="최대 다운로드 사진 수 (0=전체)")
    p_det.add_argument(
        "--specs",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="SSD 스펙 분석 포함 여부 (기본: 포함, --no-specs로 비활성화)",
    )
    p_det.add_argument("--json", action="store_true", help="JSON 출력")
    p_det.set_defaults(func=_cmd_detail)

    # inspect
    p_ins = sub.add_parser(
        "inspect",
        help="검색 → 상위 후보 상세 본문/스펙 추출 → 전체 사진 다운로드 → AI 검수 리포트 생성",
    )
    p_ins.add_argument("query", nargs="?", help="검색어 (--targets 지정 시 생략 가능)")
    p_ins.add_argument("--targets", nargs="+", help="직접 검수할 매물 URL/PID 목록")
    p_ins.add_argument("--platform", choices=("all", "daangn", "bunjang"), default="all")
    p_ins.add_argument("--region", help="당근마켓 검색 지역명")
    p_ins.add_argument("--min-price", type=int, help="최소 가격(원)")
    p_ins.add_argument("--max-price", type=int, help="최대 가격(원)")
    p_ins.add_argument("--exclude", help="제목/요약 제외 키워드 (쉼표 구분)")
    p_ins.add_argument("--include-sold", action="store_true", help="예약중/판매완료 매물 포함")
    p_ins.add_argument("--include-ads", action="store_true", help="번개장터 광고 매물 포함")
    p_ins.add_argument(
        "--sort",
        choices=("latest", "price_asc", "price_desc", "score"),
        default="latest",
    )
    p_ins.add_argument("--limit", type=int, default=20, help="1차 검색 풀 최대 개수")
    p_ins.add_argument("--top", type=int, default=5, help="상세+사진 다운로드할 상위 후보 개수 (기본 5)")
    p_ins.add_argument("--out-dir", default="./artifacts/inspect", help="결과 및 사진 저장 디렉토리")
    p_ins.add_argument("--max-images", type=int, default=0, help="매물당 최대 다운로드 사진 수 (0=전체)")
    p_ins.add_argument("--no-images", action="store_true", help="사진 다운로드 건너뛰기")
    p_ins.add_argument("--json", action="store_true", help="manifest JSON stdout 출력")
    p_ins.set_defaults(func=_cmd_inspect)

    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("중단되었습니다.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1
