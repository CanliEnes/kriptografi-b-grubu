"""[GRUP 3] Problem 4 (Arayüz) birim testleri (pencere açmadan _hesapla ve kontrat doğrulaması)."""

import re
import sys
import time
import tkinter as tk
import unittest
from unittest import mock

from src.contracts import (
    AnalizSonuc,
    GFElemanBilgi,
    KriptanalizBase,
    SBoxSonuc,
    SKutusuUreticiBase,
    SonluCisimBase,
    UygulamaArayuzuBase,
)
from src.gf2m import GF2m
from src.sbox import Kriptanaliz, SKutusuUretici
from src.ui import UygulamaArayuzu
from src.ui.window import GERCEK_AES, _us_bul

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

    def test_us_bul(self) -> None:
        for ifade, us in [("x", 1), ("x^-1", -1), ("x ^ 7", 7), ("x**3", 3), ("x^(-2)", -2),
                          ("ters(x)", -1), ("x^3 + x", None), ("2x^3", None), ("(x+1)^2", None)]:
            with self.subTest(ifade=ifade):
                self.assertEqual(_us_bul(ifade), us)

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
        try:
            kok = tk.Tk()
        except tk.TclError as hata:
            self.skipTest(f"Tkinter ekran bağlamı yok: {hata}")
        kok.withdraw()
        self.addCleanup(kok.destroy)

        self.ui._arayuz_kur(kok)
        self.ui._guncelle()
        self.assertEqual(self.ui._tema, "acik")
        self.assertEqual(kok.cget("bg"), "#FFF5F8")

        self.ui._tema_degistir()
        self.assertEqual(self.ui._tema, "koyu")
        self.assertEqual(kok.cget("bg"), "#1F0A18")
        self.assertEqual(self.ui._tuval.cget("bg"), "#1F0A18")
        self.assertEqual(self.ui._kart_widget[1][0].cget("bg"), "#052E16")

        self.ui._ornek_yukle("x^4 + x + 1", "x^3")
        self.assertEqual(self.ui._kart_widget[1][0].cget("bg"), "#4A0D0D")

        # Animasyonlar: hücre hesabı, GF α kuvvetleri, sayarak gelen kart (olay döngüsü
        # çalışmadan da son değer hemen yazılır)
        self.ui._hucre_sec("ddt", 1, 1, animasyon=True)
        self.assertIn("ddt", self.ui._isler)
        self.ui._aciklama_yaz("ddt")
        self.assertNotIn("ddt", self.ui._isler)
        self.ui._gf_anim_atla()
        self.assertTrue(self.ui._gf_durum["bitti"])
        self.assertTrue(self.ui._kart_vars[2].get().startswith("δ = "))

        self.ui._sim_ekle(100, 100)
        self.assertEqual(len(self.ui._simler), 1)

        self.ui._tema_degistir()
        self.assertEqual(self.ui._tema, "acik")
        self.assertEqual(kok.cget("bg"), "#FFF5F8")


class TestGercekArayuz(unittest.TestCase):
    """Üç grubun gerçek sınıflarıyla, gizli pencerede uçtan uca testler."""

    def setUp(self) -> None:
        try:
            self.kok = tk.Tk()
        except tk.TclError as hata:
            self.skipTest(f"Tkinter ekran bağlamı yok: {hata}")
        self.kok.withdraw()
        self.addCleanup(self._kapat)
        # Animasyonlar gerçek süreleriyle dakikalar sürer; testte her kare 1 ms'de gelir.
        gercek_after = self.kok.after
        self.kok.after = lambda _ms, fonk: gercek_after(1, fonk)
        self.hatalar: list[object] = []
        self.kok.report_callback_exception = lambda *hata: self.hatalar.append(hata)
        self.ui = UygulamaArayuzu(GF2m, SKutusuUretici(), Kriptanaliz())
        self.ui._arayuz_kur(self.kok)
        self.ui._guncelle()

    def tearDown(self) -> None:
        self.assertEqual(self.hatalar, [])

    def _kapat(self) -> None:
        for ad in list(self.ui._isler):  # bekleyen kareler kapanan pencerede çalışmasın
            self.ui._durdur(ad)
        self.kok.destroy()

    def _bekle(self, kosul, saniye: float = 10) -> None:
        """Koşul sağlanana kadar olay döngüsünü çevirir."""
        son = time.monotonic() + saniye
        while time.monotonic() < son:
            if kosul():
                return
            self.kok.update()
            self.kok.tk.call("after", 1)
        self.fail("Animasyon beklenen duruma gelmedi")

    def test_uretim_adimi_kuvvetleri_dogru(self) -> None:
        # Ekranda yazan son α kuvveti, S(x) değerinin gerçek kuvveti olmalı.
        for polinom in ["x^3 + x + 1", "x^4 + x + 1", "x^4 + x^3 + x^2 + x + 1"]:
            for ifade in ["x", "x^-1", "x^7", "x^0", "x^-20", "ters(x)"]:
                self.ui._ornek_yukle(polinom, ifade)
                kuvvetler = self.ui._son_cisim.elemanlar("kuvvet")[1:]
                for x in range(1, self.ui._son_cisim.boyut):
                    with self.subTest(polinom=polinom, ifade=ifade, x=x):
                        k = int(re.findall(r"α\^(-?\d+)", self.ui._uretim_adimi(x))[-1])
                        self.assertEqual(kuvvetler[k], self.ui._son_sbox.tablo[x])

    def test_sbox_uretimi_hucre_hucre_dolar(self) -> None:
        t = self.ui._sbox_tuval
        tam = self.ui._dizi_var.get()
        self.ui._sbox_anim_baslat()
        self.assertEqual({t.itemcget(i, "state") for i in t.find_withtag("deger")}, {"hidden"})
        for x in range(5):
            self.ui._sbox_kare(x)
        self.assertEqual(self.ui._dizi_var.get().count("0x"), 5)
        self.assertNotIn("hidden", [t.itemcget(i, "state") for i in t.find_withtag("d4")])
        self.assertIn("hidden", [t.itemcget(i, "state") for i in t.find_withtag("d5")])
        self._bekle(lambda: "sbox" not in self.ui._isler)
        self.assertEqual(self.ui._dizi_var.get(), tam)
        self.assertIn("birebir", self.ui._uretim_var.get())

    def test_canli_sema(self) -> None:
        t = self.ui._tuval
        self.ui._giris_sec(2)
        self.assertEqual({t.itemcget(i, "state") for i in t.find_withtag("cikis")}, {"hidden"})
        self.assertEqual(len(t.find_withtag("jeton")), 8)
        self._bekle(lambda: "sema" not in self.ui._isler)
        self.assertEqual({t.itemcget(i, "state") for i in t.find_withtag("cikis")}, {"normal"})
        self.assertEqual(len(t.find_withtag("jeton")), 0)
        # Aralık dışı giriş, çizilen girişle aynı sayıya düzeltilir.
        self.ui._giris_sec(99)
        self.assertEqual(self.ui._secili_var.get(), 99 % 16)

    def test_sunum_bastan_sona(self) -> None:
        s = self.ui._sunum
        for polinom, ifade in [("x^4 + x + 1", "x^-1"), ("x^4 + x + 1", "5"),
                               ("x^2 + x + 1", "x"), ("x^6 + x + 1", "x^3 + x")]:
            with self.subTest(polinom=polinom, ifade=ifade):
                self.ui._ornek_yukle(polinom, ifade)
                self.ui._sunum_baslat()
                for no in range(6):  # sahneler sıradakine kendiliğinden geçer
                    self._bekle(lambda: s.no == no, 30)
                self._bekle(lambda: "sahne" not in self.ui._isler)
                self.ui._defter.select(0)
                self._bekle(lambda: s.no is None)

    def _sahne_sonu(self, no: int) -> str:
        """Sahneyi son karesine kadar oynatır ve alt yazısını döndürür."""
        s = self.ui._sunum
        siradaki: list[tuple] = []
        # Kareler elle ilerletilir; yoksa sunum, sonuç okunmadan sonraki sahneye geçebilir.
        with mock.patch.object(s, "_zamanla", lambda _ad, _ms, *is_: siradaki.append(is_)):
            s.git(no)
            while siradaki[-1][0] != s.git:
                fonk, *arg = siradaki.pop()
                fonk(*arg)
        return s.tuval.itemcget("altyazi", "text")

    def test_sunum_sonuclari_dogru(self) -> None:
        s = self.ui._sunum
        self.ui._sunum_baslat()
        self._bekle(lambda: s.no == 0)
        self.assertEqual(self._sahne_sonu(1),
                         "α¹⁵ = 1: çark kapandı, 0 dışındaki 15 elemanın hepsi üretildi")
        self.assertIn("birebir", self._sahne_sonu(2))
        self.assertTrue(self._sahne_sonu(3).startswith("δ = 4"))
        # Terazideki sayım, LAT tablosundaki hücreyle aynı olmalı.
        self._sahne_sonu(4)
        a, b = s.hucreler["lat"]
        yazilar = [s.tuval.itemcget(i, "text") for i in s.tuval.find_all()
                   if s.tuval.type(i) == "text"]
        lat = self.ui._son_analiz.lat[a][b]
        self.assertIn(f"LAT = {lat + 8} − 8 = {lat}", yazilar)

    def test_sunum_denetimleri(self) -> None:
        s = self.ui._sunum
        s.git(3)  # sunum açılmadan sahneye gidilmez
        self.assertIsNone(s.no)
        self.ui._sunum_baslat()
        self._bekle(lambda: s.no == 0)
        self.assertEqual(self.ui._ust_alan.winfo_manager(), "")
        s.git(-1)
        self.assertEqual(s.no, 0)
        s.git(99)
        self.assertEqual(s.no, 5)
        s.git(2)
        s.duraklat()
        for _ in range(100):
            self.kok.update()
            self.kok.tk.call("after", 1)
        self.assertEqual((s.no, s.tuval.find_withtag("altyazi")), (2, ()))
        self.ui._tema_degistir()
        self.assertEqual(s.tuval.cget("bg"), "#1F0A18")
        self.ui._ornek_yukle("x^4 + 1", "x^-1")  # sunum sürerken hatalı giriş
        self.assertIsNone(s.no)
        self.assertFalse(s.duraklatildi)
        self.assertEqual(self.ui._ust_alan.winfo_manager(), "pack")
        self.assertTrue(self.ui._uyari_var.get().startswith("Polinom indirgenebilir"))
        self.assertEqual(self.ui._dizi_var.get(), "")
        self.ui._sunum_baslat()  # hatalı girişle sunum başlamaz
        self.assertIsNone(s.no)
        for baslat in (self.ui._sbox_anim_baslat, self.ui._sbox_anim_atla, self.ui._sema_oynat,
                       self.ui._gf_anim_baslat, self.ui._gf_anim_atla):
            baslat()
        self.kok.update()

    def test_aes_isi_haritasi_tek_resim(self) -> None:
        self.ui._ornek_yukle("x^8 + x^4 + x^3 + x + 1", "x^-1")
        for tur in ("ddt", "lat"):
            u = self.ui._matris_ui[tur]
            self.assertEqual(u["gorunum"].get(), "isi")
            self.assertLess(len(u["tuval"].find_all()), 10)
            matris = getattr(self.ui._son_analiz, tur)
            # Aynı değer aynı renkte, farklı değer farklı renkte; satır/sütun yer değiştirmemiş.
            renk = {}
            for a, b in [(0, 0), (1, 0), (0, 1), (1, 2), (2, 1), (5, 77), (77, 5), (255, 254)]:
                piksel = u["resim"].get(b * u["hucre"] + 1, a * u["hucre"] + 1)
                self.assertEqual(renk.setdefault(matris[a][b], piksel), piksel)

    def test_hatali_giriste_sunum_oynamaz(self) -> None:
        self.ui._ornek_yukle("x^4 + 1", "x^-1")
        self.ui._defter.select(self.ui._sunum.cerceve)
        self.kok.update()
        self.ui._sunum.git(0)  # sahne etiketine tıklamak bunu çağırır
        self._bekle(lambda: "sahne" not in self.ui._isler)
        self.assertIsNone(self.ui._sunum.no)

    def test_gercek_aes_ornegi(self) -> None:
        self.ui._ornek_yukle(*GERCEK_AES)
        # FIPS 197: önce ters, sonra b_i = y_i + y_(i+4) + ... + y_(i+7) + c_i (c = 0x63)
        ters = self.ui._son_cisim.ters
        beklenen = [sum(((ters(x) * 0x101 >> i) ^ (ters(x) * 0x101 >> i + 4)
                         ^ (ters(x) * 0x101 >> i + 5) ^ (ters(x) * 0x101 >> i + 6)
                         ^ (ters(x) * 0x101 >> i + 7) ^ (0x63 >> i)) % 2 << i for i in range(8))
                    for x in range(256)]
        self.assertEqual(self.ui._son_sbox.tablo, beklenen)
        self.assertEqual(beklenen[:4], [0x63, 0x7C, 0x77, 0x7B])
        self.assertTrue(self.ui._bilgi_lbl.winfo_manager())
        self.ui._ornek_yukle("x^4 + x + 1", "x^-1")
        self.assertFalse(self.ui._bilgi_lbl.winfo_manager())

    def test_hesap_paneli_satirlari_kesilmez(self) -> None:
        for polinom in ["x^4 + x + 1", "x^8 + x^4 + x^3 + x + 1", "x^10 + x^3 + 1"]:
            self.ui._ornek_yukle(polinom, "x^-1")
            for tur in ("ddt", "lat"):
                metin = self.ui._matris_ui[tur]["metin"]
                satirlar = metin.get("1.0", tk.END).splitlines()[3:]
                self.assertLessEqual(max(map(len, satirlar)), int(metin.cget("width")))

    def test_liste_gorunumu_acilinca_dolar(self) -> None:
        u = self.ui._matris_ui["lat"]
        self.assertEqual(len(u["agac"].get_children()), 0)
        u["gorunum"].set("tablo")
        self.ui._gorunum_degisti("lat")
        self.assertEqual(len(u["agac"].get_children()), 16)
        self.ui._ornek_yukle("x^3 + x + 1", "x^-1")  # açıkken yeni hesap listeyi yeniler
        self.assertEqual(len(u["agac"].get_children()), 8)

    def test_uzun_hata_mesaji_kisaltilir(self) -> None:
        self.ui._ornek_yukle("x^4 + y" * 100, "x")
        self.assertLessEqual(len(self.ui._uyari_var.get()), 140)


if __name__ == "__main__":
    unittest.main()
