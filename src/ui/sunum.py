"""[GRUP 3 — Problem 4] Sunum sekmesi: hesaplanan sonuçları altı animasyonlu sahnede anlatır.

Her sahne bir üreteç (generator) fonksiyonudur: bir kare çizer, sonraki kareye kadar beklenecek
süreyi (ms) `yield` eder. Zamanlama ve duraklatma arayüzün ortak zamanlayıcısındadır.
"""

import math
import re
import tkinter as tk
from tkinter import ttk
from typing import Callable, Iterator

from src.contracts import AnalizSonuc, GFElemanBilgi, SBoxSonuc, SonluCisimBase

F_BASLIK, F_ALT = ("Segoe UI", 22, "bold"), ("Segoe UI", 12)
F_DEV, F_ORTA = ("Segoe UI", 30, "bold"), ("Segoe UI", 15, "bold")
F_NORMAL, F_KUCUK = ("Segoe UI", 12), ("Segoe UI", 10)
F_BIT = ("Consolas", 14, "bold")
KARE_MS = 16  # Uçuş ve kayma animasyonlarında iki kare arası
SAHNE_ARASI_MS = 3500  # Sahne bitince sıradakine geçmeden önceki okuma süresi
TEK_TEK_SINIR = 32  # Bundan büyük cisimde öğeler tek tek uçmaz, topluca işlenir
EN_AZ_GEN, EN_AZ_YUK = 900, 520
_UST_SIMGE = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def _yumusat(t: float) -> float:
    """0..1 ilerlemeyi yavaş başlayıp yavaş biten harekete çevirir."""
    return t * t * (3 - 2 * t)


def matris_resmi(ust: tk.Misc, matris: list[list[int]],
                 renk: Callable[[int], str]) -> tk.PhotoImage:
    """Matrisi her hücresi bir piksel olan resme çevirir (PPM verisi, tek seferde yüklenir)."""
    bayt = {v: bytes.fromhex(renk(v)[1:]) for v in set().union(*matris)}
    govde = b"".join([bayt[v] for satir in matris for v in satir])
    return tk.PhotoImage(master=ust, data=b"P6 %d %d 255\n" % (len(matris[0]), len(matris)) + govde)


def _us_yaz(metin: str) -> str:
    """'x^4' ve 'x^(-1)' yazımını okunaklı üst simgeye çevirir: x⁴, x⁻¹."""
    return re.sub(r"\^(?:\((-?\d+)\)|(-?\d+))",
                  lambda e: (e[1] or e[2]).translate(_UST_SIMGE), metin)


class Sunum:
    """Sunum sekmesinin tuvali, düğmeleri ve sahneleri."""

    def __init__(
        self,
        ust: tk.Misc,
        kaydet: Callable[..., tk.Widget],
        renkler: Callable[[], dict[str, str]],
        zamanla: Callable[..., None],
        durdur: Callable[[str], None],
        isi_rengi: Callable[..., tuple[str, bool]],
        tema_dugmesi: Callable[[tk.Misc], ttk.Button],
        cikis: Callable[[], None],
    ) -> None:
        self._renkler, self._isi_rengi = renkler, isi_rengi
        self._zamanla, self._durdur = zamanla, durdur
        self.duraklatildi = False
        self.no: int | None = None
        self._resimler: list[tk.PhotoImage] = []
        self.cerceve = tk.Frame(ust, padx=8, pady=8)
        kaydet(self.cerceve, bg="bg")

        cubuk = tk.Frame(self.cerceve)
        kaydet(cubuk, bg="bg")
        cubuk.pack(side=tk.BOTTOM, fill=tk.X, pady=(8, 0))
        for metin, komut in (("◀ Geri", lambda: self.git((self.no or 0) - 1)),
                             ("Duraklat", self.duraklat),
                             ("İleri ▶", lambda: self.git((self.no or 0) + 1))):
            dugme = ttk.Button(cubuk, text=metin, width=10, style="Ornek.TButton", command=komut)
            dugme.pack(side=tk.LEFT, padx=(0, 6))
            if metin == "Duraklat":
                self._duraklat_btn = dugme
        ttk.Button(cubuk, text="Sunumdan çık", style="Ornek.TButton", command=cikis).pack(
            side=tk.RIGHT)
        tema_dugmesi(cubuk).pack(side=tk.RIGHT, padx=(0, 6))
        self._adim_lbl: list[tk.Label] = []
        for i, (ad, _) in enumerate(self._sahneler()):
            lbl = tk.Label(cubuk, text=f"{i + 1}. {ad}", font=F_KUCUK, padx=8, pady=3,
                           cursor="hand2")
            lbl.bind("<Button-1>", lambda _e, i=i: self.git(i))
            lbl.pack(side=tk.LEFT, padx=(6 if i == 0 else 0, 0))
            self._adim_lbl.append(lbl)

        self.tuval = tk.Canvas(self.cerceve, highlightthickness=0)
        kaydet(self.tuval, bg="bg")
        self.tuval.pack(fill=tk.BOTH, expand=True)
        self.tuval.bind("<Configure>", lambda _e: self.yenile())
        for tus, komut in (("<Left>", lambda _e: self.git((self.no or 0) - 1)),
                           ("<Right>", lambda _e: self.git((self.no or 0) + 1)),
                           ("<space>", lambda _e: self.duraklat()),
                           ("<Escape>", lambda _e: cikis())):
            self.tuval.bind(tus, komut)

    def _sahneler(self) -> tuple[tuple[str, Callable[[], Iterator[int]]], ...]:
        return (("Yol haritası", self._sahne_yol), ("Cisim çarkı", self._sahne_cark),
                ("S-kutusu", self._sahne_sbox), ("DDT", self._sahne_ddt),
                ("LAT", self._sahne_lat), ("Sonuç", self._sahne_sonuc))

    # --- oynatıcı ---------------------------------------------------------------------------
    def baslat(
        self, cisim: SonluCisimBase, sbox: SBoxSonuc, analiz: AnalizSonuc,
        bilgi: dict[int, GFElemanBilgi], hucreler: dict[str, tuple[int, int]], nlm_ust: int,
    ) -> None:
        """Hesaplanmış sonuçlarla sunumu ilk sahneden oynatır."""
        self.cisim, self.sbox, self.analiz, self.bilgi = cisim, sbox, analiz, bilgi
        self.hucreler, self.nlm_ust = hucreler, nlm_ust
        self.ifade = sbox.ifade if len(sbox.ifade) <= 24 else sbox.ifade[:21] + "..."
        self.n, self.m = len(sbox.tablo), sbox.m
        self.tuval.focus_set()
        self.no = 0
        self.git(0)

    def bitir(self) -> None:
        self._durdur("sahne")
        self.no = None
        self._duraklat_ayarla(False)
        self.tuval.delete("all")

    def git(self, no: int) -> None:
        """İstenen sahneyi baştan oynatır; ilk ve son sahnenin dışına çıkmaz."""
        if self.no is None:  # sunum başlamadı: gösterilecek sonuç yok
            return
        self.no = max(0, min(no, len(self._adim_lbl) - 1))
        self.tuval.delete("altyazi")
        self._duraklat_ayarla(False)
        self.yenile()

    def yenile(self) -> None:
        """Geçerli sahneyi baştan çizer (boyut veya tema değişince de çağrılır)."""
        if self.no is None:
            return
        r = self._renkler()
        for i, lbl in enumerate(self._adim_lbl):
            secili = i == self.no
            lbl.configure(bg=r["ana"] if secili else r["bg"],
                          fg=r["beyaz"] if secili else r["ikincil"])
        self._zamanla("sahne", 60, self._sahne_kur)

    def duraklat(self) -> None:
        self._duraklat_ayarla(not self.duraklatildi)

    def _duraklat_ayarla(self, durum: bool) -> None:
        self.duraklatildi = durum
        self._duraklat_btn.configure(text="Devam" if durum else "Duraklat")

    def _sahne_kur(self) -> None:
        t = self.tuval
        t.delete("all")
        self._resimler.clear()
        self.r = self._renkler()
        self.W, self.H = max(t.winfo_width(), EN_AZ_GEN), max(t.winfo_height(), EN_AZ_YUK)
        self._kare(self._sahneler()[self.no][1]())

    def _kare(self, sahne: Iterator[int]) -> None:
        bekle = next(sahne, None)
        if bekle is not None:
            self._zamanla("sahne", bekle, self._kare, sahne)
        elif self.no < len(self._adim_lbl) - 1:
            self._zamanla("sahne", SAHNE_ARASI_MS, self.git, self.no + 1)

    # --- ortak çizim parçaları --------------------------------------------------------------
    def _baslik(self, baslik: str, alt: str) -> None:
        self._yazi(28, 30, baslik, F_BASLIK, anchor=tk.W)
        self._yazi(30, 62, alt, F_ALT, self.r["ikincil"], anchor=tk.W)

    def _yazi(self, x: float, y: float, metin: str, font: tuple = F_NORMAL,
              renk: str | None = None, etiket: str | tuple = (), **ek: object) -> int:
        return self.tuval.create_text(x, y, text=_us_yaz(metin), font=font, tags=etiket,
                                      fill=renk or self.r["metin"], **ek)

    def _altyazi(self, metin: str, renk: str | None = None) -> None:
        """Sahnenin altındaki tek satırlık sonuç cümlesi."""
        self.tuval.delete("altyazi")
        self._yazi(self.W / 2, self.H - 20, metin, F_ORTA, renk or self.r["ana"], "altyazi")

    def _kutu(self, x0: float, y0: float, x1: float, y1: float, dolgu: str, kenar: str,
              etiket: str | tuple = (), kalin: int = 2, yari: float = 14) -> int:
        """Köşeleri yuvarlatılmış dikdörtgen."""
        k = min(yari, (x1 - x0) / 2, (y1 - y0) / 2)
        noktalar = (x0 + k, y0, x0 + k, y0, x1 - k, y0, x1 - k, y0, x1, y0, x1, y0 + k, x1, y0 + k,
                    x1, y1 - k, x1, y1 - k, x1, y1, x1 - k, y1, x1 - k, y1, x0 + k, y1, x0 + k, y1,
                    x0, y1, x0, y1 - k, x0, y1 - k, x0, y0 + k, x0, y0 + k, x0, y0)
        return self.tuval.create_polygon(noktalar, smooth=True, fill=dolgu, outline=kenar,
                                         width=kalin, tags=etiket)

    def _daire(self, x: float, y: float, yari: float, dolgu: str, kenar: str,
               etiket: str | tuple = (), kalin: int = 2) -> int:
        return self.tuval.create_oval(x - yari, y - yari, x + yari, y + yari, fill=dolgu,
                                      outline=kenar, width=kalin, tags=etiket)

    def _top(self, x: float, y: float, metin: str, renk: str) -> None:
        """Sahnede uçan, üzerinde değer yazan top."""
        self._daire(x, y, 17, renk, self.r["beyaz"], "top")
        self._yazi(x, y, metin, F_BIT, self.r["beyaz"], "top")

    def _ucur(self, etiket: str, x0: float, y0: float, x1: float, y1: float, kare: int,
              yay: float = 0) -> Iterator[int]:
        """Etiketli öğeleri (x0, y0)'dan (x1, y1)'e, istenirse yay çizerek taşır."""
        ox, oy = 0.0, 0.0
        for i in range(1, kare + 1):
            t = _yumusat(i / kare)
            nx, ny = (x1 - x0) * t, (y1 - y0) * t - yay * 4 * t * (1 - t)
            self.tuval.move(etiket, nx - ox, ny - oy)
            ox, oy = nx, ny
            yield KARE_MS

    def _hx(self, v: int) -> str:
        return self.bilgi[v].hex[2:]

    def _adim_boyu(self) -> int:
        """Büyük cisimde bir karede işlenecek öğe sayısı (sahne en çok 256 karede biter)."""
        return max(1, self.n // 256)

    def _adim_suresi(self, sahne_ms: int) -> int:
        """Büyük cisimde sahne toplam sahne_ms sürsün diye iki adım arası bekleme."""
        return max(KARE_MS, sahne_ms * self._adim_boyu() // self.n)

    # --- 1. yol haritası --------------------------------------------------------------------
    def _sahne_yol(self) -> Iterator[int]:
        r, W, H, t = self.r, self.W, self.H, self.tuval
        self._baslik("Polinomdan kriptanalize", "Bir S-kutusu nasıl doğar, gücü nasıl ölçülür?")
        g, y = W * 0.185, H * 0.53
        gx, boy = g / 2, min(200, H * 0.26)
        polinom = self._polinom()
        duraklar = (
            (W * 0.13, y, "Polinom", polinom, None),
            (W * 0.37, y, f"GF(2^{self.m})", f"{self.n} eleman", self._simge_cark),
            (W * 0.61, y, "S-kutusu", f"S(x) = {self.ifade}", self._simge_kutu),
            (W * 0.86, y - boy * 0.62, "DDT", "fark saldırısı", self._simge_sutun),
            (W * 0.86, y + boy * 0.62, "LAT", "doğrusal saldırı", self._simge_terazi),
        )
        ust = max(94, y - boy * 1.14 - 34)
        for ad, x0, x1 in (("ÜRETİM", duraklar[0][0] - gx, duraklar[2][0] + gx),
                           ("KRİPTANALİZ", duraklar[3][0] - gx, duraklar[3][0] + gx)):
            self._yazi((x0 + x1) / 2, ust, ad, F_ORTA, r["ikincil"])
            t.create_line(x0, ust + 17, x1, ust + 17, fill=r["cizgi"], width=2)
        oklar = {1: (0, 1), 2: (1, 2), 3: (2, 3), 4: (2, 4)}
        for i, (x, yy, ad, aciklama, simge) in enumerate(duraklar):
            if i in oklar:
                a, b = duraklar[oklar[i][0]], duraklar[oklar[i][1]]
                x0, x1 = a[0] + gx + 6, b[0] - gx - 6
                ok = t.create_line(x0, a[1], x0, a[1], fill=r["ana"], width=3, arrow=tk.LAST)
                for k in range(1, 11):
                    d = _yumusat(k / 10)
                    t.coords(ok, x0, a[1], x0 + (x1 - x0) * d, a[1] + (b[1] - a[1]) * d)
                    yield KARE_MS
            etiket, yari = f"durak{i}", boy / 2 if i < 3 else boy * 0.52
            self._kutu(x - gx + 6, yy - yari + 46, x + gx + 6, yy + yari + 46, r["kenar"],
                       r["kenar"], etiket)  # gölge
            self._kutu(x - gx, yy - yari + 40, x + gx, yy + yari + 40, r["kart"], r["ana"], etiket)
            self._daire(x - gx + 4, yy - yari + 44, 14, r["ana"], r["bg"], etiket)
            self._yazi(x - gx + 4, yy - yari + 44, str(i + 1), F_KUCUK, r["beyaz"], etiket)
            if simge:
                simge(x, yy + 18, etiket)
            else:
                self._yazi(x, yy + 18, "P(x)", F_DEV, r["ana"], etiket)
            self._yazi(x, yy + yari + 2, ad, F_ORTA, None, etiket)
            self._yazi(x, yy + yari + 24, aciklama, F_KUCUK, r["ikincil"], etiket,
                       width=g - 12, justify=tk.CENTER)
            yield from self._ucur(etiket, 0, 40, 0, 0, 17)
            yield 350
        self._altyazi("Her durağı sırayla canlandıralım")

    def _polinom(self) -> str:
        p = self.cisim.polinom
        return " + ".join("1" if k == 0 else "x" if k == 1 else f"x^{k}"
                          for k in range(self.m, -1, -1) if p >> k & 1)

    def _simge_cark(self, x: float, y: float, etiket: str) -> None:
        self.tuval.create_oval(x - 34, y - 34, x + 34, y + 34, outline=self.r["cizgi"], width=2,
                               tags=etiket)
        for k in range(8):
            a = k * math.pi / 4
            self._daire(x + 34 * math.cos(a), y + 34 * math.sin(a), 7, self.r["ana"],
                        self.r["kart"], etiket)

    def _simge_kutu(self, x: float, y: float, etiket: str) -> None:
        for k in range(3):
            yy = y - 24 + k * 24
            self.tuval.create_line(x - 58, yy, x - 30, yy, fill=self.r["ana"], width=3,
                                   tags=etiket)
            self.tuval.create_line(x + 30, yy, x + 58, yy, fill=self.r["basari"], width=3,
                                   tags=etiket)
        self._kutu(x - 30, y - 36, x + 30, y + 36, self.r["ana"], self.r["ana"], etiket)
        self._yazi(x, y, "S", F_DEV, self.r["beyaz"], etiket)

    def _simge_sutun(self, x: float, y: float, etiket: str) -> None:
        for k, h in enumerate((18, 34, 22, 56, 28, 14)):
            x0 = x - 48 + k * 16
            self.tuval.create_rectangle(x0, y + 28 - h, x0 + 12, y + 28, outline="", tags=etiket,
                                        fill=self.r["vurgu"] if h == 56 else self.r["ana"])

    def _simge_terazi(self, x: float, y: float, etiket: str) -> None:
        t, r = self.tuval, self.r
        t.create_line(x, y - 26, x, y + 28, fill=r["ikincil"], width=4, tags=etiket)
        t.create_line(x - 46, y - 14, x + 46, y - 34, fill=r["ana"], width=4, tags=etiket)
        for dx, dy in ((-46, -14), (46, -34)):
            t.create_arc(x + dx - 20, y + dy, x + dx + 20, y + dy + 36, start=180, extent=180,
                         fill=r["ana"], outline="", tags=etiket)

    # --- 2. cisim çarkı ---------------------------------------------------------------------
    def _sahne_cark(self) -> Iterator[int]:
        r, W, H, t = self.r, self.W, self.H, self.tuval
        kuvvetler = self.cisim.elemanlar("kuvvet")[1:]
        N, m, ustte = len(kuvvetler), self.m, self.cisim.uretec == 2
        ek = "" if ustte else f"   (üreteç α = {self.bilgi[self.cisim.uretec].polinom})"
        self._baslik(f"GF(2^{m}): α çarkı", f"Her adımda bir önceki eleman α ile çarpılır{ek}")
        cx, cy, R = W * 0.31, H / 2 + 22, min(W * 0.25, (H - 226) / 2)
        yari = max(1.5, min(21, math.pi * R / N * 0.82))
        yer = [(cx + R * math.sin(2 * math.pi * k / N), cy - R * math.cos(2 * math.pi * k / N))
               for k in range(N)]
        for k, (x, y) in enumerate(yer):
            self._daire(x, y, yari, r["kart"], r["cizgi"], f"dugum{k}", 1 if N > 64 else 2)
            if N <= 16:
                a = 2 * math.pi * k / N
                self._yazi(cx + (R + 38) * math.sin(a), cy - (R + 38) * math.cos(a), f"α^{k}",
                           F_ORTA, r["ikincil"])
        sag = W * 0.79
        boy = min(40, (W * 0.38) / m - 6)
        bx = sag - (m * (boy + 6) - 6) / 2
        for i in range(m):
            x = bx + i * (boy + 6)
            self._kutu(x, cy - 24, x + boy, cy - 24 + boy, r["bg"], r["ana"], f"bit{i}", 2, 6)
            self._yazi(x + boy / 2, cy - 24 + boy / 2, "0", F_BIT, r["ana"], f"yaz{i}")
        us = self._yazi(sag, cy - 96, "", F_DEV)
        pol = self._yazi(sag, cy + 60, "", F_ORTA, width=W * 0.4, justify=tk.CENTER)
        ipucu = self._yazi(sag, cy + 124, "", F_NORMAL, r["ikincil"], width=W * 0.38,
                           justify=tk.CENTER)
        adim = self._adim_boyu()
        bekle = self._adim_suresi(7000) if N > 64 else max(60, 5200 // N)
        for k in range(0, N, adim):
            son = min(k + adim, N) - 1
            x, y = yer[son]
            if k and N <= TEK_TEK_SINIR:
                self._daire(*yer[k - 1], yari + 6, "", r["vurgu"], "halka", 3)
                yield from self._ucur("halka", *yer[k - 1], x, y, 11)
                t.delete("halka")
            for j in range(k, son + 1):
                t.itemconfigure(f"dugum{j}", fill=r["ana"], outline=r["ana"])
            if N > TEK_TEK_SINIR:  # küçük noktalar arasında nerede olunduğunu ibre gösterir
                t.delete("ibre")
                t.create_line(cx, cy, x, y, fill=r["vurgu"], width=2, tags="ibre")
                self._daire(x, y, 8, r["vurgu"], r["bg"], "ibre")
                self._daire(cx, cy, 5, r["vurgu"], r["bg"], "ibre")
            for j in range(k, son + 1):
                if j and N <= 64:
                    t.tag_lower(t.create_line(*yer[j - 1], *yer[j], fill=r["ana"], width=3))
            v = kuvvetler[son]
            if N <= 31:
                self._yazi(x, y, self._hx(v), F_BIT if N <= 16 else F_KUCUK, r["beyaz"])
            t.itemconfigure(us, text=_us_yaz(f"α^{son}"))
            t.itemconfigure(pol, text=_us_yaz(f"= {self.bilgi[v].polinom}")
                            + f"\n{self.bilgi[v].hex}")
            for i in range(m):
                bir = v >> (m - 1 - i) & 1
                t.itemconfigure(f"bit{i}", fill=r["ana"] if bir else r["bg"])
                t.itemconfigure(f"yaz{i}", text=str(bir), fill=r["beyaz"] if bir else r["ana"])
            tasti = ustte and son and kuvvetler[son - 1] >> (m - 1) & 1
            kalan = self.bilgi[self.cisim.us(2, m)].polinom
            t.itemconfigure(ipucu, fill=r["vurgu"] if tasti else r["ikincil"], text=(
                _us_yaz(f"Taştı! x^{m} yerine {kalan} konur") if tasti
                else "Bitler bir sola kaydı" if son and ustte else "Başlangıç" if not son else ""))
            yield bekle * (2 if tasti and N <= TEK_TEK_SINIR else 1)
        if N <= 64:
            t.tag_lower(t.create_line(*yer[-1], *yer[0], fill=r["basari"], width=3))
        for renk in (r["basari"], r["ana"], r["basari"]):
            for k in range(N):
                t.itemconfigure(f"dugum{k}", fill=renk, outline=renk)
            yield 220
        self._altyazi(f"α^{N} = 1: çark kapandı, 0 dışındaki {N} elemanın hepsi üretildi",
                      r["basari"])

    # --- 3. S-kutusu ------------------------------------------------------------------------
    def _sahne_sbox(self) -> Iterator[int]:
        r, W, H, t, n, tablo = self.r, self.W, self.H, self.tuval, self.n, self.sbox.tablo
        self._baslik("S-kutusu: her giriş bir yuvaya uçar",
                     f"S(x) = {self.ifade}   ·   sağdaki yuvalar çıkış değerleridir")
        sutun = 1 << (self.m + 1) // 2
        satir = n // sutun
        c = min(W * 0.32 / sutun, (H - 200) / satir, 92)
        cy = H / 2 + 24
        yazili = c >= 26  # daha küçük karede yazı okunmaz; satır/sütun başlığı yazılır

        def merkez(ox: float, v: int) -> tuple[float, float]:
            return (ox + (v % sutun - sutun / 2 + 0.5) * c, cy + (v // sutun - satir / 2 + 0.5) * c)

        def kare(ox: float, v: int, dolgu: str, kenar: str, etiket: str) -> None:
            x, y = merkez(ox, v)
            p = 3 if yazili else 0.5
            t.create_rectangle(x - c / 2 + p, y - c / 2 + p, x + c / 2 - p, y + c / 2 - p,
                               fill=dolgu, outline=kenar, tags=etiket)

        sol, sag, orta = W * 0.19, W * 0.81, W / 2
        yazi_t = F_DEV if c >= 70 else F_BIT if c >= 34 else F_KUCUK
        for v in range(n):
            kare(sol, v, r["kart"], r["cizgi"], f"g{v}")
            kare(sag, v, r["bg"], r["cizgi"], f"c{v}")
            if yazili:
                self._yazi(*merkez(sol, v), self._hx(v), yazi_t, r["ikincil"], f"gy{v}")
                self._yazi(*merkez(sag, v), self._hx(v), yazi_t, r["kenar"], f"cy{v}")
        ust = cy - satir * c / 2 - 18
        if not yazili and c >= 16:
            for ox in (sol, sag):
                for k in range(sutun):
                    self._yazi(merkez(ox, k)[0], ust + 8, f"{k:X}", F_KUCUK, r["ikincil"])
                for k in range(satir):
                    self._yazi(ox - sutun * c / 2 - 10, merkez(ox, k * sutun)[1], f"{k:X}", F_KUCUK,
                               r["ikincil"])
            ust -= 18
        self._yazi(sol, ust, "GİRİŞ  x", F_ORTA)
        self._yazi(sag, ust, "ÇIKIŞ  S(x)", F_ORTA)
        bg, bh = min(W * 0.085, 100), min(H * 0.2, 130)
        self._kutu(orta - bg, cy - bh, orta + bg, cy + bh, r["ana"], r["ana"], "makine", 5)
        self._yazi(orta, cy - 12, "S", ("Segoe UI", 44, "bold"), r["beyaz"])
        simdi = self._yazi(orta, cy + bh - 26, "", F_BIT, r["beyaz"])
        sayac = self._yazi(orta, cy + bh + 26, "", F_NORMAL, r["ikincil"])
        dolu = [0] * n
        adim, kare_s = self._adim_boyu(), 13 if n <= 16 else 7
        yield 400
        for x0 in range(0, n, adim):
            for x in range(x0, min(x0 + adim, n)):
                y = tablo[x]
                t.itemconfigure(f"g{x}", fill=r["secim"])
                if n <= TEK_TEK_SINIR:
                    xg, yg = merkez(sol, x)
                    self._top(xg, yg, self._hx(x), r["ana"])
                    yield from self._ucur("top", xg, yg, orta - bg, cy, kare_s, 65)
                    t.delete("top")
                    t.itemconfigure("makine", outline=r["vurgu"])
                    t.itemconfigure(simdi, text=f"{self._hx(x)} → {self._hx(y)}")
                    yield 90
                    t.itemconfigure("makine", outline=r["ana"])
                    xc, yc = merkez(sag, y)
                    self._top(orta + bg, cy, self._hx(y), r["basari"])
                    yield from self._ucur("top", orta + bg, cy, xc, yc, kare_s, 65)
                    t.delete("top")
                dolu[y] += 1
                cakisma = dolu[y] > 1
                t.itemconfigure(f"c{y}", fill=r["hata_bg" if cakisma else "basari_bg"],
                                outline=r["hata" if cakisma else "basari"], width=2)
                if yazili:
                    t.delete(f"cy{y}")
                    self._yazi(*merkez(sag, y), self._hx(y) + (f"×{dolu[y]}" if cakisma else ""),
                               F_ORTA if cakisma and c >= 70 else F_KUCUK if cakisma else yazi_t,
                               r["hata" if cakisma else "basari"], f"cy{y}")
            t.itemconfigure(sayac, text=f"{x + 1} / {n} giriş")
            if n > TEK_TEK_SINIR:
                t.itemconfigure(simdi, text=f"{self._hx(x)} → {self._hx(y)}")
                t.delete("iz")  # son işlenen girişin izlediği yol
                for (xa, ya), (xb, yb) in ((merkez(sol, x), (orta - bg, cy)),
                                           ((orta + bg, cy), merkez(sag, y))):
                    t.create_line(xa, ya, (xa + xb) / 2, min(ya, yb) - 50, xb, yb, smooth=True,
                                  fill=r["vurgu"], width=2, tags="iz")
                    self._daire(xa if xb == orta - bg else xb, ya if xb == orta - bg else yb, 6,
                                r["vurgu"], r["bg"], "iz")
                yield self._adim_suresi(7000)
        t.delete("iz")
        bos = dolu.count(0)
        if bos:
            self._altyazi(f"Birebir değil: {bos} yuva boş kaldı, kırmızı yuvalara birden fazla "
                          "giriş düştü", r["hata"])
        else:
            self._altyazi("Her yuvaya tam bir giriş düştü: S-kutusu birebir, geri çözülebilir",
                          r["basari"])

    # --- 4. DDT -----------------------------------------------------------------------------
    def _sahne_ddt(self) -> Iterator[int]:
        r, W, H, t, n, s = self.r, self.W, self.H, self.tuval, self.n, self.sbox.tablo
        a = self.hucreler["ddt"][0]
        self._baslik("DDT: fark deneyi",
                     f"Girişleri hep {self._hx(a)} kadar farklı iki değer seç, "
                     "çıkışların farkını say")
        y1, y2, yo = H * 0.22, H * 0.38, H * 0.30
        x_g, x_s, x_c, x_f = W * 0.2, W * 0.4, W * 0.58, W * 0.72
        yazilar = []
        for y, ad in ((y1, "x"), (y2, f"x ⊕ {self._hx(a)}")):
            self._yazi(x_g - 62, y, ad, F_ORTA, r["ikincil"], anchor=tk.E)
            t.create_line(x_g + 30, y, x_s - 40, y, fill=r["ana"], width=3, arrow=tk.LAST)
            t.create_line(x_s + 40, y, x_c - 34, y, fill=r["ana"], width=3, arrow=tk.LAST)
            t.create_line(x_c + 34, y, x_f - 24, yo, fill=r["ana"], width=3, arrow=tk.LAST)
            self._kutu(x_s - 38, y - 27, x_s + 38, y + 27, r["ana"], r["ana"], "makine", 4)
            self._yazi(x_s, y, "S", F_ORTA, r["beyaz"])
            for x in (x_g, x_c):
                self._kutu(x - 32, y - 21, x + 32, y + 21, r["kart"], r["cizgi"])
                yazilar.append(self._yazi(x, y, "", F_BIT))
        self._daire(x_f, yo, 24, r["bg"], r["vurgu"], (), 3)
        self._yazi(x_f, yo, "⊕", F_ORTA, r["vurgu"])
        fark_y = self._yazi(x_f + 44, yo, "", F_ORTA, r["vurgu"], anchor=tk.W)

        taban, sol, gen = H - 72, 84, (W - 140) / n
        maks = max(self.analiz.ddt[a])
        birim = (taban - H * 0.5) / maks
        for v in range(0, maks + 1, max(2, maks // 8 * 2)):  # DDT değerleri hep çifttir
            t.create_line(sol, taban - v * birim, W - 50, taban - v * birim, fill=r["kenar"])
            self._yazi(sol - 12, taban - v * birim, str(v), F_KUCUK, r["ikincil"], anchor=tk.E)
        self._yazi(34, (taban + H * 0.5) / 2, "kaç kez?", F_KUCUK, r["ikincil"], angle=90)
        t.create_line(sol, taban, W - 50, taban, fill=r["ikincil"], width=2)
        bosluk = min(4.0, gen * 0.15)
        for b in range(n):
            x0 = sol + b * gen
            t.create_rectangle(x0 + bosluk, taban, x0 + gen - bosluk, taban, fill=r["ana"],
                               outline="", tags=f"s{b}")
            if gen >= 20 or b % (n // 4) == 0 or b == n - 1:
                self._yazi(x0 + gen / 2, taban + 12, self._hx(b), F_KUCUK, r["ikincil"])
        say = [0] * n
        adim = self._adim_boyu()
        for x0 in range(0, n, adim):
            for x in range(x0, min(x0 + adim, n)):
                cift = (x, s[x], x ^ a, s[x ^ a])
                fark = cift[1] ^ cift[3]
                say[fark] += 1
                hx, hy = sol + (fark + 0.5) * gen, taban - say[fark] * birim
                if n <= TEK_TEK_SINIR:
                    for oge, v in zip(yazilar, cift):
                        t.itemconfigure(oge, text=self._hx(v))
                    t.itemconfigure(fark_y, text=f"= {self._hx(fark)}")
                    t.itemconfigure("makine", outline=r["vurgu"])
                    yield 120
                    t.itemconfigure("makine", outline=r["ana"])
                    self._top(x_f, yo, self._hx(fark), r["vurgu"])
                    yield from self._ucur("top", x_f, yo, hx, hy, 14 if n <= 16 else 8, 24)
                    t.delete("top")
                t.coords(f"s{fark}", hx - gen / 2 + bosluk, hy, hx + gen / 2 - bosluk, taban)
                if gen >= 20:
                    t.delete(f"n{fark}")
                    self._yazi(hx, hy - 12, str(say[fark]), F_NORMAL, None, f"n{fark}")
            if n > TEK_TEK_SINIR:
                for oge, v in zip(yazilar, cift):
                    t.itemconfigure(oge, text=self._hx(v))
                t.itemconfigure(fark_y, text=f"= {self._hx(fark)}")
                yield self._adim_suresi(5000)
        yield 300
        cizgi_y = taban - maks * birim
        t.create_line(sol, cizgi_y, W - 50, cizgi_y, fill=r["vurgu"], dash=(6, 4), width=2)
        enler = [self._hx(b) for b in range(n) if say[b] == maks]
        liste = ", ".join(enler[:6]) + (", ..." if len(enler) > 6 else "")
        self._yazi(W - 50, cizgi_y - 13, f"en yüksek = {maks}   (çıkış farkı {liste})", F_NORMAL,
                   r["vurgu"], anchor=tk.E)
        for b in range(n):
            if say[b] == maks:
                t.itemconfigure(f"s{b}", fill=r["vurgu"])
        self._altyazi(f"δ = {self.analiz.max_ddt}: sütunlar ne kadar alçaksa saldırgan farkı o "
                      "kadar zor tahmin eder")

    # --- 5. LAT -----------------------------------------------------------------------------
    def _sahne_lat(self) -> Iterator[int]:
        r, W, H, t, n, m = self.r, self.W, self.H, self.tuval, self.n, self.m
        a, b = self.hucreler["lat"]
        self._baslik("LAT: doğrusallık terazisi",
                     f"Γa = {a:0{m}b} ve Γb = {b:0{m}b} maskeleri seçili; giriş ve çıkış eşit mi?")
        px, py, kol = W * 0.31, H * 0.31, min(W * 0.18, 270)
        t.create_polygon(px, py, px - 15, H - 92, px + 15, H - 92, fill=r["cizgi"], outline="")
        self._kutu(px - 80, H - 98, px + 80, H - 82, r["cizgi"], r["cizgi"], yari=6)
        t.create_line(px - kol - 30, py, px + kol + 30, py, fill=r["ikincil"], dash=(4, 4))
        self._yazi(px - kol - 30, py - 12, "denge", F_KUCUK, r["ikincil"], anchor=tk.W)
        if n > 32:
            self._yazi(px, H - 66, f"● = {n // 32} giriş", F_KUCUK, r["ikincil"])
        sag = W * 0.8
        self._kutu(sag - W * 0.16, H * 0.2, sag + W * 0.16, H * 0.74, r["kart"], r["kenar"])
        satir = [self._yazi(sag, H * o, "", f, justify=tk.CENTER) for o, f in (
            (0.26, F_ORTA), (0.35, F_ORTA), (0.42, F_ORTA), (0.52, F_BASLIK), (0.63, F_ORTA))]
        self._yazi(sag, H * 0.69, f"denge noktası: 2^{m - 1} = {n // 2}", F_KUCUK, r["ikincil"])

        def ciz(egim: float, esit: int, farkli: int) -> tuple[tuple[float, float], ...]:
            """Kolu verilen eğimle (sol aşağı: +) ve kefelerdeki topları çizer."""
            t.delete("terazi")
            uclar = []
            dx, dy = kol * math.cos(egim), kol * math.sin(egim)
            t.create_line(px - dx, py + dy, px + dx, py - dy, fill=r["ana"], width=8,
                          capstyle=tk.ROUND, tags="terazi")
            for yon, adet, ad, renk in ((-1, esit, "eşit", r["basari"]),
                                        (1, farkli, "farklı", r["hata"])):
                ux, uy = px + yon * dx, py - yon * dy
                ky = uy + H * 0.27
                for k in (-70, 70):
                    t.create_line(ux, uy, ux + k, ky, fill=r["ikincil"], width=2, tags="terazi")
                # Toplar 8, 7, 6... genişliğinde sıralarla yığılır; büyük n'de 32 topa ölçeklenir.
                kalan, sira = adet if n <= 32 else round(adet * 32 / n), 0
                while kalan > 0:
                    en = min(kalan, max(1, 8 - sira))
                    for i in range(en):
                        self._daire(ux + (i - (en - 1) / 2) * 14, ky - 8 - sira * 13, 6, renk,
                                    r["bg"], "terazi", 1)
                    kalan, sira = kalan - en, sira + 1
                t.create_arc(ux - 76, ky - 24, ux + 76, ky + 24, start=180, extent=180,
                             fill=r["ana"], outline="", tags="terazi")
                self._yazi(ux, ky + 42, f"{ad}: {adet}", F_ORTA, renk, "terazi")
                uclar.append((ux, ky - 16))
            self._daire(px, py, 11, r["vurgu"], r["bg"], "terazi", 3)
            return tuple(uclar)

        esit = farkli = 0
        egim, adim = 0.0, self._adim_boyu()
        uclar = ciz(egim, 0, 0)
        yield 500
        for x0 in range(0, n, adim):
            for x in range(x0, min(x0 + adim, n)):
                sol_b = bin(a & x).count("1") & 1
                sag_b = bin(b & self.sbox.tablo[x]).count("1") & 1
                tamam = sol_b == sag_b
                esit, farkli = esit + tamam, farkli + (not tamam)
            renk = r["basari"] if tamam else r["hata"]
            for oge, yazi in zip(satir, (f"x = {self._hx(x)}", f"Γa•x = {sol_b}",
                                         f"Γb•S(x) = {sag_b}", "eşit" if tamam else "farklı")):
                t.itemconfigure(oge, text=yazi)
            t.itemconfigure(satir[3], fill=renk)
            if n <= TEK_TEK_SINIR:
                hedef = uclar[0 if tamam else 1]
                self._top(sag, H * 0.55, self._hx(x), renk)
                yield from self._ucur("top", sag, H * 0.55, *hedef, 13 if n <= 16 else 8, 70)
                t.delete("top")
            yeni = (esit - farkli) / n * math.radians(32)
            kare = 13 if n <= 16 else 6 if n <= TEK_TEK_SINIR else 1
            for i in range(1, kare + 1):
                # Kol yeni açıyı biraz aşıp geri gelir: sönümlü salınım
                oran = 1.0 if i == kare else 1 - math.exp(-5 * i / kare) * math.cos(9 * i / kare)
                uclar = ciz(egim + (yeni - egim) * oran, esit, farkli)
                yield KARE_MS if n <= TEK_TEK_SINIR else self._adim_suresi(4500)
            egim = yeni
        lat = esit - n // 2
        t.itemconfigure(satir[4], text=f"LAT = {esit} − {n // 2} = {lat}", fill=r["vurgu"])
        self._altyazi(f"Denge = doğrusal ilişki yok. Bu S-kutusunda en büyük sapma "
                      f"{self.analiz.max_lat}")

    # --- 6. sonuç ---------------------------------------------------------------------------
    def _sahne_sonuc(self) -> Iterator[int]:
        r, W, H, t, n, an = self.r, self.W, self.H, self.tuval, self.n, self.analiz
        self._baslik("Sonuç", f"{self._polinom()}   ·   S(x) = {self.ifade}")
        boy = int(min(W * 0.31, H - 220))
        y0 = H / 2 + 10 - boy / 2
        ortuler = []
        for x, ad, matris, enb, isaretli in ((W * 0.18, "DDT", an.ddt, an.max_ddt, False),
                                             (W * 0.515, "LAT", an.lat, an.max_lat, True)):
            resim = matris_resmi(t, matris, lambda v: self._isi_rengi(r, v, enb, isaretli)[0])
            resim.put(r["cizgi"], to=(0, 0))  # (0, 0) her S-kutusunda aynıdır, dikkat çekmesin
            # Küçük tabloda kareler eşit kalsın diye tam katla, büyükte çeyrek katlarla ölçeklenir.
            resim = (resim.zoom(boy // n) if n <= 32
                     else resim.zoom(max(1, 4 * boy // n)).subsample(4))
            self._resimler.append(resim)
            g = resim.width()
            x0, yy = x - g / 2, H / 2 + 10 - g / 2
            t.create_image(x0, yy, anchor=tk.NW, image=resim)
            ortuler.append((t.create_rectangle(x0, yy, x0 + g, yy + g, fill=r["bg"], outline=""),
                            x0, yy, g))
            t.create_rectangle(x0 - 2, yy - 2, x0 + g + 1, yy + g + 1, outline=r["cizgi"], width=2)
            self._yazi(x, yy - 20, ad, F_ORTA)
            aciklama = "pembe: +   turkuaz: −" if isaretli else "belirgin renk: sık görülen fark"
            self._yazi(x, yy + g + 18, aciklama, F_KUCUK, r["ikincil"])
        for i in range(1, 56):
            for oge, x0, yy, g in ortuler:
                t.coords(oge, x0, yy + g * _yumusat(i / 55), x0 + g, yy + g)
            yield KARE_MS
        for oge, *_ in ortuler:
            t.delete(oge)

        gx, gy, R = W * 0.82, y0 + min(100, boy * 0.36), min(86, boy * 0.32)
        oran = an.dogrusalsizlik / self.nlm_ust if self.nlm_ust else 0.0
        t.create_arc(gx - R, gy - R, gx + R, gy + R, start=90, extent=-359.9, style=tk.ARC,
                     outline=r["kenar"], width=16)
        yay = t.create_arc(gx - R, gy - R, gx + R, gy + R, start=90, extent=0, style=tk.ARC,
                           outline=r["ana"], width=16)
        yuzde = self._yazi(gx, gy - 8, "", F_BASLIK)
        self._yazi(gx, gy + 20, "doğrusal değil", F_KUCUK, r["ikincil"])
        for i in range(1, 43):
            d = _yumusat(i / 42) * oran
            t.itemconfigure(yay, extent=-359.9 * d)
            t.itemconfigure(yuzde, text=f"%{round(100 * d)}")
            yield KARE_MS
        renk = r["basari" if self.sbox.birebir else "hata"]
        for i, (metin, yr) in enumerate((
                (f"NLM = {an.dogrusalsizlik} / {self.nlm_ust}", r["ana"]),
                (f"δ = {an.max_ddt}", r["ana"]),
                ("Birebir" if self.sbox.birebir else "Birebir değil", renk))):
            yy, etiket = gy + R + 42 + i * 46, f"kart{i}"
            self._kutu(gx - 100 + 60, yy - 18, gx + 100 + 60, yy + 18, r["kart"], yr, etiket)
            self._yazi(gx + 60, yy, metin, F_ORTA, yr, etiket)
            yield from self._ucur(etiket, 60, 0, 0, 0, 14)
        self._altyazi("En belirgin kareler saldırganın aradığı zayıf noktalardır")
