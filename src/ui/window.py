"""[GRUP 3 — Problem 4] GF(2^m), S-Kutusu, DDT ve LAT için açık/koyu temalı Tkinter arayüzü."""

import random
import time
import tkinter as tk
from tkinter import ttk
from typing import Type

from src.contracts import (
    AnalizSonuc, GFElemanBilgi, KriptanalizBase, SBoxSonuc,
    SKutusuUreticiBase, SonluCisimBase, UygulamaArayuzuBase,
)

BASLIK = "Kriptografi Laboratuvarı — GF(2^m), S-Kutusu, DDT & LAT"
R_ACIK = {
    "bg": "#FFFFFF", "kart": "#F8FAFC", "kenar": "#E2E8F0", "metin": "#0F172A",
    "ikincil": "#64748B", "mavi": "#2563EB", "mavi_h": "#1D4ED8", "beyaz": "#FFFFFF",
    "basari": "#16A34A", "basari_bg": "#F0FDF4", "hata": "#DC2626", "hata_bg": "#FEF2F2",
    "cizgi": "#CBD5E1", "secim": "#DBEAFE",
}
R_KOYU = {
    "bg": "#0F172A", "kart": "#1E293B", "kenar": "#334155", "metin": "#F8FAFC",
    "ikincil": "#94A3B8", "mavi": "#3B82F6", "mavi_h": "#2563EB", "beyaz": "#FFFFFF",
    "basari": "#4ADE80", "basari_bg": "#052E16", "hata": "#F87171", "hata_bg": "#450A0A",
    "cizgi": "#475569", "secim": "#1E3A5F",
}
R = R_ACIK
F_UI, F_KALIN, F_BAS = ("Segoe UI", 10), ("Segoe UI", 10, "bold"), ("Segoe UI", 13, "bold")
F_KUCUK, F_DEG, F_KOD = ("Segoe UI", 9), ("Segoe UI", 12, "bold"), ("Consolas", 10)
ORNEKLER = (
    ("GF(2^4) • x^-1", "x^4 + x + 1", "x^-1"),
    ("GF(2^4) • x^7", "x^4 + x + 1", "x^7"),
    ("GF(2^3) • x^-1", "x^3 + x + 1", "x^-1"),
    ("AES GF(2^8) • x^-1", "x^8 + x^4 + x^3 + x + 1", "x^-1"),
)
DDT_FORMUL = "DDT[Δx][Δy] = #{ x ∈ [0, N−1] | S(x) ⊕ S(x ⊕ Δx) = Δy }"
LAT_FORMUL = "LAT[a][b] = #{ x ∈ [0, N−1] | ⟨a, x⟩ = ⟨b, S(x)⟩ } − N/2"
GF_BASLIK = ["Ondalık", "İkili", "Hex", "Kuvvet", "Ters", "Polinom"]
SBOX_BASLIK = ["x", "x (İkili)", "x (Hex)", "S(x)", "S(x) (İkili)", "S(x) (Hex)"]
KART_BASLIK = ("Cisim & Boyut", "Birebir (Evet/Hayır)", "Max DDT (δ)", "Max |LAT| & Doğrusalsızlık")
MAKS_M = 10  # DDT/LAT n×n büyür: m = 10'da ~3 sn, m = 16'da arayüz donar
SEMA_SINIR = 32  # Bundan büyük S-kutularında tüm eşleme çizgileri okunmaz hale gelir
SIM_SEMBOLLER = ("✦", "✧", "★", "·")
SIM_RENK_ACIK = ("#2563EB", "#EC4899", "#EAB308", "#8B5CF6", "#06B6D4")
SIM_RENK_KOYU = ("#FDE047", "#38BDF8", "#F472B6", "#C084FC", "#4ADE80")


def _tablo_doldur(
    agac: ttk.Treeview, basliklar: list[str], satirlar: list[tuple], gen: int | None = None
) -> None:
    """Verilen Treeview bileşenini zebra satırlarla tek noktadan doldurur."""
    sutunlar = [f"c{i}" for i in range(len(basliklar))]
    agac.delete(*agac.get_children())
    agac.configure(columns=sutunlar)
    for i, (kod, baslik) in enumerate(zip(sutunlar, basliklar)):
        agac.heading(kod, text=baslik)
        w = (72 if i == 0 else gen) if gen else 110
        agac.column(kod, width=w, minwidth=36, anchor=tk.CENTER, stretch=(gen is None))
    for i, satir in enumerate(satirlar):
        agac.insert("", tk.END, tags=("cift" if i % 2 == 0 else "tek",), values=satir)


def _karistir(r1: str, r2: str, t: float) -> str:
    """İki hex rengi t oranında karıştırır (ısı haritası için)."""
    a = [int(r1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(r2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def _isi_rengi(r: dict[str, str], deger: int, enbuyuk: int, isaretli: bool) -> tuple[str, bool]:
    """Hücre rengi ve yazının beyaz olup olmayacağı (pozitif mavi, negatif kırmızı)."""
    t = min(1.0, abs(deger) / enbuyuk) if enbuyuk else 0.0
    hedef = r["hata"] if isaretli and deger < 0 else r["mavi_h"]
    return _karistir(r["bg"], hedef, t * 0.9), t > 0.55


class UygulamaArayuzu(UygulamaArayuzuBase):
    """Problem 4 implementasyonu: UygulamaArayuzuBase kontratını uygular."""

    def __init__(
        self,
        cisim_sinifi: Type[SonluCisimBase],
        sbox_uretici: SKutusuUreticiBase,
        analizci: KriptanalizBase,
    ) -> None:
        super().__init__(cisim_sinifi, sbox_uretici, analizci)
        self._son_cisim: SonluCisimBase | None = None
        self._son_sbox: SBoxSonuc | None = None
        self._son_bilgi: dict[int, GFElemanBilgi] = {}
        self._tema = "acik"
        self._r = R_ACIK
        self._temalilar: list[tuple[tk.Widget, dict[str, str]]] = []
        self._agaclar: list[ttk.Treeview] = []
        self._birebir_durum: str = "notr"
        self._simler: list[tk.Label] = []
        self._son_sim_t: float = 0.0

    def _hesapla(
        self, polinom: str, ifade: str, sira: str = "polinom"
    ) -> tuple[SonluCisimBase, list[GFElemanBilgi], SBoxSonuc, AnalizSonuc]:
        """Pencere açmadan tüm hesaplama zincirini çalıştırır."""
        cisim = self.cisim_sinifi(polinom)
        if cisim.m > MAKS_M:
            raise ValueError(f"Tablolar en fazla GF(2^{MAKS_M}) için gösterilir: '{polinom.strip()}'")
        return (
            cisim,
            cisim.eleman_tablosu(sira=sira),
            (sb := self.sbox_uretici.olustur(cisim, ifade)),
            self.analizci.analiz_et(sb.tablo),
        )

    def _kaydet(self, widget: tk.Widget, **esleme: str) -> tk.Widget:
        """Widget'ı tema değişiminde otomatik güncellenecek listeye ekler."""
        self._temalilar.append((widget, esleme))
        widget.configure(**{oz: self._r[anahtar] for oz, anahtar in esleme.items()})
        return widget

    def _kutu(
        self, ust: tk.Misc, bg_k: str = "bg", kenar_k: str = "kenar", px: int = 10, py: int = 8
    ) -> tk.Frame:
        k = tk.Frame(ust, highlightthickness=1, padx=px, pady=py)
        self._kaydet(k, bg=bg_k, highlightbackground=kenar_k)
        return k

    def _stilleri_kur(self, kok: tk.Tk) -> None:
        r = self._r
        s = ttk.Style(kok)
        if "clam" in s.theme_names():
            s.theme_use("clam")
        bg, kart, kenar, metin = r["bg"], r["kart"], r["kenar"], r["metin"]
        s.configure(".", background=bg, foreground=metin, font=F_UI)
        s.configure("Birincil.TButton", background=r["mavi"], foreground=r["beyaz"],
                    borderwidth=0, padding=(16, 7), font=F_KALIN)
        s.configure("Ornek.TButton", background=bg, foreground=metin, bordercolor=kenar,
                    lightcolor=kenar, darkcolor=kenar, padding=(10, 4), font=F_KUCUK)
        s.configure("TNotebook", background=bg, borderwidth=0)
        s.configure("TNotebook.Tab", background=kart, foreground=r["ikincil"], padding=(14, 7),
                    bordercolor=kenar, lightcolor=kenar, darkcolor=kenar, font=F_UI)
        s.configure("Treeview", background=bg, fieldbackground=bg, foreground=metin,
                    bordercolor=kenar, rowheight=26, font=F_KOD)
        s.configure("Treeview.Heading", background=kart, foreground=metin, padding=(6, 5),
                    bordercolor=kenar, relief=tk.FLAT, font=F_KALIN)
        s.configure("TRadiobutton", background=bg, foreground=metin, font=F_UI)
        s.configure("TEntry", fieldbackground=bg, foreground=metin, insertcolor=metin,
                    bordercolor=kenar, padding=(6, 5), font=F_KOD)
        s.configure("TSpinbox", fieldbackground=bg, foreground=metin, insertcolor=metin,
                    background=kart, arrowcolor=metin, bordercolor=kenar, padding=(4, 3))
        s.configure("TScrollbar", background=kart, troughcolor=bg, bordercolor=kenar,
                    arrowcolor=r["ikincil"])
        s.map("Birincil.TButton", background=[("active", r["mavi_h"]), ("pressed", r["mavi_h"])],
              foreground=[("active", r["beyaz"])])
        s.map("Ornek.TButton", background=[("active", kenar)], foreground=[("active", metin)])
        s.map("TNotebook.Tab", background=[("selected", bg)], foreground=[("selected", metin)])
        s.map("Treeview", background=[("selected", r["secim"])], foreground=[("selected", metin)])
        s.map("Treeview.Heading", background=[("active", kenar)])
        s.map("TEntry", fieldbackground=[("readonly", kart)], foreground=[("readonly", metin)])
        s.map("TRadiobutton", background=[("active", bg)], foreground=[("active", metin)])

    def _agac_olustur(self, ebeveyn: tk.Frame) -> ttk.Treeview:
        kutu = self._kutu(ebeveyn, px=0, py=0)
        kutu.pack(fill=tk.BOTH, expand=True)
        kutu.rowconfigure(0, weight=1)
        kutu.columnconfigure(0, weight=1)
        agac = ttk.Treeview(kutu, show="headings")
        agac.tag_configure("cift", background=self._r["bg"], foreground=self._r["metin"])
        agac.tag_configure("tek", background=self._r["kart"], foreground=self._r["metin"])
        self._agaclar.append(agac)
        dy = ttk.Scrollbar(kutu, orient=tk.VERTICAL, command=agac.yview)
        dx = ttk.Scrollbar(kutu, orient=tk.HORIZONTAL, command=agac.xview)
        agac.configure(yscrollcommand=dy.set, xscrollcommand=dx.set)
        agac.grid(row=0, column=0, sticky=tk.NSEW)
        dy.grid(row=0, column=1, sticky=tk.NS)
        dx.grid(row=1, column=0, sticky=tk.EW)
        return agac

    def _matris_sekmesi(self, defter: ttk.Notebook, ad: str, formul: str) -> ttk.Treeview:
        tur = "ddt" if "DDT" in ad else "lat"
        s = tk.Frame(defter, padx=8, pady=8)
        self._kaydet(s, bg="bg")
        defter.add(s, text=ad)
        lbl = tk.Label(s, text=formul, font=F_UI)
        self._kaydet(lbl, bg="bg", fg="ikincil")
        lbl.pack(anchor=tk.W)
        bar = tk.Frame(s)
        self._kaydet(bar, bg="bg")
        bar.pack(fill=tk.X, pady=(4, 8))
        gorunum = tk.StringVar(s, value="isi")
        govde = tk.Frame(s)
        self._kaydet(govde, bg="bg")
        for metin, val in (("Isı haritası", "isi"), ("Tablo", "tablo")):
            ttk.Radiobutton(bar, text=metin, variable=gorunum, value=val,
                            command=lambda: self._gorunum_degisti(tur)).pack(side=tk.LEFT,
                                                                             padx=(0, 12))
        bilgi = tk.StringVar(s, value="Farenizi bir hücrenin üstüne getirin: değeri burada "
                                      "gösterilir. Koyu renk = büyük değer.")
        bilgi_lbl = tk.Label(bar, textvariable=bilgi, font=F_KUCUK)
        self._kaydet(bilgi_lbl, bg="bg", fg="mavi")
        bilgi_lbl.pack(side=tk.LEFT)
        govde.pack(fill=tk.BOTH, expand=True)
        isi_kutu = self._kutu(govde, px=0, py=0)
        tuval = tk.Canvas(isi_kutu, highlightthickness=0)
        self._kaydet(tuval, bg="bg")
        dy = ttk.Scrollbar(isi_kutu, orient=tk.VERTICAL, command=tuval.yview)
        dx = ttk.Scrollbar(isi_kutu, orient=tk.HORIZONTAL, command=tuval.xview)
        tuval.configure(yscrollcommand=dy.set, xscrollcommand=dx.set)
        dy.pack(side=tk.RIGHT, fill=tk.Y)
        dx.pack(side=tk.BOTTOM, fill=tk.X)
        tuval.pack(fill=tk.BOTH, expand=True)
        tuval.bind("<Motion>", lambda e: self._isi_goster(tur, e))
        tablo_kutu = tk.Frame(govde)
        self._kaydet(tablo_kutu, bg="bg")
        agac = self._agac_olustur(tablo_kutu)
        if not hasattr(self, "_matris_ui"):
            self._matris_ui: dict[str, dict] = {}
        self._matris_ui[tur] = {"gorunum": gorunum, "isi": isi_kutu, "tablo": tablo_kutu,
                                "tuval": tuval, "bilgi": bilgi, "hucre": 0, "ust": 0}
        isi_kutu.pack(fill=tk.BOTH, expand=True)
        return agac

    def _gorunum_degisti(self, tur: str) -> None:
        u = self._matris_ui[tur]
        acik, kapali = ("isi", "tablo") if u["gorunum"].get() == "isi" else ("tablo", "isi")
        u[kapali].pack_forget()
        u[acik].pack(fill=tk.BOTH, expand=True)

    def _isi_ciz(self, tur: str) -> None:
        """DDT veya LAT matrisini renkli hücrelerle çizer (değer büyüdükçe koyulaşır)."""
        u = self._matris_ui[tur]
        t = u["tuval"]
        t.delete("all")
        analiz, r = getattr(self, "_son_analiz", None), self._r
        if analiz is None:
            return
        matris = analiz.ddt if tur == "ddt" else analiz.lat
        n = len(matris)
        enbuyuk = analiz.max_ddt if tur == "ddt" else analiz.max_lat
        hucre = max(3, min(36, 640 // n))
        ust = 34 if n <= 64 else 6
        u["hucre"], u["ust"] = hucre, ust
        yaz = n <= 32
        for i in range(n):
            if yaz:
                t.create_text(ust - 6, ust + i * hucre + hucre / 2, text=f"{i:X}", anchor=tk.E,
                              font=F_KUCUK, fill=r["ikincil"])
                t.create_text(ust + i * hucre + hucre / 2, ust - 10, text=f"{i:X}",
                              font=F_KUCUK, fill=r["ikincil"])
            for j in range(n):
                v = matris[i][j]
                renk, beyaz = _isi_rengi(r, v, enbuyuk, tur == "lat")
                x0, y0 = ust + j * hucre, ust + i * hucre
                t.create_rectangle(x0, y0, x0 + hucre, y0 + hucre, fill=renk,
                                   outline=r["kenar"] if yaz else "")
                if yaz and v:
                    t.create_text(x0 + hucre / 2, y0 + hucre / 2, text=str(v), font=F_KUCUK,
                                  fill=r["beyaz"] if beyaz else r["metin"])
        if yaz:
            t.create_text(6, 10, anchor=tk.W, font=F_KUCUK, fill=r["ikincil"],
                          text="satır: Δx" if tur == "ddt" else "satır: a, sütun: b")
        t.configure(scrollregion=(0, 0, ust + n * hucre + 10, ust + n * hucre + 10))

    def _isi_goster(self, tur: str, olay: tk.Event) -> None:
        """Farenin altındaki hücrenin konumunu ve değerini yazar."""
        u = self._matris_ui[tur]
        analiz = getattr(self, "_son_analiz", None)
        if analiz is None or not u["hucre"]:
            return
        t = u["tuval"]
        j = int((t.canvasx(olay.x) - u["ust"]) // u["hucre"])
        i = int((t.canvasy(olay.y) - u["ust"]) // u["hucre"])
        matris = analiz.ddt if tur == "ddt" else analiz.lat
        if not (0 <= i < len(matris) and 0 <= j < len(matris)):
            return
        ad = "DDT" if tur == "ddt" else "LAT"
        u["bilgi"].set(f"{ad}[0x{i:X}][0x{j:X}] = {matris[i][j]}")

    def _arayuz_kur(self, kok: tk.Tk) -> None:
        self._kok = kok
        self._temalilar.clear()
        self._agaclar.clear()
        kok.title(BASLIK)
        kok.geometry("1120x760")
        kok.minsize(860, 600)
        self._kaydet(kok, bg="bg")
        self._stilleri_kur(kok)

        self._polinom_var = tk.StringVar(kok, value=ORNEKLER[0][1])
        self._ifade_var = tk.StringVar(kok, value=ORNEKLER[0][2])
        self._sira_var = tk.StringVar(kok, value="polinom")
        self._uyari_var, self._dizi_var = tk.StringVar(kok), tk.StringVar(kok)
        self._tema_btn_var = tk.StringVar(kok, value="🌙 Koyu Tema")
        self._kart_vars = [tk.StringVar(kok, value="-") for _ in range(4)]

        ana = tk.Frame(kok, padx=16, pady=12)
        self._kaydet(ana, bg="bg")
        ana.pack(fill=tk.BOTH, expand=True)

        self._uyari_serit = self._kutu(ana, bg_k="hata_bg", kenar_k="hata", px=10, py=6)
        u_lbl = tk.Label(self._uyari_serit, textvariable=self._uyari_var, font=F_UI, anchor=tk.W)
        self._kaydet(u_lbl, bg="hata_bg", fg="hata")
        u_lbl.pack(fill=tk.X)

        self._ust_kart = self._kutu(ana, bg_k="kart", px=14, py=12)
        self._ust_kart.pack(fill=tk.X, pady=(0, 10))
        bas_satir = tk.Frame(self._ust_kart)
        self._kaydet(bas_satir, bg="kart")
        bas_satir.pack(fill=tk.X, pady=(0, 8))
        bas_lbl = tk.Label(bas_satir, text=BASLIK, font=F_BAS)
        self._kaydet(bas_lbl, bg="kart", fg="metin")
        bas_lbl.pack(side=tk.LEFT)
        ttk.Button(
            bas_satir, textvariable=self._tema_btn_var, style="Ornek.TButton",
            command=self._tema_degistir,
        ).pack(side=tk.RIGHT)

        satir = tk.Frame(self._ust_kart)
        self._kaydet(satir, bg="kart")
        satir.pack(fill=tk.X)
        satir.columnconfigure(1, weight=3)
        satir.columnconfigure(3, weight=2)
        for i, (et, var) in enumerate(
            (("Polinom P(x):", self._polinom_var), ("Haritalama f(x):", self._ifade_var))
        ):
            lbl = tk.Label(satir, text=et, font=F_UI)
            self._kaydet(lbl, bg="kart", fg="metin")
            lbl.grid(row=0, column=i * 2, sticky=tk.W, padx=(0, 8))
            e = ttk.Entry(satir, textvariable=var)
            e.grid(row=0, column=i * 2 + 1, sticky=tk.EW, padx=(0, 14))
            e.bind("<Return>", lambda _e: self._guncelle())
        ttk.Button(satir, text="Hesapla", style="Birincil.TButton", command=self._guncelle).grid(
            row=0, column=4, sticky=tk.E
        )

        ornekler = tk.Frame(self._ust_kart)
        self._kaydet(ornekler, bg="kart")
        ornekler.pack(fill=tk.X, pady=(10, 0))
        orn_lbl = tk.Label(ornekler, text="Hızlı Örnekler:", font=F_KUCUK)
        self._kaydet(orn_lbl, bg="kart", fg="ikincil")
        orn_lbl.pack(side=tk.LEFT, padx=(0, 8))
        for ad, p, f in ORNEKLER:
            btn = ttk.Button(ornekler, text=ad, style="Ornek.TButton",
                             command=lambda p=p, f=f: self._ornek_yukle(p, f))
            btn.pack(side=tk.LEFT, padx=(0, 6))

        cubuk = tk.Frame(ana)
        self._kaydet(cubuk, bg="bg")
        cubuk.pack(fill=tk.X, pady=(0, 10))
        self._kart_widget: list[tuple[tk.Frame, tk.Label, tk.Label]] = []
        for i, baslik in enumerate(KART_BASLIK):
            cubuk.columnconfigure(i, weight=1, uniform="kart")
            if i == 1:
                k = tk.Frame(cubuk, bg=self._r["bg"], highlightbackground=self._r["kenar"],
                             highlightthickness=1, padx=12, pady=8)
                b = tk.Label(k, text=baslik, bg=self._r["bg"], fg=self._r["ikincil"], font=F_KUCUK)
                d = tk.Label(k, textvariable=self._kart_vars[i], bg=self._r["bg"],
                             fg=self._r["metin"], font=F_DEG)
            else:
                k = self._kutu(cubuk, px=12, py=8)
                b = tk.Label(k, text=baslik, font=F_KUCUK)
                self._kaydet(b, bg="bg", fg="ikincil")
                d = tk.Label(k, textvariable=self._kart_vars[i], font=F_DEG)
                self._kaydet(d, bg="bg", fg="metin")
            k.grid(row=0, column=i, sticky=tk.EW, padx=(0, 8 if i < 3 else 0))
            b.pack(anchor=tk.W)
            d.pack(anchor=tk.W, pady=(2, 0))
            self._kart_widget.append((k, b, d))

        defter = ttk.Notebook(ana)
        defter.pack(fill=tk.BOTH, expand=True)

        s1 = tk.Frame(defter, padx=8, pady=8)
        self._kaydet(s1, bg="bg")
        defter.add(s1, text="1. GF(2^m)")
        sira_bar = tk.Frame(s1)
        self._kaydet(sira_bar, bg="bg")
        sira_bar.pack(fill=tk.X, pady=(0, 8))
        for metin, val in (("Polinom Sırası", "polinom"), ("Kuvvet Sırası (α^k)", "kuvvet")):
            ttk.Radiobutton(sira_bar, text=metin, variable=self._sira_var, value=val,
                            command=self._sira_degisti).pack(side=tk.LEFT, padx=(0, 14))
        self._gf_agac = self._agac_olustur(s1)

        s2 = tk.Frame(defter, padx=8, pady=8)
        self._kaydet(s2, bg="bg")
        defter.add(s2, text="2. S-Kutusu")
        dizi_bar = self._kutu(s2, bg_k="kart", px=10, py=8)
        dizi_bar.pack(fill=tk.X, pady=(0, 8))
        ust_d = tk.Frame(dizi_bar)
        self._kaydet(ust_d, bg="kart")
        ust_d.pack(fill=tk.X, pady=(0, 4))
        d_lbl = tk.Label(ust_d, text="S-Kutusu Dizisi:", font=F_KUCUK)
        self._kaydet(d_lbl, bg="kart", fg="ikincil")
        d_lbl.pack(side=tk.LEFT)
        ttk.Button(ust_d, text="Kopyala", style="Ornek.TButton", command=self._kopyala).pack(
            side=tk.RIGHT
        )
        ttk.Entry(dizi_bar, textvariable=self._dizi_var, state="readonly", font=F_KOD).pack(
            fill=tk.X
        )
        self._sbox_agac = self._agac_olustur(s2)

        self._ddt_agac = self._matris_sekmesi(defter, "3. DDT", DDT_FORMUL)
        self._lat_agac = self._matris_sekmesi(defter, "4. LAT", LAT_FORMUL)
        self._sema_sekmesi(kok, defter)
        self._son_analiz: AnalizSonuc | None = None

        kok.bind_all("<Motion>", self._sim_hareket, add="+")

    def _tema_degistir(self) -> None:
        """Açık ve koyu tema arasında geçiş yapar, tüm bileşenleri yeniden boyar."""
        self._tema = "koyu" if self._tema == "acik" else "acik"
        self._r = R_KOYU if self._tema == "koyu" else R_ACIK
        self._tema_btn_var.set("☀️ Açık Tema" if self._tema == "koyu" else "🌙 Koyu Tema")
        self._stilleri_kur(self._kok)
        for widget, esleme in self._temalilar:
            widget.configure(**{oz: self._r[anahtar] for oz, anahtar in esleme.items()})
        for agac in self._agaclar:
            agac.tag_configure("cift", background=self._r["bg"], foreground=self._r["metin"])
            agac.tag_configure("tek", background=self._r["kart"], foreground=self._r["metin"])
        self._birebir_kart_yenile()
        self._sema_ciz()
        self._isi_ciz("ddt")
        self._isi_ciz("lat")

    def _sim_hareket(self, olay: tk.Event) -> None:
        """Fare hareketinde tıklamaları engellemeden küçük sim parçacıkları üretir."""
        simdi = time.monotonic()
        if simdi - self._son_sim_t < 0.04 or len(self._simler) >= 14:
            return
        self._son_sim_t = simdi
        rx = olay.x_root - self._kok.winfo_rootx() + random.randint(10, 20)
        ry = olay.y_root - self._kok.winfo_rooty() + random.randint(10, 20)
        self._sim_ekle(rx, ry)

    def _sim_ekle(self, x: int, y: int) -> None:
        renkler = SIM_RENK_KOYU if self._tema == "koyu" else SIM_RENK_ACIK
        parca = tk.Label(
            self._kok,
            text=random.choice(SIM_SEMBOLLER),
            bg=self._r["bg"],
            fg=random.choice(renkler),
            font=("Segoe UI", random.choice((9, 11, 13))),
            bd=0,
            padx=0,
            pady=0,
        )
        parca.place(x=x, y=y)
        self._simler.append(parca)
        dx, dy = random.choice((-2, -1, 1, 2)), random.choice((1, 2, 3))
        self._sim_adim(parca, x, y, dx, dy, 4)

    def _sim_adim(self, parca: tk.Label, x: int, y: int, dx: int, dy: int, kalan: int) -> None:
        try:
            if kalan <= 0 or not parca.winfo_exists():
                if parca in self._simler:
                    self._simler.remove(parca)
                parca.destroy()
                return
            nx, ny = x + dx, y + dy
            parca.place(x=nx, y=ny)
            if kalan == 1:
                parca.configure(font=("Segoe UI", 7))
            self._kok.after(55, lambda: self._sim_adim(parca, nx, ny, dx, dy, kalan - 1))
        except tk.TclError:
            if parca in self._simler:
                self._simler.remove(parca)

    def _sema_sekmesi(self, kok: tk.Tk, defter: ttk.Notebook) -> None:
        """S-kutusunu giriş → kutu → çıkış şeklinde çizen sekmeyi kurar."""
        self._secili_var = tk.IntVar(kok, value=2)
        s = tk.Frame(defter, padx=8, pady=8)
        self._kaydet(s, bg="bg")
        defter.add(s, text="5. S-Kutusu Şeması")
        bar = tk.Frame(s)
        self._kaydet(bar, bg="bg")
        bar.pack(fill=tk.X, pady=(0, 8))
        g_lbl = tk.Label(bar, text="Giriş x:", font=F_KALIN)
        self._kaydet(g_lbl, bg="bg", fg="metin")
        g_lbl.pack(side=tk.LEFT)
        self._secim = ttk.Spinbox(bar, from_=0, to=15, width=6, textvariable=self._secili_var,
                                  command=self._sema_ciz, font=F_KOD)
        self._secim.pack(side=tk.LEFT, padx=(6, 12))
        self._secim.bind("<Return>", lambda _e: self._sema_ciz())
        acik = tk.Label(
            bar,
            text="Bir giriş seçin ya da alttaki listeden bir girişe tıklayın; "
                 "o girişin S-kutusundan geçip hangi çıkışa gittiği mavi ile gösterilir.",
            font=F_KUCUK,
        )
        self._kaydet(acik, bg="bg", fg="ikincil")
        acik.pack(side=tk.LEFT)
        kutu = self._kutu(s, px=0, py=0)
        kutu.pack(fill=tk.BOTH, expand=True)
        self._tuval = tk.Canvas(kutu, highlightthickness=0)
        self._kaydet(self._tuval, bg="bg")
        dy = ttk.Scrollbar(kutu, orient=tk.VERTICAL, command=self._tuval.yview)
        self._tuval.configure(yscrollcommand=dy.set)
        dy.pack(side=tk.RIGHT, fill=tk.Y)
        self._tuval.pack(fill=tk.BOTH, expand=True)
        self._tuval.bind("<Configure>", lambda _e: self._sema_ciz())
        self._tuval.bind("<MouseWheel>",
                         lambda e: self._tuval.yview_scroll(-1 if e.delta > 0 else 1, "units"))

    def _giris_sec(self, x: int) -> None:
        self._secili_var.set(x)
        self._sema_ciz()

    def _sema_ciz(self) -> None:
        """Üstte seçili girişin bit düzeyinde yolunu, altta tüm x → S(x) eşlemesini çizer."""
        r = self._r
        t, sb, bilgi = self._tuval, self._son_sbox, self._son_bilgi
        t.delete("all")
        if sb is None:
            return
        n, m, tablo = len(sb.tablo), sb.m, sb.tablo
        try:
            x = int(self._secili_var.get()) % n
        except (tk.TclError, ValueError):
            x = 0
        y = tablo[x]
        w = max(t.winfo_width(), 760)
        orta = w / 2

        kare, ara = 24, 8
        yuk = m * kare + (m - 1) * ara
        kx0, kx1 = orta - 130, orta + 130
        ky0 = 48
        ky1 = ky0 + max(yuk, 96)
        bit_y0 = ky0 + (ky1 - ky0 - yuk) / 2
        gx, cx = kx0 - 170, kx1 + 146
        t.create_text(gx + kare / 2, ky0 - 26, text="GİRİŞ  x", font=F_KALIN, fill=r["metin"])
        t.create_text(cx + kare / 2, ky0 - 26, text="ÇIKIŞ  S(x)", font=F_KALIN, fill=r["metin"])
        t.create_rectangle(kx0, ky0, kx1, ky1, fill=r["kart"], outline=r["mavi"], width=2)
        t.create_text(orta, (ky0 + ky1) / 2 - 14, text="S-KUTUSU", font=F_BAS, fill=r["mavi"])
        t.create_text(orta, (ky0 + ky1) / 2 + 12, text=f"S(x) = {sb.ifade}",
                      font=F_KOD, fill=r["metin"])
        for i in range(m):
            bit = m - 1 - i
            yy = bit_y0 + i * (kare + ara)
            for sol, deger in ((gx, x), (cx, y)):
                bir = deger >> bit & 1
                t.create_rectangle(sol, yy, sol + kare, yy + kare, outline=r["mavi"],
                                   fill=r["mavi"] if bir else r["bg"])
                t.create_text(sol + kare / 2, yy + kare / 2, text=str(bir), font=F_KALIN,
                              fill=r["beyaz"] if bir else r["mavi"])
            t.create_text(gx - 8, yy + kare / 2, text=f"b{bit}", anchor=tk.E,
                          font=F_KUCUK, fill=r["ikincil"])
            t.create_text(cx + kare + 8, yy + kare / 2, text=f"b{bit}", anchor=tk.W,
                          font=F_KUCUK, fill=r["ikincil"])
            t.create_line(gx + kare, yy + kare / 2, kx0, yy + kare / 2, fill=r["mavi"],
                          width=2, arrow=tk.LAST)
            t.create_line(kx1, yy + kare / 2, cx, yy + kare / 2, fill=r["mavi"],
                          width=2, arrow=tk.LAST)
        alt = ky1 + 22
        t.create_text(gx + kare / 2, alt, text=f"{bilgi[x].hex}  =  {x}", font=F_KOD,
                      fill=r["metin"])
        t.create_text(cx + kare / 2, alt, text=f"{bilgi[y].hex}  =  {y}", font=F_KOD,
                      fill=r["metin"])
        t.create_text(orta, alt + 28, font=F_DEG, fill=r["mavi"],
                      text=f"S({bilgi[x].hex}) = {bilgi[y].hex}     "
                           f"({bilgi[x].ikili}  →  {bilgi[y].ikili})")

        y0 = alt + 130
        if n > SEMA_SINIR:
            t.create_text(orta, y0 - 30, width=w - 80, font=F_UI, fill=r["ikincil"],
                          text=f"{n} elemanlı S-kutusunda tüm eşleme çizgileri birbirine girer; "
                               f"bu yüzden tam çizim {SEMA_SINIR} elemana kadar gösterilir. "
                               "Yukarıdan istediğiniz girişi seçerek yolunu izleyebilirsiniz.")
            t.configure(scrollregion=t.bbox("all"))
            return
        sat, yari = 28, 56
        lx, rx = orta - 300, orta + 300
        gelen = [0] * n
        for v in tablo:
            gelen[v] += 1
        t.create_text(orta, y0 - 52, font=F_KALIN, fill=r["metin"],
                      text="Tüm girişlerin eşlemesi: her ok bir x değerini S(x) değerine bağlar")
        t.create_text(lx, y0 - 26, text="Giriş x", font=F_KALIN, fill=r["metin"])
        t.create_text(rx, y0 - 26, text="Çıkış S(x)", font=F_KALIN, fill=r["metin"])
        t.create_rectangle(orta - 110, y0 - 14, orta + 110, y0 + (n - 1) * sat + 14,
                           fill=r["kart"], outline=r["kenar"])
        t.create_text(orta, y0 - 26, text="S-KUTUSU", font=F_KALIN, fill=r["mavi"])
        for i in range(n):
            if i != x:
                t.create_line(lx + yari, y0 + i * sat, rx - yari, y0 + tablo[i] * sat,
                              fill=r["cizgi"], arrow=tk.LAST)
        t.create_line(lx + yari, y0 + x * sat, rx - yari, y0 + y * sat, fill=r["mavi"],
                      width=3, arrow=tk.LAST)
        for i in range(n):
            yy = y0 + i * sat
            etiket = f"{bilgi[i].hex}  {bilgi[i].ikili}"
            secili_g = i == x
            t.create_rectangle(lx - yari, yy - 11, lx + yari, yy + 11, tags=(f"g{i}",),
                               fill=r["mavi"] if secili_g else r["bg"],
                               outline=r["mavi"] if secili_g else r["kenar"])
            t.create_text(lx, yy, text=etiket, font=F_KOD, tags=(f"g{i}",),
                          fill=r["beyaz"] if secili_g else r["metin"])
            t.tag_bind(f"g{i}", "<Button-1>", lambda _e, i=i: self._giris_sec(i))
            t.tag_bind(f"g{i}", "<Enter>", lambda _e: t.configure(cursor="hand2"))
            t.tag_bind(f"g{i}", "<Leave>", lambda _e: t.configure(cursor=""))
            if i == y:
                dolgu, kenar, yazi = r["mavi"], r["mavi"], r["beyaz"]
            elif gelen[i] == 0:
                dolgu, kenar, yazi = r["kart"], r["kenar"], r["ikincil"]
            elif gelen[i] > 1:
                dolgu, kenar, yazi = r["hata_bg"], r["hata"], r["hata"]
            else:
                dolgu, kenar, yazi = r["bg"], r["kenar"], r["metin"]
            t.create_rectangle(rx - yari, yy - 11, rx + yari, yy + 11, fill=dolgu, outline=kenar)
            t.create_text(rx, yy, text=etiket, font=F_KOD, fill=yazi)
        if not sb.birebir:
            t.create_text(orta, y0 + n * sat + 12, font=F_KUCUK, fill=r["hata"],
                          text="Birebir değil: kırmızı çıkışlara birden fazla giriş gidiyor, "
                               "gri çıkışlara hiçbir giriş gitmiyor.")
        t.configure(scrollregion=(0, 0, w, t.bbox("all")[3] + 20))

    def _guncelle(self) -> None:
        try:
            cisim, elemanlar, sbox, analiz = self._hesapla(
                self._polinom_var.get(), self._ifade_var.get(), self._sira_var.get()
            )
        except ValueError as hata:
            self._uyari_var.set(str(hata))
            if not self._uyari_serit.winfo_ismapped():
                self._uyari_serit.pack(fill=tk.X, pady=(0, 8), before=self._ust_kart)
            self._son_cisim = None
            self._dizi_var.set("")
            for v in self._kart_vars:
                v.set("-")
            self._birebir_durum = "notr"
            self._birebir_kart_yenile()
            for agac in (self._gf_agac, self._sbox_agac, self._ddt_agac, self._lat_agac):
                _tablo_doldur(agac, [], [])
            self._son_sbox, self._son_analiz = None, None
            self._sema_ciz()
            self._isi_ciz("ddt")
            self._isi_ciz("lat")
            return

        if self._uyari_serit.winfo_ismapped():
            self._uyari_serit.pack_forget()
        self._uyari_var.set("")
        self._son_cisim = cisim

        self._kart_vars[0].set(f"GF(2^{cisim.m}) • {cisim.boyut} eleman")
        self._kart_vars[1].set("Evet" if sbox.birebir else "Hayır")
        self._kart_vars[2].set(f"δ = {analiz.max_ddt}")
        self._kart_vars[3].set(f"|LAT| = {analiz.max_lat} • NLM = {analiz.dogrusalsizlik}")
        self._birebir_durum = "basari" if sbox.birebir else "hata"
        self._birebir_kart_yenile()

        bilgi = {e.ondalik: e for e in elemanlar}
        self._gf_doldur(elemanlar)
        self._dizi_var.set("[" + ", ".join(bilgi[v].hex for v in sbox.tablo) + "]")
        sbox_satir = [
            (x, bilgi[x].ikili, bilgi[x].hex, sx, bilgi[sx].ikili, bilgi[sx].hex)
            for x, sx in enumerate(sbox.tablo)
        ]
        _tablo_doldur(self._sbox_agac, SBOX_BASLIK, sbox_satir)

        n = len(analiz.ddt)
        hx = [bilgi[j].hex for j in range(n)]
        gen = 52 if n <= 16 else 44
        _tablo_doldur(self._ddt_agac, ["Δx \\ Δy", *hx],
                      [(bilgi[i].hex, *r) for i, r in enumerate(analiz.ddt)], gen)
        _tablo_doldur(self._lat_agac, ["a \\ b", *hx],
                      [(bilgi[i].hex, *r) for i, r in enumerate(analiz.lat)], gen)

        self._son_sbox, self._son_bilgi = sbox, bilgi
        self._secim.configure(to=n - 1)
        self._sema_ciz()
        self._son_analiz = analiz
        self._isi_ciz("ddt")
        self._isi_ciz("lat")

    def _birebir_kart_yenile(self) -> None:
        r = self._r
        if self._birebir_durum == "basari":
            bg, kenar, fg = r["basari_bg"], r["basari"], r["basari"]
        elif self._birebir_durum == "hata":
            bg, kenar, fg = r["hata_bg"], r["hata"], r["hata"]
        else:
            bg, kenar, fg = r["bg"], r["kenar"], r["metin"]
        k, b, d = self._kart_widget[1]
        k.configure(bg=bg, highlightbackground=kenar)
        b.configure(bg=bg, fg=r["ikincil"])
        d.configure(bg=bg, fg=fg)

    def _gf_doldur(self, elemanlar: list[GFElemanBilgi]) -> None:
        satirlar = [(e.ondalik, e.ikili, e.hex, e.kuvvet, e.ters, e.polinom) for e in elemanlar]
        _tablo_doldur(self._gf_agac, GF_BASLIK, satirlar)

    def _sira_degisti(self) -> None:
        if self._son_cisim is not None:
            self._gf_doldur(self._son_cisim.eleman_tablosu(sira=self._sira_var.get()))

    def _ornek_yukle(self, polinom: str, ifade: str) -> None:
        self._polinom_var.set(polinom)
        self._ifade_var.set(ifade)
        self._guncelle()

    def _kopyala(self) -> None:
        self._kok.clipboard_clear()
        self._kok.clipboard_append(self._dizi_var.get())

    def calistir(self) -> None:
        """Kullanıcı arayüzünü başlatır ve varsayılan örneği hesaplar."""
        kok = tk.Tk()
        self._arayuz_kur(kok)
        self._guncelle()
        kok.mainloop()
