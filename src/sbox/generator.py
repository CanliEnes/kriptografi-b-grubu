"""
[GRUP 2 — Problem 2] Kullanıcının girdiği haritalama fonksiyonuna göre S-kutusu üretimi.

Sorumluluklar:
  1. Verilen `SonluCisimBase` örneği üzerinde kullanıcının haritalama ifadesini
     (ör. 'x^-1', 'x^3', 'x^3 + x + 1', '2*x^-1 + 1') her x ∈ GF(2^m) için hesaplamak.
  2. Oluşan S-kutusunun birebir (permütasyon) olup olmadığını kontrol edip
     `SBoxSonuc` döndürmek.

Desteklenen ifade dili (tüm işlemler GF(2^m) içinde yapılır):
  - Değişken      : x
  - Sabitler      : ondalık (11), onaltılık (0xB), ikili (0b1011); bit maskesi olarak
                    GF(2^m) elemanıdır, 2^m'den küçük olmalıdır.
                    a / α : cismin üreteci (cisim.uretec)
  - Toplama       : +  ve  -  (GF(2^m)'de ikisi de XOR'dur, -a == a)
  - Çarpma        : *  veya yan yana yazım (2x, 3(x+1), x ters(x)); sayı yalnızca terimin
                    başında yazılabilir (x2, (x+1)2 ve 2 3 kabul edilmez).
  - Bölme         : /  ;  a / b = a * ters(b)  (b = 0 için ters(0) = 0 kuralı geçerlidir).
  - Üs            : ^  veya  ** ; tam sayı, negatif olabilir (x^-1, x^(-3)).
                    Negatif üs çarpımsal ters üzerinden hesaplanır (ters(0) == 0).
                    Üs zinciri (x^2^3) belirsiz olduğu için kabul edilmez; (x^2)^3 yazılır.
  - Fonksiyonlar  : ters(...) / inv(...)  -> çarpımsal ters
  - Parantez      : ( ... ), en fazla PARANTEZ_SINIRI kat iç içe.
  - Unicode       : '−' eksi, '·' ve '×' çarpma, '÷' bölme olarak da yazılabilir.
"""

import re
from typing import Callable

from src.contracts import SBoxSonuc, SKutusuUreticiBase, SonluCisimBase

# Bir x değeri alıp GF(2^m) elemanı döndüren derlenmiş ifade
_Ifade = Callable[[int], int]

# Her parantez katı Python'da birkaç çağrı derinliği harcar; sınır RecursionError'ı önler.
PARANTEZ_SINIRI = 64

_TOKEN_DESENI = re.compile(
    r"""
    (?P<sayi>0[xXbB]\w*|\d+)
  | (?P<isim>[A-Za-zα_][A-Za-z0-9_]*)
  | (?P<op>\*\*|[+\-*/^()])
    """,
    re.VERBOSE,
)

_ESDEGER_SEMBOLLER = str.maketrans({"−": "-", "·": "*", "×": "*", "÷": "/"})

_FONKSIYONLAR = {"ters", "inv"}


def _sayi(metin: str) -> int:
    """Ondalık, 0x.. veya 0b.. yazılmış sayıyı okur; '0x' gibi yarım yazımı reddeder."""
    try:
        return int(metin, 0) if metin[:2].lower() in ("0x", "0b") else int(metin)
    except ValueError:
        raise ValueError(f"Hatalı sayı: {metin!r}") from None


def _tokenlere_ayir(ifade: str) -> list[tuple[str, str]]:
    """İfadeyi (tür, değer) parçalarına böler; hatalı karakterin gerçek konumunu bildirir."""
    tokenler: list[tuple[str, str]] = []
    metin = ifade.translate(_ESDEGER_SEMBOLLER)
    konum = 0
    while True:
        while konum < len(metin) and metin[konum].isspace():
            konum += 1
        if konum == len(metin):
            return tokenler
        eslesme = _TOKEN_DESENI.match(metin, konum)
        if not eslesme:
            raise ValueError(f"İfadede geçersiz karakter: {metin[konum]!r} (konum {konum + 1})")
        tur = eslesme.lastgroup
        deger = eslesme.group(tur)
        tokenler.append((tur, "^" if deger == "**" else deger))
        konum = eslesme.end()


class _Ayristirici:
    """
    Özyinelemeli iniş ayrıştırıcısı. İfadeyi bir kez derleyip her x için
    tekrar ayrıştırmadan çağrılabilen bir fonksiyon üretir.

    Dilbilgisi:
        toplam   := terim (('+' | '-') terim)*
        terim    := isaretli (('*' | '/') isaretli | yan_yana)*  # yan_yana: x, a, ters(..), '('
        isaretli := ('+' | '-')* carpan                         # GF(2^m)'de -a == a
        carpan   := birincil ('^' tamsayi)?
        tamsayi  := ('+' | '-')? SAYI | '(' ('+' | '-')? SAYI ')'
        birincil := SAYI | 'x' | 'a' | 'α' | FONK '(' toplam ')' | '(' toplam ')'
    """

    def __init__(self, cisim: SonluCisimBase, ifade: str) -> None:
        self.cisim = cisim
        self.tokenler = _tokenlere_ayir(ifade)
        self.i = 0
        self.derinlik = 0

    # --- yardımcılar -------------------------------------------------------
    def _bak(self) -> tuple[str, str] | None:
        return self.tokenler[self.i] if self.i < len(self.tokenler) else None

    def _al(self) -> tuple[str, str]:
        token = self._bak()
        if token is None:
            raise ValueError("İfade beklenmedik şekilde bitti.")
        self.i += 1
        return token

    def _bekle(self, op: str) -> None:
        token = self._al()
        if token != ("op", op):
            raise ValueError(f"{op!r} bekleniyordu, {token[1]!r} bulundu.")

    def _op_mu(self, *oplar: str) -> bool:
        token = self._bak()
        return token is not None and token[0] == "op" and token[1] in oplar

    def _sabit(self, metin: str) -> int:
        deger = _sayi(metin)
        if deger >= self.cisim.boyut:
            raise ValueError(
                f"Sabit {metin} GF(2^{self.cisim.m}) elemanı değil "
                f"(0 .. {self.cisim.boyut - 1} aralığında olmalı)."
            )
        return deger

    def _parantez_ici(self) -> _Ifade:
        """'(' alınmış olarak çağrılır; içteki toplamı okuyup ')' bekler."""
        self.derinlik += 1
        if self.derinlik > PARANTEZ_SINIRI:
            raise ValueError(f"Parantezler en fazla {PARANTEZ_SINIRI} kat iç içe olabilir.")
        ic = self._toplam()
        self._bekle(")")
        self.derinlik -= 1
        return ic

    # --- dilbilgisi kuralları ------------------------------------------------
    def derle(self) -> _Ifade:
        if not self.tokenler:
            raise ValueError("Haritalama ifadesi boş olamaz.")
        fonk = self._toplam()
        kalan = self._bak()
        if kalan is None:
            return fonk
        if kalan == ("op", "^"):
            raise ValueError("Üs zinciri belirsiz; (x^2)^3 gibi parantezle yazın.")
        if kalan[0] == "sayi":
            raise ValueError(
                f"Sayı ({kalan[1]}) yalnızca terimin başında yazılabilir; '*' kullanın."
            )
        raise ValueError(f"Beklenmeyen ifade parçası: {kalan[1]!r}")

    def _toplam(self) -> _Ifade:
        parcalar = [self._terim()]
        while self._op_mu("+", "-"):
            self._al()
            parcalar.append(self._terim())
        if len(parcalar) == 1:
            return parcalar[0]
        topla = self.cisim.topla

        def toplam(x: int) -> int:
            sonuc = 0
            for parca in parcalar:
                sonuc = topla(sonuc, parca(x))
            return sonuc

        return toplam

    def _terim(self) -> _Ifade:
        # (çarpan, bölen_mi) çiftleri; bölen çarpanın tersi ile çarpılır.
        carpanlar = [(self._isaretli(), False)]
        while True:
            if self._op_mu("*", "/"):
                bolen = self._al()[1] == "/"
                carpanlar.append((self._isaretli(), bolen))
                continue
            token = self._bak()
            # Yan yana yazım: 2x, 3(x+1), x ters(x); "2 3" gibi sayı ardından sayı hata verir
            if token is not None and (token[0] == "isim" or token == ("op", "(")):
                carpanlar.append((self._carpan(), False))
                continue
            break
        if len(carpanlar) == 1:
            return carpanlar[0][0]
        carp, ters = self.cisim.carp, self.cisim.ters

        def carpim(x: int) -> int:
            sonuc = 1
            for c, bolen in carpanlar:
                deger = c(x)
                sonuc = carp(sonuc, ters(deger) if bolen else deger)
            return sonuc

        return carpim

    def _isaretli(self) -> _Ifade:
        # Karakteristik 2'de -a == a olduğu için tekli işaretler etkisizdir.
        while self._op_mu("+", "-"):
            self._al()
        return self._carpan()

    def _carpan(self) -> _Ifade:
        taban = self._birincil()
        if not self._op_mu("^"):
            return taban
        self._al()
        us = self._tamsayi()
        us_al = self.cisim.us
        return lambda x: us_al(taban(x), us)

    def _tamsayi(self) -> int:
        parantezli = self._op_mu("(")
        if parantezli:
            self._al()
        isaret = 1
        while self._op_mu("+", "-"):
            if self._al()[1] == "-":
                isaret = -isaret
        tur, deger = self._al()
        if tur != "sayi":
            raise ValueError(f"Üs bir tam sayı olmalı, {deger!r} bulundu.")
        if parantezli:
            self._bekle(")")
        return isaret * _sayi(deger)

    def _birincil(self) -> _Ifade:
        tur, deger = self._al()
        if tur == "sayi":
            sabit = self._sabit(deger)
            return lambda x: sabit
        if tur == "isim":
            ad = deger.lower()
            if ad == "x":
                return lambda x: x
            if ad in ("a", "α"):
                uretec = self.cisim.uretec
                return lambda x: uretec
            if ad in _FONKSIYONLAR:
                self._bekle("(")
                ic = self._parantez_ici()
                ters = self.cisim.ters
                return lambda x: ters(ic(x))
            raise ValueError(
                f"Bilinmeyen isim: {deger!r}. Kullanılabilenler: x, a/α, ters(...), inv(...)."
            )
        if deger == "(":
            return self._parantez_ici()
        raise ValueError(f"Beklenmeyen sembol: {deger!r}")


def _ifade_derle(cisim: SonluCisimBase, ifade: str) -> _Ifade:
    """Haritalama ifadesini verilen cisim için x -> S(x) fonksiyonuna derler."""
    if not isinstance(ifade, str):
        raise ValueError(f"Geçersiz ifade: {ifade!r} (metin olmalı)")
    try:
        return _Ayristirici(cisim, ifade).derle()
    except ValueError as hata:
        # Çok uzun girdi hata şeridini taşırmasın diye mesajda kısaltılır.
        gosterim = ifade.strip()
        if len(gosterim) > 60:
            gosterim = gosterim[:57] + "..."
        raise ValueError(f"Geçersiz ifade: '{gosterim}' — {hata}") from None


class SKutusuUretici(SKutusuUreticiBase):
    """Problem 2 implementasyonu: SKutusuUreticiBase kontratını uygular."""

    def olustur(self, cisim: SonluCisimBase, ifade: str) -> SBoxSonuc:
        fonk = _ifade_derle(cisim, ifade)
        tablo = [0] * cisim.boyut
        for x in cisim.elemanlar("polinom"):
            tablo[x] = fonk(x)
        birebir = len(set(tablo)) == cisim.boyut
        return SBoxSonuc(tablo=tablo, m=cisim.m, ifade=ifade.strip(), birebir=birebir)
