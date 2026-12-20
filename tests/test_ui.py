"""[GRUP 3] Problem 4 (Arayüz) birim testleri (pencere açmadan _hesapla ve kontrat doğrulaması)."""

import sys
import unittest

from src.contracts import (
    AnalizSonuc,
    GFElemanBilgi,
    KriptanalizBase,
    SBoxSonuc,
    SKutusuUreticiBase,
    SonluCisimBase,
    UygulamaArayuzuBase,
)
from src.ui import UygulamaArayuzu

ORNEK_SBOX_4BIT = [0, 1, 9, 14, 13, 11, 7, 6, 15, 2, 12, 5, 10, 4, 3, 8]


class _SahteGF16(SonluCisimBase):
    """GF(2^4) mock cismi (boş veya indirgenemez polinomda Grup 1 gibi ValueError fırlatır)."""

    def __init__(self, polinom: str | int, kontrol: bool = True) -> None:
        if not str(polinom).strip():
            raise ValueError(f"Geçersiz polinom: '{polinom}'")
        if kontrol and str(polinom).strip() == "x^4 + 1":
            raise ValueError(f"Polinom indirgenebilir, indirgenemez olmalı: '{polinom}'")
        self.polinom = 0b10011
        self.m = 4
        self.boyut = 16
        self.uretec = 2
        self.ilkel_mi = True
        self.son_sira = "polinom"

    def elemanlar(self, sira: str = "polinom") -> list[int]:
        baz = list(range(16))
        return baz if sira == "polinom" else [0] + list(reversed(baz[1:]))

    def eleman_tablosu(self, sira: str = "polinom") -> list[GFElemanBilgi]:
        self.son_sira = sira
        return [
            GFElemanBilgi(
                ondalik=v,
                ikili=f"{v:04b}",
                hex=f"0x{v:X}",
                polinom="0" if v == 0 else f"p({v})",
                kuvvet_indeksi=None if v == 0 else i - 1,
                kuvvet="-" if v == 0 else f"α^{i - 1}",
                ters=ORNEK_SBOX_4BIT[v],
            )
            for i, v in enumerate(self.elemanlar(sira))
        ]

    def topla(self, a: int, b: int) -> int:
        return a ^ b

    def carp(self, a: int, b: int) -> int:
        return (a * b) % 16

    def us(self, taban: int, us: int) -> int:
        return 1 if us == 0 else taban

    def ters(self, a: int) -> int:
        return ORNEK_SBOX_4BIT[a]


class _SahteSBox(SKutusuUreticiBase):
    def olustur(self, cisim: SonluCisimBase, ifade: str) -> SBoxSonuc:
        if ifade.strip() in ("", "hatali"):
            raise ValueError(f"Geçersiz ifade: '{ifade}'")
        if ifade == "x^3":
            return SBoxSonuc(tablo=[0] * cisim.boyut, m=cisim.m, ifade=ifade, birebir=False)
        return SBoxSonuc(tablo=list(ORNEK_SBOX_4BIT), m=cisim.m, ifade=ifade, birebir=True)


class _SahteAnaliz(KriptanalizBase):
    def ddt_olustur(self, s_kutusu: list[int]) -> list[list[int]]:
        n = len(s_kutusu)
        matris = [[0] * n for _ in range(n)]
        matris[0][0] = n
        return matris

    def lat_olustur(self, s_kutusu: list[int]) -> list[list[int]]:
        n = len(s_kutusu)
        matris = [[0] * n for _ in range(n)]
        matris[0][0] = n // 2
        return matris

    def analiz_et(self, s_kutusu: list[int]) -> AnalizSonuc:
        return AnalizSonuc(
            ddt=self.ddt_olustur(s_kutusu),
            lat=self.lat_olustur(s_kutusu),
            max_ddt=4,
            max_lat=4,
            dogrusalsizlik=len(s_kutusu) // 2 - 4,
        )


class TestUI(unittest.TestCase):
    def setUp(self) -> None:
        self.ui = UygulamaArayuzu(_SahteGF16, _SahteSBox(), _SahteAnaliz())

    def test_kontrat_ve_kurallar(self) -> None:
        self.assertTrue(issubclass(UygulamaArayuzu, UygulamaArayuzuBase))
        public_metotlar = [
            ad for ad in UygulamaArayuzu.__dict__ if not ad.startswith("_")
        ]
        self.assertEqual(public_metotlar, ["calistir"])

        kaynak = sys.modules["src.ui.window"].__file__
        assert kaynak is not None
        with open(kaynak, encoding="utf-8") as f:
            icerik = f.read()
        self.assertNotIn("src.gf2m", icerik)
        self.assertNotIn("src.sbox", icerik)
        self.assertNotIn("print(", icerik)

    def test_hesapla_basarili_akis_ve_siralama(self) -> None:
        cisim, elemanlar, sbox, analiz = self.ui._hesapla("x^4 + x + 1", "x^-1", "polinom")
        self.assertEqual(cisim.m, 4)
        self.assertEqual(len(elemanlar), 16)
        self.assertEqual(sbox.tablo, ORNEK_SBOX_4BIT)
        self.assertTrue(sbox.birebir)
        self.assertEqual(analiz.max_ddt, 4)
        self.assertEqual(analiz.max_lat, 4)
        self.assertEqual(analiz.dogrusalsizlik, 4)

        cisim_k, elemanlar_k, _, _ = self.ui._hesapla("x^4 + x + 1", "x^-1", "kuvvet")
        assert isinstance(cisim_k, _SahteGF16)
        self.assertEqual(cisim_k.son_sira, "kuvvet")
        self.assertEqual(elemanlar_k[1].ondalik, 15)

    def test_birebir_olmayan_sbox_analiz_edilir(self) -> None:
        _, _, sbox, analiz = self.ui._hesapla("x^4 + x + 1", "x^3")
        self.assertFalse(sbox.birebir)
        self.assertEqual(len(analiz.ddt), 16)
        self.assertEqual(len(analiz.lat), 16)

    def test_hatali_girdilerde_value_error(self) -> None:
        for polinom, ifade in [
            ("", "x^-1"),
            ("x^4 + x + 1", "   "),
            ("x^4 + 1", "x^-1"),
            ("x^4 + x + 1", "hatali"),
        ]:
            with self.assertRaises(ValueError):
                self.ui._hesapla(polinom, ifade)

    def test_buyuk_cisim_reddedilir(self) -> None:
        # m = 16'da DDT/LAT 65536×65536 olur ve arayüz donar; sınır MAKS_M = 10.
        class _SahteBuyuk(_SahteGF16):
            def __init__(self, polinom: str | int, kontrol: bool = True) -> None:
                super().__init__(polinom, kontrol)
                self.m, self.boyut = 11, 2048

        ui = UygulamaArayuzu(_SahteBuyuk, _SahteSBox(), _SahteAnaliz())
        with self.assertRaisesRegex(ValueError, r"en fazla GF\(2\^10\)"):
            ui._hesapla("x^11 + x^2 + 1", "x^-1")

    def test_koyu_tema_ve_sim_efekti(self) -> None:
        import tkinter as tk
        try:
            kok = tk.Tk()
        except tk.TclError as hata:
            self.skipTest(f"Tkinter ekran bağlamı yok: {hata}")
        kok.withdraw()
        self.addCleanup(kok.destroy)

        self.ui._arayuz_kur(kok)
        self.ui._guncelle()
        self.assertEqual(self.ui._tema, "acik")
        self.assertEqual(kok.cget("bg"), "#FFFFFF")

        self.ui._tema_degistir()
        self.assertEqual(self.ui._tema, "koyu")
        self.assertEqual(kok.cget("bg"), "#0F172A")
        self.assertEqual(self.ui._tuval.cget("bg"), "#0F172A")
        self.assertEqual(self.ui._kart_widget[1][0].cget("bg"), "#052E16")

        self.ui._ornek_yukle("x^4 + x + 1", "x^3")
        self.assertEqual(self.ui._kart_widget[1][0].cget("bg"), "#450A0A")

        # Animasyonlar: hücre hesabı, GF α kuvvetleri, sayarak gelen kart (olay döngüsü
        # çalışmadan da son değer hemen yazılır)
        self.ui._hucre_sec("ddt", 1, 1, animasyon=True)
        self.assertIsNotNone(self.ui._matris_ui["ddt"]["is"])
        self.ui._aciklama_yaz("ddt")
        self.assertIsNone(self.ui._matris_ui["ddt"]["is"])
        self.ui._gf_anim_atla()
        self.assertTrue(self.ui._gf_durum["bitti"])
        self.assertTrue(self.ui._kart_vars[2].get().startswith("δ = "))

        self.ui._sim_ekle(100, 100)
        self.assertEqual(len(self.ui._simler), 1)

        self.ui._tema_degistir()
        self.assertEqual(self.ui._tema, "acik")
        self.assertEqual(kok.cget("bg"), "#FFFFFF")


if __name__ == "__main__":
    unittest.main()
