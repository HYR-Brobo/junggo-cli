# junggo (junggo-cli) — 당근마켓·번개장터 통합 조회·상세·전체사진 다운로드 CLI

당근마켓과 번개장터의 공개 웹/API 데이터를 외부 패키지 의존성 없이 **Python 3.10+ 표준 라이브러리만으로** 조회하고, **매물의 모든 상세 고해상도 사진(1~N장)**을 로컬에 내려받아 AI 비전(CrystalDiskInfo·제품 라벨·정품 스티커 판독)이나 사람이 바로 검수할 수 있도록 만든 CLI 도구입니다.

## 주요 기능

- **통합 검색 (`search`)**: 당근마켓(지역 필터 지원) + 번개장터(전국) 동시 검색, 가격 범위(`--min-price`, `--max-price`), 제외어(`--exclude`), 판매중/광고 필터, 정렬(`latest`, `price_asc`, `price_desc`, `score`), JSON 출력.
- **상세 조회 + 전체 고해상도 사진 다운로드 (`detail`)**:
  - 번개장터 `imageCount` + `{cnt}` 템플릿을 모두 확장해 **전체 상세 사진**을 `1200px` 해상도로 다운로드합니다. (실제 바이트의 매직 시그니처를 검사해 `.webp`/`.jpg`/`.png` 확장자를 정확히 저장)
  - 당근마켓 Remix SSR 데이터에서 **전체 1440px 상세 사진**, 본문 전문, 판매자 매너온도 등을 추출합니다.
- **원샷 검수 파이프라인 (`inspect`)**: 검색 → 상위 `--top N`개 후보의 상세 본문 + 스펙 분석 + 전체 사진 다운로드 → `manifest.json` 및 `summary.md` 생성.
- **SSD 스펙·위험 신호 자동 추출 (`--specs`)**: 삼성 990 PRO/980 PRO/PM9A1, SK하이닉스 P41/P31, WD SN850X/SN770, Crucial T500/P3 Plus 등 주요 모델의 인터페이스, DRAM 유무, TLC/QLC, 공식 TBW, TB당 가격, 위험 플래그(OEM 적출품, 다품목 미끼 가격, 가품 주의, 초기 펌웨어 이슈 이력) 자동 표시.

---

## 설치 및 실행

외부 런타임 의존성이 없으므로 저장소 루트에서 editable 설치하거나 바로 `python -m junggo`로 실행할 수 있습니다.

```bash
# editable 설치 (권장)
pip install -e .

# 설치 없이 바로 실행
python -m junggo --help
```

---

## 사용 예시

### 1. 당근마켓 지역 확인
```bash
junggo regions 판교동 --json
```

### 2. 당근 + 번장 통합 검색 (SSD 스펙 분석 포함)
```bash
junggo search "삼성 990 pro 2tb" --region 강남구 --min-price 150000 --max-price 450000 --specs
```

### 3. 단건 상세 조회 및 전체 사진 저장
```bash
# 번개장터 상품 ID 또는 URL
junggo detail 457209238 --download-images ./downloads

# 당근마켓 상품 URL
junggo detail "https://www.daangn.com/kr/buy-sell/..." --download-images ./downloads
```

### 4. AI 검수용 2단계 원샷 파이프라인 (`inspect`)
후보 5개의 상세 본문, SSD 스펙 분석, **전체 사진**을 한 폴더에 내려받고 `summary.md`와 `manifest.json`을 생성합니다.

```bash
junggo inspect "삼성 990 pro 2tb" \
  --region 강남구 \
  --exclude "매입,삽니다,방열판만" \
  --sort price_asc \
  --top 5 \
  --out-dir ./artifacts/ssd_check
```

이미 눈여겨본 매물 몇 개만 바로 모아서 검수할 수도 있습니다:
```bash
junggo inspect --targets bj:457209238 "https://www.daangn.com/kr/buy-sell/..." --out-dir ./artifacts/picked
```

생성된 `./artifacts/ssd_check/summary.md`와 각 폴더(`bunjang_<pid>/01.webp`, `02.webp`, ...)의 이미지를 AI에게 읽히면 CrystalDiskInfo 수명/TBW·모델 라벨·정품 스티커까지 포함한 최종 구매 판단을 받을 수 있습니다.

---

## 주의사항
- 공개 웹 페이지 및 비인증 공개 API를 **읽기 전용**으로 조회하며, 로그인·찜·채팅·자동 구매 기능은 포함하지 않습니다.
- 개인 조사·구매 참고 용도로만 사용하시고, 과도한 반복 호출이나 대량 스크래핑은 각 서비스 약관에 위배될 수 있으므로 삼가세요.
