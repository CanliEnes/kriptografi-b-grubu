"""
[GRUP 1 — Problem 1] Girilen indirgenemez polinom altında GF(2^m) eleman üretimi.

Sorumluluklar:
  1. Polinom girişini ("x^4 + x + 1", "10011", "0b10011", "0x13", int) bit maskesine çevirme.
  2. Polinomun GF(2)[x] üzerinde indirgenemez olduğunu doğrulama.
  3. GF(2^m) sonlu cisminin 2^m elemanını (hem polinom/bit hem α^k sırasıyla) üretme.
  4. Grup 2'nin S-kutusu üretimi için temel cisim aritmetiğini (topla, carp, us, ters) sağlama.
"""

import re

from src.contracts import GFElemanBilgi, SonluCisimBase


def _polinom_ipucu(metin: str) -> str:
    """Geçersiz polinom metninde kullanıcının neyi yanlış yazdığını açıklar."""
    ipuclari = []
    if any(c in metin for c in "()*/"):
        ipuclari.append("parantez, çarpma ve bölme yazılamaz, polinomu açık hâliyle girin "
                        "(ör. x^4 + x + 1)")
    if "^-" in metin:
        ipuclari.append("üs negatif olamaz, terimler x^0, x^1, x^2, ... biçimindedir")
    sade = re.sub(r"\^-?\d*", "", metin)  # üsteki sayılar katsayı sanılmasın
    if any(k.lstrip("0") not in ("", "1") for k in re.findall(r"\d+", sade)):
        ipuclari.append("katsayılar GF(2)'de yalnızca 0 ya da 1 olabilir "
                        "(çift sayı 0, tek sayı 1 demektir: 2x^4 = 0, 3 = 1)")
    elif re.search(r"\dx", sade):
        ipuclari.append("katsayı yazılmaz: 1x^k yerine x^k yazın, 0x^k terimini silin")
    if re.search(r"(?<!\^)-", metin):
        ipuclari.append("GF(2)'de çıkarma toplamayla aynıdır, '-' yerine '+' yazın")
    if not ipuclari:
        ipuclari.append("terimler x^k, x ya da 1 biçiminde olmalı ve '+' ile ayrılmalı")
    return "; ".join(ipuclari[:2])


def polinom_ayristir(polinom: str | int) -> int:
    """Polinom metnini ('x^4 + x + 1', '0b10011', '0x13') veya tamsayıyı bit maskesine çevirir."""
    if isinstance(polinom, int):
        # int girdi doğrudan bit maskesidir; negatif değer bir polinoma karşılık gelmez.
        if polinom < 0:
            raise ValueError(f"Geçersiz polinom: '{polinom}'")
        return polinom
    metin = polinom.replace(" ", "").lower()
    if metin.startswith(("0x", "0b")):
        try:
            return int(metin, 0)  # taban önekten okunur: 0x -> 16, 0b -> 2
        except ValueError:
            # int() kendi İngilizce mesajını atar; biz ortak Türkçe kalıbı veririz.
            raise ValueError(f"Geçersiz polinom: '{polinom}'") from None
    if metin and all(c in "01" for c in metin):
        return int(metin, 2)
    # Terimler '+' ile ayrılır; GF(2)'de katsayı 1 olduğundan terimler XOR ile birleşir.
    deger = 0
    for terim in metin.split("+"):
        if terim == "1":
            deger ^= 1
        elif terim == "x":
            deger ^= 0b10
        elif re.fullmatch(r"x\^\d+", terim):
            us = terim[2:].lstrip("0") or "0"
            # Dev üs kaydırmada belleği taşırır; hane sayısı önceden denetlenir.
            if len(us) > 2:
                raise ValueError(f"Desteklenmeyen derece (2..16 bekleniyor): '{polinom}'")
            deger ^= 1 << int(us)
        elif terim != "0":  # "0" terimi toplamı değiştirmez
            raise ValueError(f"Geçersiz polinom: '{polinom}' — {_polinom_ipucu(metin)}")
    return deger


def polinom_metne_cevir(deger: int) -> str:
    """Bit maskesini okunabilir polinom metnine çevirir (ör. 0b1011 -> 'x^3 + x + 1')."""
    if deger == 0:
        return "0"
    terimler = []
    # Büyük üsten küçüğe doğru set olan her biti bir terime çevir.
    for i in range(deger.bit_length() - 1, -1, -1):
        if deger >> i & 1:
            terimler.append("1" if i == 0 else "x" if i == 1 else f"x^{i}")
    return " + ".join(terimler)


def indirgenemez_mi(polinom: str | int) -> bool:
    """Polinomun GF(2)[x] üzerinde indirgenemez olup olmadığını kontrol eder."""
    deger = polinom_ayristir(polinom)
    m = deger.bit_length() - 1
    if m < 1:
        return False
    # İndirgenebilir bir polinomun derecesi en çok m//2 olan bir çarpanı vardır; hepsi denenir.
    for d in range(1, m // 2 + 1):
        for bolen in range(1 << d, 1 << (d + 1)):
            if _mod(deger, bolen) == 0:
                return False
    return True


def _mod(a: int, b: int) -> int:
    """GF(2)[x] üzerinde a mod b kalanı: XOR'lu uzun bölme (çıkarma = XOR)."""
    db = b.bit_length()
    while a.bit_length() >= db:
        a ^= b << (a.bit_length() - db)
    return a


class GF2m(SonluCisimBase):
    """Problem 1 implementasyonu: SonluCisimBase kontratını uygular."""

    def __init__(self, polinom: str | int, kontrol: bool = True) -> None:
        self.polinom = polinom_ayristir(polinom)
        self.m = self.polinom.bit_length() - 1
        # m = 1'de x cisme ait değildir (x + 1'de x ≡ 1), üreteç araması sonsuza döner.
        if not 2 <= self.m <= 16:
            raise ValueError(f"Desteklenmeyen derece (2..16 bekleniyor): '{polinom}'")
        if kontrol and not indirgenemez_mi(self.polinom):
            raise ValueError(f"Polinom indirgenebilir, indirgenemez olmalı: '{polinom}'")
        self.boyut = 1 << self.m
        # Üreteç kuralı: x (=2) tüm sıfırdışı elemanları üretiyorsa ilkel polinomdur.
        self.ilkel_mi = self._mertebe(0b10) == self.boyut - 1
        # kontrol=False ile indirgenebilir polinom verilirse cisim oluşmaz, üreteç 0 kalır.
        self.uretec = 0b10 if self.ilkel_mi else next(
            (a for a in range(3, self.boyut) if self._mertebe(a) == self.boyut - 1), 0
        )

    def elemanlar(self, sira: str = "polinom") -> list[int]:
        if sira == "polinom":
            return list(range(self.boyut))
        if sira != "kuvvet":
            raise ValueError(f"Geçersiz sıra: '{sira}'")
        # α^0, α^1, ... sıfırdışı elemanlar; başa 0 eklenir (0'ın kuvvet karşılığı yok).
        deger, kuvvetler = 1, [0]
        for _ in range(self.boyut - 1):
            kuvvetler.append(deger)
            deger = self.carp(deger, self.uretec)
        return kuvvetler

    def eleman_tablosu(self, sira: str = "polinom") -> list[GFElemanBilgi]:
        # α^k indeksleri kuvvet sırasından okunur; aynı döngü ikinci kez yazılmaz.
        log = {e: k for k, e in enumerate(self.elemanlar("kuvvet")[1:]) if e}
        hex_hane = (self.m + 3) // 4  # m bitlik değer için gereken onaltılık hane sayısı
        tablo = []
        for e in self.elemanlar(sira):
            k = log.get(e)
            tablo.append(GFElemanBilgi(
                ondalik=e,
                ikili=f"{e:0{self.m}b}",
                hex=f"0x{e:0{hex_hane}X}",
                polinom=polinom_metne_cevir(e),
                kuvvet_indeksi=k,
                kuvvet="-" if k is None else f"α^{k}",
                ters=self.ters(e),
            ))
        return tablo

    def topla(self, a: int, b: int) -> int:
        return (a ^ b) & (self.boyut - 1)

    def carp(self, a: int, b: int) -> int:
        # Girdiler m bite maskelenir: b < 0 sonsuz döngüsünü ve aralık taşmasını engeller.
        maske = self.boyut - 1
        a &= maske
        b &= maske
        sonuc = 0
        while b:
            if b & 1:
                sonuc ^= a
            b >>= 1
            a <<= 1
            if a >> self.m & 1:
                a ^= self.polinom
        return sonuc

    def us(self, taban: int, us: int) -> int:
        # Negatif üs çarpımsal ters üzerinden; taban=0 ise ters=0 olduğundan sonuç 0.
        taban &= self.boyut - 1
        if us < 0:
            return self.us(self.ters(taban), -us)
        if self.uretec and us >= self.boyut:
            # Cisimde a^(2^m - 1) = 1: binlerce haneli üs küçülür; 0 tabanı için üs pozitif kalır.
            us = us % (self.boyut - 1) or self.boyut - 1
        sonuc = 1
        while us:  # kare-al-ve-çarp
            if us & 1:
                sonuc = self.carp(sonuc, taban)
            taban = self.carp(taban, taban)
            us >>= 1
        return sonuc

    def ters(self, a: int) -> int:
        # Fermat: a^(2^m - 2) = a^(-1). a=0 için sonuç kendiliğinden 0'dır (AES standardı).
        return self.us(a, self.boyut - 2)

    def _mertebe(self, a: int) -> int:
        """a elemanının çarpımsal mertebesi: a^k = 1 olan en küçük k > 0 (yoksa 0)."""
        deger = a
        # Cisim değilse (sıfır bölen) 1'e hiç ulaşılmayabilir; döngü boyut adımla sınırlı.
        for k in range(1, self.boyut):
            if deger == 1:
                return k
            deger = self.carp(deger, a)
        return 0
