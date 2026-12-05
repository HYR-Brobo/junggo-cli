"""SSD/저장장치 모델 카탈로그 및 스펙·위험신호 자동 분석기."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .models import SpecAnalysis


@dataclass(frozen=True)
class SsdCatalogEntry:
    brand: str
    model: str
    interface: str
    form_factor: str
    dram: str
    nand: str
    oem: bool
    tbw_per_tb: int
    aliases: tuple[str, ...]
    known_issues: tuple[str, ...] = ()
    fake_risk: bool = False


# 구체적이고 긴 모델명이 먼저 매칭되도록 정렬/배치한다.
SSD_CATALOG: tuple[SsdCatalogEntry, ...] = (
    SsdCatalogEntry(
        brand="Samsung",
        model="9100 PRO",
        interface="PCIe 5.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4X",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("9100 pro", "9100pro", "9100 프로"),
        fake_risk=True,
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="990 PRO",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("990 pro", "990pro", "990 프로"),
        known_issues=("초기 펌웨어 수명 급감 이슈 이력 — 사진/문의로 펌웨어 버전 및 건강상태 확인 권장",),
        fake_risk=True,
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="990 EVO Plus",
        interface="PCIe 4.0 x4 / 5.0 x2 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("990 evo plus", "990evo plus", "990 에보 플러스", "samsung 990 evo plus", "삼성 990 evo plus"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="990 EVO",
        interface="PCIe 4.0 x4 / 5.0 x2 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("990 evo", "990evo", "990 에보"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="980 PRO",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("980 pro", "980pro", "980 프로", "samsung 980 pro", "삼성 980 pro"),
        known_issues=("초기 펌웨어(3B2QGXA7 등) 배드섹터/수명 급감 이슈 이력 — 사진으로 펌웨어 및 건강상태 확인 권장",),
        fake_risk=True,
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="970 EVO Plus",
        interface="PCIe 3.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("970 evo plus", "970evo plus", "970 에보 플러스"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="970 PRO",
        interface="PCIe 3.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="MLC",
        oem=False,
        tbw_per_tb=1200,
        aliases=("970 pro", "970pro"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="980",
        interface="PCIe 3.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("삼성 980", "samsung 980", "mz-v8v"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="PM9A1",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=True,
        tbw_per_tb=600,
        aliases=("pm9a1", "mzvl2"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="PM9A3",
        interface="PCIe 4.0 x4 (NVMe Enterprise)",
        form_factor="M.2 / U.2 / E1.S",
        dram="DDR4",
        nand="TLC",
        oem=True,
        tbw_per_tb=1800,
        aliases=("pm9a3",),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="PM981a",
        interface="PCIe 3.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=True,
        tbw_per_tb=600,
        aliases=("pm981a", "pm981"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="PM9C1a",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280/2242/2230",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=True,
        tbw_per_tb=600,
        aliases=("pm9c1a", "pm9c1"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="870 EVO",
        interface="SATA 6Gb/s",
        form_factor="2.5-inch",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("870 evo", "870evo", "870 에보"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="870 QVO",
        interface="SATA 6Gb/s",
        form_factor="2.5-inch",
        dram="LPDDR4",
        nand="QLC",
        oem=False,
        tbw_per_tb=360,
        aliases=("870 qvo", "870qvo"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="860 EVO",
        interface="SATA 6Gb/s",
        form_factor="2.5-inch / M.2",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("860 evo", "860evo"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="T9",
        interface="USB 3.2 Gen 2x2 (20Gbps)",
        form_factor="Portable",
        dram="Unknown",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("삼성 t9", "samsung t9"),
    ),
    SsdCatalogEntry(
        brand="Samsung",
        model="T7",
        interface="USB 3.2 Gen 2 (10Gbps)",
        form_factor="Portable",
        dram="Unknown",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("삼성 t7", "samsung t7", "t7 shield"),
    ),
    SsdCatalogEntry(
        brand="SK hynix",
        model="Platinum P41",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=750,
        aliases=("platinum p41", "플래티넘 p41", "하이닉스 p41", "hynix p41", "p41"),
        known_issues=("SLC 캐시 쓰기 속도 저하 이슈 이력 — 펌웨어 업데이트 여부 확인 권장",),
        fake_risk=True,
    ),
    SsdCatalogEntry(
        brand="SK hynix",
        model="Gold P31",
        interface="PCIe 3.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=750,
        aliases=("gold p31", "골드 p31", "하이닉스 p31", "hynix p31", "p31"),
    ),
    SsdCatalogEntry(
        brand="SK hynix",
        model="Beetle X31",
        interface="USB 3.2 Gen 2 (10Gbps)",
        form_factor="Portable",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("beetle x31", "비틀 x31", "x31"),
    ),
    SsdCatalogEntry(
        brand="SK hynix",
        model="PC801",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=True,
        tbw_per_tb=600,
        aliases=("pc801",),
    ),
    SsdCatalogEntry(
        brand="SK hynix",
        model="BC901",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280/2242/2230",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=True,
        tbw_per_tb=400,
        aliases=("bc901",),
    ),
    SsdCatalogEntry(
        brand="SK hynix",
        model="BC711",
        interface="PCIe 3.0 x4 (NVMe)",
        form_factor="M.2 2280/2242/2230",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=True,
        tbw_per_tb=400,
        aliases=("bc711",),
    ),
    SsdCatalogEntry(
        brand="Solidigm",
        model="P44 Pro",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=750,
        aliases=("p44 pro", "p44pro", "솔리다임 p44"),
    ),
    SsdCatalogEntry(
        brand="Solidigm",
        model="P41 Plus",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="QLC",
        oem=False,
        tbw_per_tb=400,
        aliases=("p41 plus", "p41plus", "solidigm p41 plus", "솔리다임 p41 plus"),
    ),
    SsdCatalogEntry(
        brand="WD",
        model="Black SN850X",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("sn850x", "sn 850x"),
        fake_risk=True,
    ),
    SsdCatalogEntry(
        brand="WD",
        model="Black SN850",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("sn850",),
    ),
    SsdCatalogEntry(
        brand="WD",
        model="Black SN770",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("sn770",),
    ),
    SsdCatalogEntry(
        brand="WD",
        model="Black SN750",
        interface="PCIe 3.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("sn750",),
    ),
    SsdCatalogEntry(
        brand="WD",
        model="Blue SN580",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("sn580",),
    ),
    SsdCatalogEntry(
        brand="WD",
        model="Blue SN570",
        interface="PCIe 3.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("sn570",),
    ),
    SsdCatalogEntry(
        brand="WD",
        model="SN740",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2230 / 2280",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=True,
        tbw_per_tb=500,
        aliases=("sn740",),
    ),
    SsdCatalogEntry(
        brand="Crucial",
        model="T700",
        interface="PCIe 5.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("crucial t700", "마이크론 t700", "t700"),
    ),
    SsdCatalogEntry(
        brand="Crucial",
        model="T500",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="LPDDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("crucial t500", "마이크론 t500", "t500"),
    ),
    SsdCatalogEntry(
        brand="Crucial",
        model="P5 Plus",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("p5 plus", "p5plus"),
    ),
    SsdCatalogEntry(
        brand="Crucial",
        model="P3 Plus",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="QLC",
        oem=False,
        tbw_per_tb=220,
        aliases=("p3 plus", "p3plus", "crucial p3 plus", "마이크론 p3 plus"),
    ),
    SsdCatalogEntry(
        brand="Crucial",
        model="P3",
        interface="PCIe 3.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="QLC",
        oem=False,
        tbw_per_tb=220,
        aliases=("crucial p3", "마이크론 p3"),
    ),
    SsdCatalogEntry(
        brand="Crucial",
        model="MX500",
        interface="SATA 6Gb/s",
        form_factor="2.5-inch",
        dram="DDR3L",
        nand="TLC",
        oem=False,
        tbw_per_tb=360,
        aliases=("mx500",),
    ),
    SsdCatalogEntry(
        brand="Kioxia",
        model="Exceria Pro",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=400,
        aliases=("exceria pro", "엑세리아 프로"),
    ),
    SsdCatalogEntry(
        brand="Kioxia",
        model="Exceria Plus G3",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=False,
        tbw_per_tb=600,
        aliases=("exceria plus g3", "엑세리아 플러스 g3"),
    ),
    SsdCatalogEntry(
        brand="Seagate",
        model="FireCuda 530",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=1275,
        aliases=("firecuda 530", "파이어쿠다 530"),
    ),
    SsdCatalogEntry(
        brand="Kingston",
        model="KC3000",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=800,
        aliases=("kc3000",),
    ),
    SsdCatalogEntry(
        brand="Kingston",
        model="Fury Renegade",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DDR4",
        nand="TLC",
        oem=False,
        tbw_per_tb=1000,
        aliases=("fury renegade",),
    ),
    SsdCatalogEntry(
        brand="Kingston",
        model="NV2",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="TLC/QLC 혼용",
        oem=False,
        tbw_per_tb=320,
        aliases=("kingston nv2", "킹스톤 nv2", "nv2"),
    ),
    SsdCatalogEntry(
        brand="Lexar",
        model="NM790",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=False,
        tbw_per_tb=1000,
        aliases=("nm790",),
    ),
    SsdCatalogEntry(
        brand="Fanxiang",
        model="S880",
        interface="PCIe 4.0 x4 (NVMe)",
        form_factor="M.2 2280",
        dram="DRAM-less (HMB)",
        nand="TLC",
        oem=False,
        tbw_per_tb=700,
        aliases=("s880",),
    ),
)

_CAPACITY_RE = re.compile(
    r"(?<![0-9.])(\d{1,4}(?:\.\d+)?)\s*(TB|GB|테라|기가)(?![a-zA-Z])",
    re.IGNORECASE,
)

_SSD_HINT_RE = re.compile(
    r"(ssd|nvme|m\.2|sata|pcie|tbw|crystaldisk|크리스탈디스크|외장하드|저장장치)",
    re.IGNORECASE,
)

_KNOWN_CAPACITIES_GB = {120, 128, 240, 250, 256, 480, 500, 512, 960, 1000, 1024, 2000, 2048, 4000, 4096, 8000, 8192}


_BRAND_PREFIXES = (
    "samsung ",
    "삼성 ",
    "sk hynix ",
    "하이닉스 ",
    "hynix ",
    "crucial ",
    "마이크론 ",
    "wd ",
    "solidigm ",
    "솔리다임 ",
    "kingston ",
    "킹스톤 ",
)


def _alias_sort_key(pair: tuple[str, SsdCatalogEntry]) -> tuple[int, int]:
    alias = pair[0]
    stripped = alias
    for pref in _BRAND_PREFIXES:
        if stripped.startswith(pref):
            stripped = stripped[len(pref) :]
            break
    return (len(stripped), len(alias))


_SORTED_ALIASES: tuple[tuple[str, SsdCatalogEntry], ...] = tuple(
    sorted(
        ((alias, entry) for entry in SSD_CATALOG for alias in entry.aliases),
        key=_alias_sort_key,
        reverse=True,
    )
)


def _match_catalog(text_lower: str) -> SsdCatalogEntry | None:
    for alias, entry in _SORTED_ALIASES:
        pattern = rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])"
        if re.search(pattern, text_lower):
            return entry
    return None


def _parse_capacities(text: str) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    seen_gb: set[int] = set()
    for m in _CAPACITY_RE.finditer(text):
        num = float(m.group(1))
        unit = m.group(2).lower()
        if unit in ("tb", "테라"):
            gb = int(round(num * 1000))
            label = f"{int(num) if num.is_integer() else num}TB"
        else:
            gb = int(round(num))
            label = f"{gb}GB"
        if gb not in _KNOWN_CAPACITIES_GB:
            continue
        if gb not in seen_gb:
            seen_gb.add(gb)
            found.append((gb, label))
    return found


def analyze_ssd_specs(
    title: str,
    description: str | None = None,
    price: int | None = None,
) -> SpecAnalysis:
    """제목·본문·가격에서 SSD 모델 스펙 및 거래 위험 신호 추출."""
    title_clean = title or ""
    desc_clean = description or ""
    combined = f"{title_clean}\n{desc_clean}".strip()
    lower = combined.lower()

    catalog_hit = _match_catalog(lower)
    title_caps = _parse_capacities(title_clean)
    all_caps = _parse_capacities(combined)

    cap_gb: int | None = None
    cap_label: str | None = None
    if title_caps:
        cap_gb, cap_label = title_caps[0]
    elif all_caps:
        cap_gb, cap_label = all_caps[0]

    has_ssd_hint = bool(_SSD_HINT_RE.search(combined))
    is_ssd = catalog_hit is not None or has_ssd_hint

    flags: list[str] = []
    warnings: list[str] = []
    notes: list[str] = []

    if re.search(
        r"(?:미개봉|unopened|sealed|(?<!거의\s)(?<!거의)(?:새제품|새상품)(?!\s*(?:급|수준|같|처럼)))",
        lower,
    ):
        flags.append("unopened")
    if re.search(r"(적출|벌크|oem|노트북\s*분리|완본체\s*분리)", lower):
        flags.append("oem_pull")
    if re.search(r"(방열판|heatsink|히트싱크)", lower):
        flags.append("heatsink")
    if re.search(r"(국내\s*정품|정식\s*수입|정품\s*스티커|한성|인텍|씨넥스|대원|피씨디렉트|as\s*가능|보증)", lower):
        flags.append("domestic_official")
    if re.search(r"(크리스탈|crystaldisk|cdi|매지션|magician|건강\s*상태|수명\s*\d+%|tbw|사용시간)", lower):
        flags.append("has_cdi_mention")

    multi_price_lines = len(re.findall(r"\d{1,3}(?:,\d{3})+\s*원", desc_clean)) >= 2
    has_multi_word = bool(re.search(r"(개당\s*가격|각개|일괄\s*판매|개별\s*판매|등\s*ssd)", lower))
    multi_item = len(all_caps) >= 2 and (multi_price_lines or has_multi_word)
    if multi_item:
        flags.append("multi_item_listing")
        warnings.append("다품목 일괄/개별 게시글 — 표기 가격이 대표(최저)가일 수 있음")

    if re.search(r"(삽니다|구매합니다|매입\s*합니다|매입합니다|구해요)", lower):
        flags.append("possible_wanted_or_buy_post")
        warnings.append("판매글이 아닌 매입/구매 희망글일 수 있음")

    brand = catalog_hit.brand if catalog_hit else None
    model = catalog_hit.model if catalog_hit else None
    interface = catalog_hit.interface if catalog_hit else None
    form_factor = catalog_hit.form_factor if catalog_hit else None
    dram = catalog_hit.dram if catalog_hit else None
    nand = catalog_hit.nand if catalog_hit else None
    oem = catalog_hit.oem if catalog_hit else ("oem_pull" in flags if is_ssd else None)

    rated_tbw: int | None = None
    if catalog_hit and cap_gb:
        tb_factor = cap_gb / 1024 if cap_gb in (1024, 2048, 4096, 8192, 512, 256, 128) else cap_gb / 1000
        rated_tbw = max(1, int(round(catalog_hit.tbw_per_tb * tb_factor)))

    if not interface and is_ssd:
        if "nvme" in lower or "pcie" in lower or "m.2" in lower:
            interface = "NVMe (추정)"
        elif "sata" in lower or "2.5" in lower:
            interface = "SATA (추정)"

    if (oem or "oem_pull" in flags) and is_ssd:
        warnings.append("OEM/적출품 — 국내 정식 소비자 AS 불가/제한 가능")
    if nand and "QLC" in nand:
        warnings.append("QLC 낸드(또는 혼용) — 쓰기 내구성(TBW) 및 대용량 지속 쓰기 속도 저하 주의")
    if catalog_hit and catalog_hit.fake_risk:
        warnings.append("인기 모델 가품 주의 — 사진의 라벨·시리얼·CrystalDiskInfo 확인 필수")
    if catalog_hit and catalog_hit.known_issues:
        warnings.extend(catalog_hit.known_issues)

    price_per_tb: int | None = None
    if is_ssd and price is not None and price > 0 and cap_gb and cap_gb >= 240 and not multi_item:
        tb_val = cap_gb / 1024 if cap_gb in (256, 512, 1024, 2048, 4096, 8192) else cap_gb / 1000
        if tb_val > 0:
            price_per_tb = int(round(price / tb_val))

    if is_ssd and "has_cdi_mention" not in flags and "unopened" not in flags:
        notes.append("본문에 CrystalDiskInfo/수명 수치 미기재 — 사진에서 SMART 스크린샷 확인 필요")

    return SpecAnalysis(
        is_ssd=is_ssd,
        brand=brand,
        model=model,
        capacity_gb=cap_gb,
        capacity_label=cap_label,
        price_per_tb=price_per_tb,
        interface=interface,
        form_factor=form_factor,
        dram=dram,
        nand=nand,
        oem=oem,
        rated_tbw=rated_tbw,
        flags=flags,
        warnings=warnings,
        notes=notes,
    )
