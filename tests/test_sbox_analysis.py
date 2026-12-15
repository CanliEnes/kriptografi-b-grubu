"""
[GRUP 2] Problem 2 (S-Kutusu) ve Problem 3 (DDT & LAT) kabul testleri.

Grup 1 (`src.gf2m`) import edilmez; testler `SonluCisimBase` kontratını
uygulayan küçük bir sahte (mock) GF(2^m) cismiyle çalışır.

Çalıştırma:
    python -m unittest tests/test_sbox_analysis.py -v
"""

import unittest
from typing import Callable

from src.contracts import AnalizSonuc, GFElemanBilgi, SBoxSonuc, SonluCisimBase
from src.sbox import Kriptanaliz, SKutusuUretici
from src.sbox.generator import PARANTEZ_SINIRI


class _SahteGF(SonluCisimBase):
    """Testler için basit GF(2^m): indirgenemezlik kontrolü yapmaz."""

    def __init__(self, polinom: str | int, kontrol: bool = True) -> None:
        self.polinom = int(polinom)
        self.m = self.polinom.bit_length() - 1
        self.boyut = 1 << self.m
        self.uretec = 0b10
        self.ilkel_mi = True
        # Ters değerleri kaba kuvvetle bir kez bulunur; Grup 1'in Fermat yönteminden bağımsızdır.
        self._tersler = [0] + [
            next(b for b in range(1, self.boyut) if self.carp(a, b) == 1)
            for a in range(1, self.boyut)
        ]

    def elemanlar(self, sira: str = "polinom") -> list[int]:
        return list(range(self.boyut))

    def eleman_tablosu(self, sira: str = "polinom") -> list[GFElemanBilgi]:
        return []

    def topla(self, a: int, b: int) -> int:
        return a ^ b

    def carp(self, a: int, b: int) -> int:
        sonuc = 0
        while b:
            if b & 1:
                sonuc ^= a
            b >>= 1
            a <<= 1
            if a & self.boyut:
                a ^= self.polinom
        return sonuc

    def us(self, taban: int, us: int) -> int:
        if us < 0:
            taban, us = self.ters(taban), -us
        sonuc = 1
        while us:
            if us & 1:
                sonuc = self.carp(sonuc, taban)
            taban = self.carp(taban, taban)
            us >>= 1
        return sonuc

    def ters(self, a: int) -> int:
        return self._tersler[a]


GF8 = _SahteGF(0b1011)         # x^3 + x + 1
GF16 = _SahteGF(0b10011)       # x^4 + x + 1
GF256 = _SahteGF(0x11B)        # AES polinomu x^8 + x^4 + x^3 + x + 1
TERS_SBOX_GF16 = [0, 1, 9, 14, 13, 11, 7, 6, 15, 2, 12, 5, 10, 4, 3, 8]
SLAYT_SBOX = [3, 0xD, 0xA, 2, 1, 7, 0xB, 5, 0xC, 0xE, 0xF, 6, 9, 8, 0, 4]
PRESENT_SBOX = [0xC, 5, 6, 0xB, 9, 0, 0xA, 0xD, 3, 0xE, 0xF, 8, 4, 7, 1, 2]
# AES S-kutusunun GF(2^8) üzerindeki bilinen polinom gösterimi (ters alma + afin dönüşüm)
AES_POLINOM_IFADESI = (
    "0x05*x^254 + 0x09*x^253 + 0xF9*x^251 + 0x25*x^247 + 0xF4*x^239"
    " + 0x01*x^223 + 0xB5*x^191 + 0x8F*x^127 + 0x63"
)


def _ddt_kaba(s: list[int]) -> list[list[int]]:
    n = len(s)
    return [[sum(1 for x in range(n) if s[x] ^ s[x ^ dx] == dy) for dy in range(n)]
            for dx in range(n)]


def _lat_kaba(s: list[int]) -> list[list[int]]:
    n = len(s)

    def par(v: int) -> int:
        return bin(v).count("1") & 1

    return [
        [sum(1 for x in range(n) if par(a & x) == par(b & s[x])) - n // 2 for b in range(n)]
        for a in range(n)
    ]


def _aes_sbox_tanimdan() -> list[int]:
    """FIPS-197: b = x^-1, sonra afin dönüşüm b_i ⊕ b_(i+4) ⊕ ... ⊕ b_(i+7) ⊕ c_i (c = 0x63)."""
    tablo = []
    for x in range(256):
        b, sonuc = GF256.ters(x), 0
        for i in range(8):
            bit = 0x63 >> i
            for k in (0, 4, 5, 6, 7):
                bit ^= b >> ((i + k) % 8)
            sonuc |= (bit & 1) << i
        tablo.append(sonuc)
    return tablo


class _Rastgele:
    """Tekrarlanabilir küçük sözde rastgele üreteç (random modülü kural gereği kullanılmaz)."""

    def __init__(self, tohum: int) -> None:
        self.durum = tohum

    def sayi(self, ust: int) -> int:
        self.durum = (self.durum * 6364136223846793005 + 1442695040888963407) % 2**64
        return (self.durum >> 33) % ust


def _rastgele_ifade(r: _Rastgele, cisim: _SahteGF, derinlik: int = 0
                    ) -> tuple[str, Callable[[int], int]]:
    """Dilbilgisine uygun rastgele bir ifade ve onun beklenen değer fonksiyonunu üretir."""
    terimler = []
    for _ in range(1 + r.sayi(3 if derinlik < 2 else 1)):
        carpanlar = []
        for j in range(1 + r.sayi(3 if derinlik < 2 else 2)):
            secim = r.sayi(6 if derinlik < 2 else 3)
            if secim == 0:
                metin, f = "x", (lambda x: x)
            elif secim == 1:
                k = r.sayi(cisim.boyut)
                metin, f = [str(k), hex(k), bin(k)][r.sayi(3)], (lambda x, k=k: k)
            elif secim == 2:
                metin, f = "a", (lambda x: cisim.uretec)
            elif secim == 3:
                ic, g = _rastgele_ifade(r, cisim, derinlik + 1)
                metin, f = f"({ic})", g
            elif secim == 4:
                ic, g = _rastgele_ifade(r, cisim, derinlik + 1)
                metin, f = f"ters({ic})", (lambda x, g=g: cisim.ters(g(x)))
            else:
                ic, g = _rastgele_ifade(r, cisim, derinlik + 1)
                metin, f = f"inv({ic})", (lambda x, g=g: cisim.ters(g(x)))
            if r.sayi(3) == 0:
                us = r.sayi(9) - 4
                metin = f"{metin}^{us}" if us >= 0 else f"{metin}^({us})"
                f = (lambda x, f=f, us=us: cisim.us(f(x), us))
            if j and r.sayi(4) == 0:
                metin, f = f"/ {metin}", (lambda x, f=f: cisim.ters(f(x)))
            elif j:
                metin = f"* {'-' if r.sayi(4) == 0 else ''}{metin}"
            carpanlar.append((metin, f))
        terimler.append((
            " ".join(m for m, _ in carpanlar),
            (lambda x, c=tuple(f for _, f in carpanlar): _carp_hepsi(cisim, c, x)),
        ))
    ayirac = [" + ", " - "]
    metin = terimler[0][0] + "".join(ayirac[r.sayi(2)] + m for m, _ in terimler[1:])
    return metin, (lambda x, t=tuple(f for _, f in terimler): _xor_hepsi(t, x))


def _carp_hepsi(cisim: _SahteGF, fonksiyonlar: tuple, x: int) -> int:
    sonuc = 1
    for f in fonksiyonlar:
        sonuc = cisim.carp(sonuc, f(x))
    return sonuc


def _xor_hepsi(fonksiyonlar: tuple, x: int) -> int:
    sonuc = 0
    for f in fonksiyonlar:
        sonuc ^= f(x)
    return sonuc


class TestSBoxVeAnaliz(unittest.TestCase):
    """İskeletteki asıl kabul testleri (proje yöneticisi tarafından verilen)."""

    def test_ddt_ve_lat_bilinen_sbox(self) -> None:
        # GF(2^4), P(x) = x^4 + x + 1 altında f(x) = x^-1 S-kutusu
        ornek_sbox = [0, 1, 9, 14, 13, 11, 7, 6, 15, 2, 12, 5, 10, 4, 3, 8]
        analiz = Kriptanaliz().analiz_et(ornek_sbox)

        self.assertEqual(len(analiz.ddt), 16)
        self.assertEqual(len(analiz.lat), 16)
        self.assertEqual(analiz.ddt[0][0], 16)
        self.assertEqual(analiz.lat[0][0], 8)
        self.assertEqual(analiz.max_ddt, 4)
        self.assertEqual(analiz.max_lat, 4)
        self.assertEqual(analiz.dogrusalsizlik, 4)

    def test_sbox_uretici_ornek(self) -> None:
        self.assertIsNotNone(SKutusuUretici())


class TestSKutusuUretici(unittest.TestCase):
    def setUp(self) -> None:
        self.uretici = SKutusuUretici()

    def tablo(self, ifade: str, cisim: _SahteGF = GF16) -> list[int]:
        return self.uretici.olustur(cisim, ifade).tablo

    def test_ters_fonksiyonu_bilinen_tablo(self) -> None:
        sonuc = self.uretici.olustur(GF16, "x^-1")
        self.assertIsInstance(sonuc, SBoxSonuc)
        self.assertEqual(sonuc.tablo, TERS_SBOX_GF16)
        self.assertEqual(sonuc.m, 4)
        self.assertEqual(sonuc.ifade, "x^-1")
        self.assertTrue(sonuc.birebir)

    def test_agents_kabul_tablosu(self) -> None:
        # AGENTS.md Bölüm 7.2'deki kabul değerleri (x^4 + x + 1)
        kabul = {
            "2*x^-1 + 1": [1, 3, 0, 14, 8, 4, 15, 13, 12, 5, 10, 11, 6, 9, 7, 2],
            "ters(x) + 3": [3, 2, 10, 13, 14, 8, 4, 5, 12, 1, 15, 6, 9, 7, 0, 11],
            "x^7": [0, 1, 11, 13, 9, 14, 6, 7, 12, 5, 8, 3, 15, 2, 4, 10],
        }
        for ifade, beklenen in kabul.items():
            with self.subTest(ifade=ifade):
                sonuc = self.uretici.olustur(GF16, ifade)
                self.assertEqual(sonuc.tablo, beklenen)
                self.assertTrue(sonuc.birebir)
        self.assertFalse(self.uretici.olustur(GF16, "x^3").birebir)

    def test_esdeger_yazimlar(self) -> None:
        for ifade in ["x^-1", "x^(-1)", "x**-1", "ters(x)", "inv(x)", "X ^ -1", "x^14",
                      "1/x", "1 ÷ x", "x^−1", "TERS(x)", "  x^-1  ", "x^(+-1)", "(x)^(-1)"]:
            with self.subTest(ifade=ifade):
                self.assertEqual(self.tablo(ifade), TERS_SBOX_GF16)

    def test_polinom_ifadesi(self) -> None:
        # x^3 + x + 1 her x için elle hesaplanan değerle eşleşmeli
        sonuc = self.uretici.olustur(GF16, "x^3 + x + 1")
        beklenen = [GF16.carp(GF16.carp(x, x), x) ^ x ^ 1 for x in range(16)]
        self.assertEqual(sonuc.tablo, beklenen)

    def test_katsayili_ifade_ve_yan_yana_carpim(self) -> None:
        beklenen = [GF16.carp(2, GF16.ters(x)) ^ 1 for x in range(16)]
        for ifade in ["2*x^-1 + 1", "2x^-1 + 1", "0x2 * ters(x) + 0b1", "ters(x)*2 - 1",
                      "a*x^-1 + 1", "α x^-1 + 1", "2 / x + 1", "2·x^-1 + 1", "2×x^-1 + 1"]:
            with self.subTest(ifade=ifade):
                self.assertEqual(self.tablo(ifade), beklenen)

    def test_tekli_isaret_her_yerde_etkisiz(self) -> None:
        # Karakteristik 2'de -a == a: işaret çarpmadan ve bölmeden sonra da yazılabilir.
        for ifade, esdeger in [("2*-x", "2x"), ("x*-1", "x"), ("x*+x", "x^2"), ("-x", "x"),
                               ("--x", "x"), ("x/-x", "x/x"), ("-2x - -1", "2x + 1")]:
            with self.subTest(ifade=ifade):
                self.assertEqual(self.tablo(ifade), self.tablo(esdeger))

    def test_bolme(self) -> None:
        self.assertEqual(self.tablo("x/x"), [0] + [1] * 15)  # 0 / 0 = 0 * ters(0) = 0
        self.assertEqual(self.tablo("x^3 / x"), self.tablo("x^2"))
        self.assertEqual(self.tablo("x / 0"), [0] * 16)
        beklenen = [GF16.carp(GF16.carp(x, x), GF16.ters(x ^ 1)) for x in range(16)]
        self.assertEqual(self.tablo("x^2 / (x + 1)"), beklenen)

    def test_parantez_ve_ic_ice_fonksiyon(self) -> None:
        sonuc = self.uretici.olustur(GF16, "ters(x + 1)^2")
        beklenen = [GF16.carp(GF16.ters(x ^ 1), GF16.ters(x ^ 1)) for x in range(16)]
        self.assertEqual(sonuc.tablo, beklenen)

    def test_birebir_olmayan(self) -> None:
        sonuc = self.uretici.olustur(GF16, "x^3")  # gcd(3, 15) = 3 -> permütasyon değil
        self.assertFalse(sonuc.birebir)
        self.assertEqual(self.uretici.olustur(GF16, "x^2").birebir, True)  # Frobenius
        self.assertFalse(self.uretici.olustur(GF16, "5").birebir)
        self.assertFalse(self.uretici.olustur(GF16, "x^0").birebir)

    def test_sifir_ussu_ve_sifirin_tersi(self) -> None:
        self.assertEqual(self.tablo("x^0"), [1] * 16)
        self.assertEqual(self.tablo("x^-1")[0], 0)
        self.assertEqual(self.tablo("x^15"), [0] + [1] * 15)  # Fermat: a^(2^m - 1) = 1
        # Çok büyük üs de hızlı hesaplanır; bu üs 15'e bölündüğü için Fermat'tan x≠0 → 1.
        dev_us = 123456789012345678901234567890
        self.assertEqual(self.tablo(f"x^{dev_us}"), [0] + [1] * 15)
        self.assertEqual(self.tablo(f"x^{dev_us + 1}"), list(range(16)))

    def test_hatali_ifadeler_valueerror(self) -> None:
        hatalilar = ["", "   ", "x +", "x ^ y", "y", "x^1.5", "(x + 1", "x)", "16", "x $ 2",
                     "sin(x)", "x^", "0x", "0x + 1", "0b", "0b12", "2 3", "x^2^3", "x2",
                     "(x+1)2", "x % 2", "x / ", "ters x", "ters()", "()", "x^(1+1)", "0x10",
                     "0b10000", "x * * x", "x // x"]
        for ifade in hatalilar:
            with self.subTest(ifade=ifade):
                with self.assertRaisesRegex(ValueError, r"^Geçersiz ifade: "):
                    self.uretici.olustur(GF16, ifade)

    def test_metin_olmayan_ifade(self) -> None:
        for ifade in [None, 5, ["x"]]:
            with self.subTest(ifade=ifade):
                with self.assertRaisesRegex(ValueError, r"^Geçersiz ifade: "):
                    self.uretici.olustur(GF16, ifade)  # type: ignore[arg-type]

    def test_hata_mesajlari_aciklayici(self) -> None:
        durumlar = [
            ("x $ 2", r"geçersiz karakter: '\$' \(konum 3\)"),
            ("   x $ 2", r"\(konum 6\)"),
            ("x^2^3", r"Üs zinciri belirsiz"),
            ("(x+1)2", r"yalnızca terimin başında"),
            ("16", r"0 \.\. 15 aralığında"),
            ("foo(x)", r"Bilinmeyen isim: 'foo'"),
        ]
        for ifade, desen in durumlar:
            with self.subTest(ifade=ifade):
                with self.assertRaisesRegex(ValueError, desen):
                    self.uretici.olustur(GF16, ifade)

    def test_derin_parantez_recursionerror_vermez(self) -> None:
        sinir = PARANTEZ_SINIRI
        self.assertEqual(self.tablo("(" * sinir + "x" + ")" * sinir), list(range(16)))
        self.assertEqual(self.tablo("ters(" * sinir + "x" + ")" * sinir), list(range(16)))
        for ifade in ["(" * (sinir + 1) + "x" + ")" * (sinir + 1),
                      "(" * 5000 + "x" + ")" * 5000, "ters(" * 3000 + "x" + ")" * 3000,
                      "(" * 5000]:
            with self.subTest(uzunluk=len(ifade)):
                with self.assertRaisesRegex(ValueError, r"en fazla \d+ kat") as hata:
                    self.uretici.olustur(GF16, ifade)
                # Uzun girdi hata mesajında kısaltılır (arayüzdeki uyarı şeridi taşmaz).
                self.assertLess(len(str(hata.exception)), 200)

    def test_uzun_duz_ifade(self) -> None:
        # Çok sayıda terim ve çarpan özyineleme derinliği harcamaz.
        self.assertEqual(self.tablo(" + ".join(["x"] * 2001)), list(range(16)))
        self.assertEqual(self.tablo("*".join(["x"] * 3000)), self.tablo("x^3000"))
        # Sınır iç içe parantezi sayar; yan yana yüzlerce parantez serbesttir.
        self.assertEqual(self.tablo(" + ".join(["(x)"] * 201)), list(range(16)))
        self.assertEqual(self.tablo(" ".join(["ters(ters(x))"] * 3)), self.tablo("x^3"))

    def test_parantezli_us_zinciri(self) -> None:
        self.assertEqual(self.tablo("(x^2)^3"), self.tablo("x^6"))

    def test_rastgele_ifadeler_referansla_ayni(self) -> None:
        # Dilbilgisine uygun yüzlerce rastgele ifade, testteki bağımsız hesapla karşılaştırılır.
        r = _Rastgele(2024)
        for cisim in (GF8, GF16):
            for _ in range(300):
                ifade, beklenen = _rastgele_ifade(r, cisim)
                with self.subTest(m=cisim.m, ifade=ifade):
                    self.assertEqual(self.tablo(ifade, cisim),
                                     [beklenen(x) for x in range(cisim.boyut)])

    def test_aes_sbox_polinom_gosterimi(self) -> None:
        # Gerçek AES S-kutusu = ters alma + afin dönüşüm; tek bir polinomla da yazılabilir.
        sonuc = self.uretici.olustur(GF256, AES_POLINOM_IFADESI)
        self.assertEqual(sonuc.tablo, _aes_sbox_tanimdan())
        self.assertEqual(sonuc.tablo[:4], [0x63, 0x7C, 0x77, 0x7B])  # FIPS-197 Şekil 7
        self.assertEqual(sonuc.tablo[0x53], 0xED)
        self.assertTrue(sonuc.birebir)
        self.assertFalse(any(x == y for x, y in enumerate(sonuc.tablo)))  # sabit nokta yok


class TestKriptanaliz(unittest.TestCase):
    def setUp(self) -> None:
        self.analizci = Kriptanaliz()

    def test_kaba_kuvvet_ile_ayni(self) -> None:
        ornekler = [
            TERS_SBOX_GF16,
            list(range(16)),
            PRESENT_SBOX,
            SLAYT_SBOX,
            [3, 3, 0, 1, 7, 7, 2, 2],  # birebir olmayan
            [1, 0],
        ]
        r = _Rastgele(7)
        for n in (2, 4, 8, 16, 32):
            ornekler.append([r.sayi(n) for _ in range(n)])
            permutasyon = list(range(n))
            for i in range(n - 1, 0, -1):
                j = r.sayi(i + 1)
                permutasyon[i], permutasyon[j] = permutasyon[j], permutasyon[i]
            ornekler.append(permutasyon)
        for s in ornekler:
            with self.subTest(s=s):
                self.assertEqual(self.analizci.ddt_olustur(s), _ddt_kaba(s))
                self.assertEqual(self.analizci.lat_olustur(s), _lat_kaba(s))

    def test_slayt_sbox_kabul_degerleri(self) -> None:
        analiz = self.analizci.analiz_et(SLAYT_SBOX)
        self.assertEqual(analiz.ddt[8][15], 4)
        self.assertEqual(analiz.lat[7][12], 0)
        self.assertEqual(analiz.max_ddt, 4)
        self.assertEqual(analiz.dogrusalsizlik, 4)

    def test_present_sbox_metrikleri(self) -> None:
        analiz = self.analizci.analiz_et(PRESENT_SBOX)
        self.assertIsInstance(analiz, AnalizSonuc)
        self.assertEqual(analiz.max_ddt, 4)
        self.assertEqual(analiz.max_lat, 4)
        self.assertEqual(analiz.dogrusalsizlik, 4)

    def test_birim_sbox_dogrusal(self) -> None:
        analiz = self.analizci.analiz_et(list(range(8)))
        self.assertEqual(analiz.max_ddt, 8)
        self.assertEqual(analiz.max_lat, 4)
        self.assertEqual(analiz.dogrusalsizlik, 0)
        # Birim S-kutusunda DDT ve LAT yalnızca köşegende doludur.
        self.assertEqual(analiz.ddt, [[8 if i == j else 0 for j in range(8)] for i in range(8)])
        self.assertEqual(analiz.lat, [[4 if i == j else 0 for j in range(8)] for i in range(8)])

    def test_sabit_ve_apn_olmayan_birebir_disi_sbox(self) -> None:
        sabit = self.analizci.analiz_et([5] * 16)
        self.assertEqual((sabit.max_ddt, sabit.max_lat, sabit.dogrusalsizlik), (16, 8, 0))
        kup = self.analizci.analiz_et(SKutusuUretici().olustur(GF16, "x^3").tablo)
        self.assertEqual((kup.max_ddt, kup.max_lat, kup.dogrusalsizlik), (2, 4, 4))

    def test_tablo_ozellikleri(self) -> None:
        # Her S-kutusu için: DDT satır toplamı N, DDT değerleri çift, LAT için Parseval eşitliği.
        r = _Rastgele(99)
        for n in (4, 8, 16, 32, 64):
            s = [r.sayi(n) for _ in range(n)]
            ddt, lat = self.analizci.ddt_olustur(s), self.analizci.lat_olustur(s)
            with self.subTest(n=n):
                self.assertEqual(ddt[0], [n] + [0] * (n - 1))
                for satir in ddt:
                    self.assertEqual(sum(satir), n)
                    self.assertTrue(all(d % 2 == 0 for d in satir))
                self.assertEqual(lat[0][0], n // 2)
                for b in range(n):
                    self.assertEqual(sum(lat[a][b] ** 2 for a in range(n)), n * n // 4)

    def test_birebir_sbox_lat_kenarlari_sifir(self) -> None:
        lat = self.analizci.lat_olustur(TERS_SBOX_GF16)
        self.assertEqual([lat[a][0] for a in range(16)], [8] + [0] * 15)
        self.assertEqual(lat[0], [8] + [0] * 15)

    def test_gf256_ters_aes_ozellikleri(self) -> None:
        # GF(2^8) üzerinde ters alma (AES S-kutusunun çekirdeği):
        # diferansiyel tekdüzelik 4, max |LAT| 16, doğrusalsızlık 112
        sbox = SKutusuUretici().olustur(GF256, "x^-1")
        self.assertTrue(sbox.birebir)
        self.assertEqual(sbox.tablo[0x53], 0xCA)  # FIPS-197 örneği
        analiz = self.analizci.analiz_et(sbox.tablo)
        self.assertEqual(analiz.max_ddt, 4)
        self.assertEqual(analiz.max_lat, 16)
        self.assertEqual(analiz.dogrusalsizlik, 112)

    def test_gercek_aes_sbox_metrikleri(self) -> None:
        # Afin dönüşüm doğrusal olduğu için δ ve doğrusalsızlık ters almayla aynı kalır.
        analiz = self.analizci.analiz_et(_aes_sbox_tanimdan())
        self.assertEqual((analiz.max_ddt, analiz.max_lat, analiz.dogrusalsizlik), (4, 16, 112))

    def test_liste_ve_demet_kabul_edilir(self) -> None:
        self.assertEqual(self.analizci.analiz_et(tuple(TERS_SBOX_GF16)).dogrusalsizlik, 4)

    def test_gecersiz_sbox(self) -> None:
        for s in [[], [0], [0, 1, 2], [0, 4, 1, 2], [0, -1], [True, False], [0.0, 1.0],
                  ["0", "1"], None, "abcd", 16, {0: 1, 1: 0}]:
            with self.subTest(s=s):
                for metot in (self.analizci.analiz_et, self.analizci.ddt_olustur,
                              self.analizci.lat_olustur):
                    with self.assertRaises(ValueError):
                        metot(s)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
