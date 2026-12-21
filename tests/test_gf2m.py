"""
[GRUP 1] Problem 1 (GF(2^m)) kabul testleri.

AGENTS.md Bölüm 7.1'deki kabul değerleri burada doğrulanır.
`python -m unittest discover -s tests -v` ile çalıştırılır.
"""

import re
import unittest

from src.contracts import GFElemanBilgi
from src.gf2m import (
    GF2m,
    indirgenemez_mi,
    polinom_ayristir,
    polinom_metne_cevir,
)


class TestPolinom(unittest.TestCase):
    def test_ayristirma_dort_bicim(self) -> None:
        # Aynı polinom (x^4 + x + 1) dört farklı biçimde de 0b10011 olmalı.
        self.assertEqual(polinom_ayristir("x^4 + x + 1"), 0b10011)
        self.assertEqual(polinom_ayristir("10011"), 0b10011)
        self.assertEqual(polinom_ayristir("0x13"), 0b10011)
        self.assertEqual(polinom_ayristir(19), 0b10011)

    def test_ikili_onek_ve_sifir_terimi(self) -> None:
        for metin in ["0b10011", "0B10011", "x^4 + x + 1 + 0", "0 + x^4 + x + 1"]:
            with self.subTest(metin=metin):
                self.assertEqual(polinom_ayristir(metin), 0b10011)

    def test_metne_cevir(self) -> None:
        self.assertEqual(polinom_metne_cevir(0b1011), "x^3 + x + 1")
        self.assertEqual(polinom_metne_cevir(0b10011), "x^4 + x + 1")
        self.assertEqual(polinom_metne_cevir(0), "0")

    def test_gecersiz_girdi_valueerror(self) -> None:
        for kotu in ["", "x^", "y + 1", "0xZZ", "0b", "0b12", "x^4 +", "12", -3]:
            with self.assertRaises(ValueError):
                polinom_ayristir(kotu)

    def test_indirgenemezlik(self) -> None:
        self.assertTrue(indirgenemez_mi("x^4 + x + 1"))
        self.assertFalse(indirgenemez_mi("x^4 + 1"))
        # AGENTS 7.1: m = 4'teki indirgenemez polinomlar yalnızca bunlardır.
        indirgenemezler = [p for p in range(0b10000, 0b100000) if indirgenemez_mi(p)]
        self.assertEqual(indirgenemezler, [0b10011, 0b11001, 0b11111])


class TestGF2m(unittest.TestCase):
    def test_gf2_4_elemanlar_ve_aritmetik(self) -> None:
        gf = GF2m("x^4 + x + 1")
        self.assertEqual(gf.m, 4)
        self.assertEqual(gf.boyut, 16)
        self.assertTrue(gf.ilkel_mi)
        self.assertEqual(gf.uretec, 2)
        self.assertEqual(set(gf.elemanlar("polinom")), set(range(16)))
        self.assertEqual(set(gf.elemanlar("kuvvet")), set(range(16)))
        # AGENTS 7.1 kabul dizisi: α^0 .. α^14.
        self.assertEqual(
            gf.elemanlar("kuvvet")[1:],
            [1, 2, 4, 8, 3, 6, 12, 11, 5, 10, 7, 14, 15, 13, 9],
        )

        tablo = gf.eleman_tablosu()
        self.assertEqual(len(tablo), 16)
        self.assertIsInstance(tablo[0], GFElemanBilgi)
        self.assertIsNone(tablo[0].kuvvet_indeksi)
        self.assertEqual(tablo[0].kuvvet, "-")
        # 11 elemanının tüm gösterimleri (AGENTS 7.1 örnek satırı).
        e11 = tablo[11]
        self.assertEqual(e11.ondalik, 11)
        self.assertEqual(e11.ikili, "1011")
        self.assertEqual(e11.hex, "0xB")
        self.assertEqual(e11.polinom, "x^3 + x + 1")
        self.assertEqual(e11.kuvvet_indeksi, 7)
        self.assertEqual(e11.kuvvet, "α^7")
        self.assertEqual(e11.ters, 5)

        self.assertEqual(gf.ters(0), 0)
        for a in range(1, 16):
            self.assertEqual(gf.carp(a, gf.ters(a)), 1)

    def test_topla_ve_us(self) -> None:
        gf = GF2m("x^4 + x + 1")
        self.assertEqual(gf.topla(0b1010, 0b0110), 0b1100)
        self.assertEqual(gf.us(2, 4), 3)          # α^4 = 3
        self.assertEqual(gf.us(2, 0), 1)
        self.assertEqual(gf.us(5, -1), gf.ters(5))
        self.assertEqual(gf.us(0, -1), 0)         # ters(0) = 0 -> 0
        for a in range(16):
            beklenen = 1
            for us in range(50):  # büyük üsler tekrarlı çarpmayla aynı sonucu vermeli
                self.assertEqual(gf.us(a, us), beklenen)
                beklenen = gf.carp(beklenen, a)
        self.assertEqual(gf.us(2, 15 * 10**4000 + 4), 3)

    def test_gf2_3_tersler(self) -> None:
        # AGENTS 7.1: x^3 + x + 1 altında tüm tersler.
        gf = GF2m("x^3 + x + 1")
        self.assertEqual([gf.ters(a) for a in range(8)], [0, 1, 5, 6, 7, 2, 3, 4])

    def test_indirgenemez_ama_ilkel_degil(self) -> None:
        # AGENTS 7.1: indirgenemez ama ilkel değil; x'in mertebesi 5, üreteç 3 olur.
        gf = GF2m("x^4 + x^3 + x^2 + x + 1")
        self.assertFalse(gf.ilkel_mi)
        self.assertEqual(gf.uretec, 3)
        self.assertEqual(set(gf.elemanlar("kuvvet")), set(range(16)))

    def test_aes_gf2_8_standart_degerler(self) -> None:
        aes = GF2m("x^8 + x^4 + x^3 + x + 1")
        self.assertEqual(aes.boyut, 256)
        self.assertEqual(aes.carp(0x57, 0x83), 0xC1)
        self.assertEqual(aes.ters(0x53), 0xCA)
        # m = 8'de hex iki haneli ve sıfır dolgulu olmalı.
        self.assertEqual(aes.eleman_tablosu()[11].hex, "0x0B")

    def test_indirgenemezlik_kontrolu(self) -> None:
        # Mesaj polinomun indirgenebilir olduğunu söylemeli, tersini değil.
        with self.assertRaisesRegex(ValueError, "^Polinom indirgenebilir"):
            GF2m("x^4 + 1")
        # kontrol=False indirgenemezlik kontrolünü atlar; geçerli polinomla sorunsuz kurulur.
        gf = GF2m("x^4 + x + 1", kontrol=False)
        self.assertEqual(gf.uretec, 2)

    def test_donma_yok(self) -> None:
        # Önceden sonsuz döngüye giren girdiler artık hemen sonuçlanmalı.
        for polinom in ["x + 1", "x", "1"]:
            with self.subTest(polinom=polinom):
                with self.assertRaisesRegex(ValueError, "Desteklenmeyen derece"):
                    GF2m(polinom)
        # İndirgenebilir polinom + kontrol=False: cisim oluşmaz, üreteç bulunamaz.
        gf = GF2m("x^4 + 1", kontrol=False)
        self.assertFalse(gf.ilkel_mi)
        self.assertEqual(gf.uretec, 0)
        self.assertEqual(gf.eleman_tablosu()[0].kuvvet, "-")

    def test_gecersiz_polinom_nedeni_aciklanir(self) -> None:
        durumlar = {
            "(2x^4 + 2x + 2+0)/2": "parantez, çarpma ve bölme",
            "2x^4 + x + 1": "yalnızca 0 ya da 1",
            "x^4 + x + 3": "yalnızca 0 ya da 1",
            "x^4 - x + 1": "'-' yerine '+'",
            "x^4 + y + 1": "x^k, x ya da 1 biçiminde",
            "1x^4 + x + 1": "katsayı yazılmaz",
            "x^4 + 0x + 1": "katsayı yazılmaz",
            "x^-4 + 1": "üs negatif olamaz",
        }
        for polinom, ipucu in durumlar.items():
            with self.subTest(polinom=polinom):
                with self.assertRaisesRegex(ValueError, re.escape(ipucu)):
                    GF2m(polinom)
        # Üs katsayı sanılmamalı, '^-' de çıkarma değildir.
        with self.assertRaises(ValueError) as hata:
            GF2m("x^-4 + 1")
        self.assertNotIn("katsayılar", str(hata.exception))
        self.assertNotIn("'-' yerine", str(hata.exception))

    def test_uzun_gecersiz_polinom_hizli_reddedilir(self) -> None:
        # Uzun rakam dizisinde ipucu araması önce karesel sürede çalışıp arayüzü donduruyordu.
        for metin in ["9" * 50000 + "y", "2" * 50000 + "x", "-" * 50000]:
            with self.subTest(uzunluk=len(metin)):
                with self.assertRaises(ValueError):
                    polinom_ayristir(metin)

    def test_dev_us_bellegi_tasirmaz(self) -> None:
        # Bu üsler önce MemoryError/OverflowError veriyordu; arayüz yalnızca ValueError yakalar.
        for us in ["100", "1000000000000000000", "9" * 30, "9" * 5000]:
            with self.subTest(hane=len(us)):
                with self.assertRaisesRegex(ValueError, "Desteklenmeyen derece"):
                    GF2m(f"x^{us} + x + 1")
        self.assertEqual(polinom_ayristir("x^004 + x + 1"), 0b10011)

    def test_gecersiz_sira(self) -> None:
        with self.assertRaisesRegex(ValueError, "Geçersiz sıra"):
            GF2m("x^4 + x + 1").elemanlar("yanlis")

    def test_aralik_maskesi_ve_negatif_carp(self) -> None:
        gf = GF2m("x^4 + x + 1")
        # Negatif b sonsuz döngüye girmemeli; tüm aritmetik [0, boyut-1] aralığında kalmalı.
        self.assertEqual(gf.carp(5, -1), gf.carp(5, 15))
        self.assertEqual(gf.carp(-1, 5), gf.carp(15, 5))
        self.assertEqual(gf.carp(20, 1), 4)
        self.assertEqual(gf.topla(20, 1), 5)
        self.assertEqual(gf.us(20, 1), 4)
        self.assertEqual(gf.us(-1, 1), 15)


if __name__ == "__main__":
    unittest.main()
