"""파서, 이미지 확장자 판별, 플랫폼 감지 및 필터/정렬 단위 테스트."""

from __future__ import annotations

import json
import unittest

from junggo.bunjang import (
    expand_bunjang_images,
    parse_bunjang_detail_payload,
    parse_bunjang_pid,
    parse_bunjang_search_payload,
)
from junggo.cli import detect_target_platform, filter_and_sort_listings
from junggo.daangn import (
    extract_daangn_short_id,
    parse_daangn_detail_context,
    parse_daangn_search_context,
)
from junggo.http_utils import extract_remix_context, parse_price, sniff_image_ext
from junggo.models import ListingSummary


class TestHttpUtils(unittest.TestCase):
    def test_extract_remix_context_with_semicolon_braces_inside_string(self) -> None:
        valid_payload = {
            "state": {
                "loaderData": {
                    "routes/_buy-sell-shell": {
                        "note": "text with }; </script> inside string",
                        "buySellArticles": [{"title": "990 PRO"}],
                    }
                }
            }
        }
        html = (
            "<html><head><script>"
            f"window.__remixContext = {json.dumps(valid_payload, ensure_ascii=False)};"
            "window.__extra = 1;</script></head></html>"
        )
        parsed = extract_remix_context(html)
        self.assertEqual(
            parsed["state"]["loaderData"]["routes/_buy-sell-shell"]["note"],
            "text with }; </script> inside string",
        )

    def test_sniff_image_ext(self) -> None:
        webp_bytes = b"RIFF\x12\x34\x56\x78WEBPVP8 "
        jpg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF"
        png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
        gif_bytes = b"GIF89a\x01\x00"

        self.assertEqual(sniff_image_ext(webp_bytes, "image/jpeg"), ".webp")
        self.assertEqual(sniff_image_ext(jpg_bytes, None), ".jpg")
        self.assertEqual(sniff_image_ext(png_bytes, None), ".png")
        self.assertEqual(sniff_image_ext(gif_bytes, None), ".gif")
        self.assertEqual(sniff_image_ext(b"unknown", "image/webp"), ".webp")
        self.assertEqual(sniff_image_ext(b"unknown", None), ".bin")

    def test_parse_price(self) -> None:
        self.assertEqual(parse_price("50000.0"), 50000)
        self.assertEqual(parse_price("250,000원"), 250000)
        self.assertEqual(parse_price(0), 0)
        self.assertIsNone(parse_price(""))
        self.assertIsNone(parse_price(None))


class TestDaangnParsers(unittest.TestCase):
    def test_parse_daangn_search_context_filters_status(self) -> None:
        ctx = {
            "state": {
                "loaderData": {
                    "routes/_buy-sell-shell": {
                        "searchRegion": {"id": "6035", "name": "역삼동"},
                        "buySellArticles": [
                            {
                                "id": "/kr/buy-sell/ssd-2tb-abc123def/",
                                "href": "/kr/buy-sell/ssd-2tb-abc123def/",
                                "title": "삼성 990 PRO 2TB",
                                "price": "50000.0",
                                "status": "Ongoing",
                                "region": {"name": "역삼동"},
                                "createdAt": "2026-12-01T10:00:00Z",
                                "boostedAt": "2026-12-03T10:00:00Z",
                            },
                            {
                                "id": "/kr/buy-sell/ssd-sold-xyz987/",
                                "href": "/kr/buy-sell/ssd-sold-xyz987/",
                                "title": "판매완료 SSD",
                                "price": "100000",
                                "status": "Closed",
                                "region": {"name": "역삼동"},
                            },
                        ],
                    }
                }
            }
        }
        items, meta = parse_daangn_search_context(ctx, only_on_sale=True, limit=10)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].price, 50000)
        self.assertEqual(items[0].id, "abc123def")
        self.assertEqual(meta["effective_region"]["id"], "6035")

        all_items, _ = parse_daangn_search_context(ctx, only_on_sale=False, limit=10)
        self.assertEqual(len(all_items), 2)

    def test_parse_daangn_detail_context_images_and_seller(self) -> None:
        ctx = {
            "state": {
                "loaderData": {
                    "routes/_buy-sell-shell.kr.buy-sell.$buy_sell_id": {
                        "product": {
                            "id": "/kr/buy-sell/samsung-990-pro-2tb-3m84empqicrx/",
                            "dbId": 999111,
                            "title": "삼성 990 PRO 2TB",
                            "content": "정상작동합니다.\n수명 99%",
                            "price": "260000.0",
                            "status": "Ongoing",
                            "viewCount": 120,
                            "chatCount": 3,
                            "favoriteCount": 11,
                            "images": [
                                "https://img.example.com/1.webp",
                                "https://img.example.com/2.webp",
                                "https://img.example.com/3.webp",
                            ],
                            "region": {
                                "name": "역삼동",
                                "name1": "서울특별시",
                                "name2": "강남구",
                                "name3": "역삼동",
                            },
                            "seller": {
                                "id": "/kr/users/seller-1/",
                                "nickname": "쿨거래",
                                "score": 41.2,
                                "webCrawlNotAllowed": False,
                                "articles": [{"id": "a"}, {"id": "b"}, {"id": "c"}],
                            },
                            "keywords": ["SSD", "2TB"],
                        }
                    }
                }
            }
        }
        det = parse_daangn_detail_context(ctx, "https://www.daangn.com/kr/buy-sell/x-3m84empqicrx/")
        self.assertEqual(det.id, "3m84empqicrx")
        self.assertEqual(det.price, 260000)
        self.assertEqual(len(det.images), 3)
        self.assertEqual(det.region, "서울특별시 강남구 역삼동")
        self.assertIsNotNone(det.seller)
        self.assertEqual(det.seller.name, "쿨거래")
        self.assertEqual(det.seller.manner_temp, 41.2)
        self.assertEqual(det.seller.other_listings_count, 3)
        self.assertFalse(hasattr(det.seller, "articles"))

    def test_extract_daangn_short_id(self) -> None:
        self.assertEqual(
            extract_daangn_short_id("https://www.daangn.com/kr/buy-sell/ssd-3m84empqicrx/"),
            "3m84empqicrx",
        )


class TestBunjangParsers(unittest.TestCase):
    def test_expand_bunjang_images(self) -> None:
        tpl = "https://media.bunjang.co.kr/product/457209238_{cnt}_1796430418_w{res}.jpg"
        urls = expand_bunjang_images(tpl, 4, resolution=1200)
        self.assertEqual(
            urls,
            [
                "https://media.bunjang.co.kr/product/457209238_1_1796430418_w1200.jpg",
                "https://media.bunjang.co.kr/product/457209238_2_1796430418_w1200.jpg",
                "https://media.bunjang.co.kr/product/457209238_3_1796430418_w1200.jpg",
                "https://media.bunjang.co.kr/product/457209238_4_1796430418_w1200.jpg",
            ],
        )
        single = expand_bunjang_images("https://media.bunjang.co.kr/product/123_w{res}.jpg", 3)
        self.assertEqual(single, ["https://media.bunjang.co.kr/product/123_w1200.jpg"])

    def test_parse_bunjang_search_filters_ads_and_sold(self) -> None:
        payload = {
            "data": {
                "searchSpec": {
                    "uiBlockList": [
                        {
                            "searchResponse": {
                                "totalCount": 3,
                                "data": [
                                    {
                                        "type": "EXT_AD",
                                        "pid": "1",
                                        "name": "외부광고",
                                    },
                                    {
                                        "type": "PRODUCT",
                                        "pid": 100,
                                        "name": "파워광고 SSD",
                                        "price": 100000,
                                        "status": "SELLING",
                                        "ad": True,
                                    },
                                    {
                                        "type": "PRODUCT",
                                        "pid": 101,
                                        "name": "판매완료 SSD",
                                        "price": 150000,
                                        "status": "SOLD_OUT",
                                        "ad": False,
                                    },
                                    {
                                        "type": "PRODUCT",
                                        "pid": 102,
                                        "name": "정상 판매중 990 PRO 2TB",
                                        "price": 240000,
                                        "status": "SELLING",
                                        "ad": False,
                                        "productImage": "https://media.bunjang.co.kr/product/102_1_w{res}.jpg",
                                    },
                                ],
                            }
                        }
                    ]
                }
            }
        }
        items, _ = parse_bunjang_search_payload(payload, only_on_sale=True, include_ads=False)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].id, "102")
        self.assertEqual(items[0].price, 240000)

    def test_parse_bunjang_detail_payload(self) -> None:
        payload = {
            "data": {
                "product": {
                    "pid": 457209238,
                    "name": "삼성 990 PRO 2TB",
                    "description": "상세 본문 전체 내용",
                    "price": 270000,
                    "condition": "LIKE_NEW",
                    "saleStatus": "SELLING",
                    "imageUrl": "https://media.bunjang.co.kr/product/457209238_{cnt}_w{res}.jpg",
                    "imageCount": 3,
                    "metrics": {"favoriteCount": 5, "buntalkCount": 2, "viewCount": 88},
                    "categories": [{"name": "디지털"}, {"name": "SSD"}],
                    "trades": [{"title": "배송비", "contents": ["일반 4,000원"]}],
                },
                "shop": {
                    "uid": 82224714,
                    "name": "테스트상점",
                    "reviewRating": 4.9,
                    "reviewCount": 31,
                    "salesCount": 55,
                },
            }
        }
        det = parse_bunjang_detail_payload(payload, "457209238")
        self.assertEqual(det.condition, "사용감 없음")
        self.assertEqual(det.category, "디지털 > SSD")
        self.assertEqual(det.shipping_fee, "일반 4,000원")
        self.assertEqual(len(det.images), 3)
        self.assertEqual(det.seller.name, "테스트상점")

    def test_parse_bunjang_pid(self) -> None:
        self.assertEqual(parse_bunjang_pid("457209238"), "457209238")
        self.assertEqual(parse_bunjang_pid("bj:457209238"), "457209238")
        self.assertEqual(parse_bunjang_pid("https://m.bunjang.co.kr/products/457209238"), "457209238")


class TestCliHelpers(unittest.TestCase):
    def test_detect_target_platform(self) -> None:
        self.assertEqual(detect_target_platform("457209238"), "bunjang")
        self.assertEqual(detect_target_platform("bj:457209238"), "bunjang")
        self.assertEqual(detect_target_platform("https://m.bunjang.co.kr/products/12345"), "bunjang")
        self.assertEqual(detect_target_platform("https://www.daangn.com/kr/buy-sell/abc-123/"), "daangn")
        self.assertEqual(detect_target_platform("daangn:/kr/buy-sell/abc-123/"), "daangn")
        with self.assertRaises(ValueError):
            detect_target_platform("https://example.com/item/1")

    def test_filter_and_sort_listings(self) -> None:
        items = [
            ListingSummary(platform="bunjang", id="1", title="990 PRO 2TB 매입합니다", price=200000),
            ListingSummary(platform="daangn", id="2", title="990 PRO 2TB", price=280000),
            ListingSummary(platform="bunjang", id="3", title="990 PRO 2TB 미개봉", price=250000),
            ListingSummary(platform="daangn", id="4", title="가격협의 SSD", price=None),
        ]
        res = filter_and_sort_listings(
            items,
            min_price=180000,
            max_price=300000,
            exclude=["매입"],
            sort="price_asc",
        )
        self.assertEqual([x.id for x in res], ["3", "2"])


if __name__ == "__main__":
    unittest.main()
