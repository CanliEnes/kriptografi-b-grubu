"""
[GRUP 2 — Problem 3] S-kutusunun DDT ve LAT tablolarını oluşturma.

Sorumluluklar:
  1. DDT: DDT[dx][dy] = #{ x in [0, N-1] : S(x) XOR S(x XOR dx) == dy }
  2. LAT: LAT[a][b] = #{ x in [0, N-1] : <a, x> == <b, S(x)> } - N/2
  3. Özet metrikler: max_ddt (diferansiyel tekdüzelik), max_lat, dogrusalsizlik.

Notlar:
  - <u, v> iç çarpımı, u AND v'nin bitlerinin parite (XOR toplamı) değeridir.
  - LAT doğrudan sayılırsa O(N^3) işlem gerekir (m = 8 için ~16 milyon).
    Bunun yerine her b sütunu için Hızlı Walsh-Hadamard Dönüşümü (FWHT)
    kullanılır: O(N^2 log N).
      W_b(a) = Σ_x (-1)^(<a,x> XOR <b,S(x)>)  =  2 * LAT[a][b]
  - N >= 2 olmalıdır; N = 1'de N/2 tam sayı değildir ve LAT tanımsız kalır.
"""

from src.contracts import AnalizSonuc, KriptanalizBase


def _parite(deger: int) -> int:
    """deger'in ikili gösterimindeki 1'lerin sayısının paritesi (0 veya 1)."""
    return bin(deger).count("1") & 1


def _dogrula(s_kutusu: list[int]) -> int:
    """S-kutusunun geçerli olduğunu kontrol eder ve N'yi döndürür."""
    if not isinstance(s_kutusu, (list, tuple)):
        raise ValueError(f"S-kutusu bir liste olmalı (verilen: {type(s_kutusu).__name__}).")
    n = len(s_kutusu)
    if n < 2 or n & (n - 1):
        raise ValueError(f"S-kutusu uzunluğu 2'nin kuvveti olmalı, en az 2 (verilen: {n}).")
    for x, y in enumerate(s_kutusu):
        # bool, int'in alt sınıfıdır; True/False bir S-kutusu çıktısı sayılmaz.
        if isinstance(y, bool) or not isinstance(y, int) or not 0 <= y < n:
            raise ValueError(f"S[{x}] = {y!r} geçersiz; 0 .. {n - 1} aralığında olmalı.")
    return n


def _walsh_hadamard(vektor: list[int]) -> list[int]:
    """Yerinde olmayan hızlı Walsh-Hadamard dönüşümü (uzunluk 2'nin kuvveti)."""
    v = list(vektor)
    # Her turda en düşük bit dönüştürülüp en üste taşınır; m tur sonunda sıra başa döner.
    for _ in range(len(v).bit_length() - 1):
        ciftler, tekler = v[::2], v[1::2]
        v = [u + w for u, w in zip(ciftler, tekler)] + [u - w for u, w in zip(ciftler, tekler)]
    return v


class Kriptanaliz(KriptanalizBase):
    """Problem 3 implementasyonu: KriptanalizBase kontratını uygular."""

    def ddt_olustur(self, s_kutusu: list[int]) -> list[list[int]]:
        n = _dogrula(s_kutusu)
        ddt = [[0] * n for _ in range(n)]
        for dx in range(n):
            satir = ddt[dx]
            for x in range(n):
                satir[s_kutusu[x] ^ s_kutusu[x ^ dx]] += 1
        return ddt

    def lat_olustur(self, s_kutusu: list[int]) -> list[list[int]]:
        n = _dogrula(s_kutusu)
        # b & S(x) < N olduğundan parite bir kez tablolanır; her sütunda yeniden sayılmaz.
        parite = [_parite(v) for v in range(n)]
        sutunlar = []
        for b in range(n):
            # f_b(x) = (-1)^<b, S(x)>
            isaretler = [1 - 2 * parite[b & y] for y in s_kutusu]
            sutunlar.append([w // 2 for w in _walsh_hadamard(isaretler)])
        return [list(satir) for satir in zip(*sutunlar)]

    def analiz_et(self, s_kutusu: list[int]) -> AnalizSonuc:
        ddt = self.ddt_olustur(s_kutusu)  # S-kutusunu doğrulayan public metotlar
        lat = self.lat_olustur(s_kutusu)
        n = len(ddt)

        # Diferansiyel tekdüzelik: dx = 0 satırı (her zaman DDT[0][0] = N) hariç
        max_ddt = max(max(ddt[dx]) for dx in range(1, n))
        # Maksimum doğrusal sapma: yalnızca (a, b) = (0, 0) hücresi hariç
        max_lat = max(max(map(abs, satir if a else satir[1:])) for a, satir in enumerate(lat))
        return AnalizSonuc(
            ddt=ddt,
            lat=lat,
            max_ddt=max_ddt,
            max_lat=max_lat,
            dogrusalsizlik=n // 2 - max_lat,
        )
