"""SSD 스펙 및 위험 신호 자동 추출 단위 테스트."""

from __future__ import annotations

import unittest

from junggo.specs import analyze_ssd_specs


class TestSsdSpecs(unittest.TestCase):
    def test_samsung_990_pro_2tb(self) -> None:
        sp = analyze_ssd_specs(
            "삼성 990 PRO M.2 NVMe 2TB 판매합니다",
            "국내 정품 스티커 있고 CrystalDiskInfo 99%입니다.",
            260000,
        )
        self.assertTrue(sp.is_ssd)
        self.assertEqual(sp.brand, "Samsung")
        self.assertEqual(sp.model, "990 PRO")
        self.assertEqual(sp.capacity_gb, 2000)
        self.assertEqual(sp.capacity_label, "2TB")
        self.assertEqual(sp.nand, "TLC")
        self.assertEqual(sp.dram, "LPDDR4")
        self.assertEqual(sp.rated_tbw, 1200)
        self.assertEqual(sp.price_per_tb, 130000)
        self.assertIn("domestic_official", sp.flags)
        self.assertIn("has_cdi_mention", sp.flags)
        self.assertTrue(any("가품" in w for w in sp.warnings))
        self.assertTrue(any("펌웨어" in w for w in sp.warnings))

    def test_samsung_pm9a1_oem_pull(self) -> None:
        sp = analyze_ssd_specs("삼성 PM9A1 1TB 노트북 적출 판매", "미사용 적출품입니다.", 95000)
        self.assertTrue(sp.is_ssd)
        self.assertEqual(sp.model, "PM9A1")
        self.assertTrue(sp.oem)
        self.assertIn("oem_pull", sp.flags)
        self.assertTrue(any("OEM/적출품" in w for w in sp.warnings))

    def test_sk_hynix_p41_2tb(self) -> None:
        sp = analyze_ssd_specs("SK하이닉스 Platinum P41 2TB", "미개봉 새제품", 250000)
        self.assertTrue(sp.is_ssd)
        self.assertEqual(sp.brand, "SK hynix")
        self.assertEqual(sp.model, "Platinum P41")
        self.assertEqual(sp.rated_tbw, 1500)
        self.assertIn("unopened", sp.flags)
        self.assertTrue(any("SLC 캐시" in w for w in sp.warnings))

    def test_solidigm_p41_plus_does_not_collide_with_p41(self) -> None:
        sp = analyze_ssd_specs("Solidigm P41 Plus 2TB", "단순 개봉", 160000)
        self.assertEqual(sp.brand, "Solidigm")
        self.assertEqual(sp.model, "P41 Plus")
        self.assertEqual(sp.nand, "QLC")
        self.assertTrue(any("QLC" in w for w in sp.warnings))

    def test_wd_sn850x_heatsink(self) -> None:
        sp = analyze_ssd_specs("WD Black SN850X 2TB 방열판 모델", "PS5용", 240000)
        self.assertEqual(sp.brand, "WD")
        self.assertEqual(sp.model, "Black SN850X")
        self.assertIn("heatsink", sp.flags)
        self.assertEqual(sp.dram, "DDR4")

    def test_crucial_p3_plus_qlc(self) -> None:
        sp = analyze_ssd_specs("Crucial P3 Plus 2TB NVMe", "", 150000)
        self.assertEqual(sp.brand, "Crucial")
        self.assertEqual(sp.model, "P3 Plus")
        self.assertEqual(sp.nand, "QLC")
        self.assertEqual(sp.rated_tbw, 440)
        self.assertTrue(any("QLC" in w for w in sp.warnings))

    def test_samsung_980pro_no_space_does_not_match_980(self) -> None:
        sp = analyze_ssd_specs("Samsung 980PRO 1TB", "", 110000)
        self.assertEqual(sp.brand, "Samsung")
        self.assertEqual(sp.model, "980 PRO")

    def test_multi_item_bait_listing(self) -> None:
        sp = analyze_ssd_specs(
            "삼성 990 PRO 2TB, SK하이닉스 P41 2TB 등 ssd 판매해요",
            "삼성 256GB / 50,000원\n삼성 990 PRO 2TB / 300,000원\n개당 가격입니다.",
            50000,
        )
        self.assertIn("multi_item_listing", sp.flags)
        self.assertIsNone(sp.price_per_tb)
        self.assertTrue(any("다품목" in w for w in sp.warnings))

    def test_almost_new_is_not_flagged_unopened(self) -> None:
        sp = analyze_ssd_specs(
            "삼성 990 PRO 2TB",
            "상태 깔끔하고 거의 새상품입니다",
            475000,
        )
        self.assertNotIn("unopened", sp.flags)

    def test_non_ssd_listing(self) -> None:
        sp = analyze_ssd_specs("아이폰 15 프로 256GB 자급제", "배터리 성능 92%", 1050000)
        self.assertFalse(sp.is_ssd)
        self.assertIsNone(sp.model)
        self.assertIsNone(sp.price_per_tb)


if __name__ == "__main__":
    unittest.main()
