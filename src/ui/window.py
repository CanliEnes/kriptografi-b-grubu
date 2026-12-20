"""[GRUP 3 — Problem 4] GF(2^m), S-Kutusu, DDT ve LAT için açık/koyu temalı Tkinter arayüzü."""

import random
import re
import time
import tkinter as tk
from tkinter import ttk
from typing import Callable, Type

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
    # Ders slaytlarındaki tablo görünümü: açık mavi-gri hücreler, beyaz ızgara, kırmızı vurgu
    "ders_bas": "#D0D8E8", "ders_hucre": "#E9EDF4", "ders_cizgi": "#FFFFFF", "vurgu": "#C00000",
}
R_KOYU = {
    "bg": "#0F172A", "kart": "#1E293B", "kenar": "#334155", "metin": "#F8FAFC",
    "ikincil": "#94A3B8", "mavi": "#3B82F6", "mavi_h": "#2563EB", "beyaz": "#FFFFFF",
    "basari": "#4ADE80", "basari_bg": "#052E16", "hata": "#F87171", "hata_bg": "#450A0A",
    "cizgi": "#475569", "secim": "#1E3A5F",
    "ders_bas": "#2B3B5C", "ders_hucre": "#1C2742", "ders_cizgi": "#0F172A", "vurgu": "#FB7185",
}
R = R_ACIK
F_UI, F_KALIN, F_BAS = ("Segoe UI", 10), ("Segoe UI", 10, "bold"), ("Segoe UI", 13, "bold")
F_KUCUK, F_DEG, F_KOD = ("Segoe UI", 9), ("Segoe UI", 12, "bold"), ("Consolas", 10)
F_DERS, F_DERS_K, F_DERS_BAS = ("Calibri", 11), ("Calibri", 11, "bold"), ("Calibri", 13)
ORNEKLER = (
    ("GF(2^4) • x^-1", "x^4 + x + 1", "x^-1"),
    ("GF(2^4) • x^7", "x^4 + x + 1", "x^7"),
    ("GF(2^3) • x^-1", "x^3 + x + 1", "x^-1"),
    ("AES GF(2^8) • x^-1", "x^8 + x^4 + x^3 + x + 1", "x^-1"),
)
# Formüller ders notlarındaki gösterimle yazılır (n: bit sayısı, a/b: giriş/çıkış farkı/maskesi)
DDT_FORMUL = "Fark Dağılım Tablosu:   XOR(a, b) = #{ x ∈ GF(2^n) | S(x) ⊕ S(x ⊕ a) = b }"
LAT_FORMUL = ("Doğrusal Yaklaşım Tablosu:   LAT(Γa, Γb) = #{ x ∈ GF(2^n) | Γa•x = Γb•S(x) }"
              " − 2^(n−1)      NLM_S = 2^(n−1) − maks |LAT(Γa, Γb)|")
EKSENLER = {"ddt": ("Çıkış Farkı (b)", "Giriş Farkı (a)"),
            "lat": ("Çıkış Maskesi (Γb)", "Giriş Maskesi (Γa)")}
DERS_SINIR = 64  # Slayt biçimli tablo bu boyuta kadar çizilir; üstünde ısı haritası ya da liste
ANIM_TOPLAM_MS, ANIM_EN_AZ_MS = 4000, 12  # Hücre animasyonu: toplam süre ve en kısa adım
SAYMA_KARE = 14  # Kartlardaki sayılar bu kadar karede 0'dan hedefe sayar
GF_BASLIK = ["Ondalık", "İkili", "Hex", "Kuvvet", "α gösterimi", "Ters", "Polinom"]
SBOX_BASLIK = ["x", "x (İkili)", "x (Hex)", "S(x)", "S(x) (İkili)", "S(x) (Hex)"]
KART_BASLIK = ("Cisim & Boyut", "Birebir (Evet/Hayır)", "Max DDT (δ)",
               "Max |LAT| & NLM (en fazla)")
MAKS_M = 10  # DDT/LAT n×n büyür: m = 10'da ~3 sn, m = 16'da arayüz donar
SEMA_SINIR = 32  # Bundan büyük S-kutularında tüm eşleme çizgileri okunmaz hale gelir
SIM_SEMBOLLER = ("✦", "✧", "★", "·")
SIM_RENK_ACIK = ("#2563EB", "#EC4899", "#EAB308", "#8B5CF6", "#06B6D4")
SIM_RENK_KOYU = ("#FDE047", "#38BDF8", "#F472B6", "#C084FC", "#4ADE80")
# Canlı şema: bitlerin yol karesi, kutuda bekleme karesi, kare süresi (ms)
SEMA_YOL, SEMA_KUTU, SEMA_KARE_MS = 16, 6, 35
URETIM_IPUCU = "Her x için f(x) değerinin nasıl bulunduğunu adım adım izleyin."
SUNUM_BEKLE = 25  # Sunumda animasyon bitince sonraki adıma kadar beklenen 100 ms'lik dilim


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


def _us_bul(ifade: str) -> int | None:
    """Haritalama tek bir üs ise (x^-1, x^7, ters(x)) üssü, değilse None döndürür."""
    sade = ifade.replace(" ", "").replace("−", "-").replace("**", "^").lower()
    if sade == "x":
        return 1
    if sade in ("ters(x)", "inv(x)"):
        return -1
    eslesme = re.fullmatch(r"x\^\(?([+-]?\d{1,9})\)?", sade)
    return int(eslesme.group(1)) if eslesme else None


def _nlm_ust_siniri(m: int) -> int:
    """m bitlik S-kutusunun alabileceği en büyük doğrusal olmama değeri."""
    # Çift m: 2^(m−1) − 2^(m/2−1) (ders notu). Tek m'de bu sayı tam değildir; ulaşılabilen sınır
    # 2^(m−1) − 2^((m−1)/2) kullanılır.
    return (1 << (m - 1)) - (1 << (m // 2 - 1 if m % 2 == 0 else (m - 1) // 2))


def _onemsiz(tur: str, a: int, b: int) -> bool:
    """Her S-kutusunda sabit olan hücreler (DDT'de a = 0 satırı, LAT'ta (0, 0))."""
    return a == 0 if tur == "ddt" else a == 0 and b == 0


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
        self._isler: dict[str, str] = {}
        self._duraklatildi = False
        self._sunum_no: int | None = None
        self._sbox_hex: list[str] = []
        self._sema_geo: dict | None = None
        self._gf_durum: dict | None = None

    def _hesapla(
        self, polinom: str, ifade: str, sira: str = "polinom"
    ) -> tuple[SonluCisimBase, list[GFElemanBilgi], SBoxSonuc, AnalizSonuc]:
        """Pencere açmadan tüm hesaplama zincirini çalıştırır."""
        cisim = self.cisim_sinifi(polinom)
        if cisim.m > MAKS_M:
            raise ValueError(
                f"Tablolar en fazla GF(2^{MAKS_M}) için gösterilir: '{polinom.strip()}'")
        return (
            cisim,
            cisim.eleman_tablosu(sira=sira),
            (sb := self.sbox_uretici.olustur(cisim, ifade)),
            self.analizci.analiz_et(sb.tablo),
        )

    # --- Animasyon zamanlayıcısı: her animasyonun bir adı ve en çok bir bekleyen karesi vardır ---
    def _zamanla(self, ad: str, ms: int, fonk: Callable, *arg: object) -> None:
        """fonk'u ms sonra çalıştırır; sunum duraklatıldıysa devam edilene kadar bekletir."""
        self._durdur(ad)

        def calis() -> None:
            del self._isler[ad]
            if self._duraklatildi:
                self._zamanla(ad, 100, fonk, *arg)
            else:
                fonk(*arg)

        self._isler[ad] = self._kok.after(ms, calis)

    def _durdur(self, ad: str) -> None:
        if ad in self._isler:
            self._kok.after_cancel(self._isler.pop(ad))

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

    def _tuval_kutusu(self, ebeveyn: tk.Misc) -> tuple[tk.Frame, tk.Canvas]:
        """Kaydırma çubuklu, temaya bağlı bir çizim alanı kurar."""
        kutu = self._kutu(ebeveyn, px=0, py=0)
        tuval = tk.Canvas(kutu, highlightthickness=0)
        self._kaydet(tuval, bg="bg")
        dy = ttk.Scrollbar(kutu, orient=tk.VERTICAL, command=tuval.yview)
        dx = ttk.Scrollbar(kutu, orient=tk.HORIZONTAL, command=tuval.xview)
        tuval.configure(yscrollcommand=dy.set, xscrollcommand=dx.set)
        dy.pack(side=tk.RIGHT, fill=tk.Y)
        dx.pack(side=tk.BOTTOM, fill=tk.X)
        tuval.pack(fill=tk.BOTH, expand=True)
        tuval.bind("<MouseWheel>",
                   lambda e: tuval.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        return kutu, tuval

    def _matris_sekmesi(self, defter: ttk.Notebook, ad: str, formul: str) -> None:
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
        gorunum = tk.StringVar(s, value="ders")
        for metin, val in (("Ders tablosu", "ders"), ("Isı haritası", "isi"), ("Liste", "tablo")):
            ttk.Radiobutton(bar, text=metin, variable=gorunum, value=val,
                            command=lambda: self._gorunum_degisti(tur)).pack(side=tk.LEFT,
                                                                             padx=(0, 12))
        bilgi = tk.StringVar(s, value="Bir hücreye tıklayın: nasıl hesaplandığı sağda "
                                      "adım adım gösterilir.")
        bilgi_lbl = tk.Label(bar, textvariable=bilgi, font=F_KUCUK)
        self._kaydet(bilgi_lbl, bg="bg", fg="mavi")
        bilgi_lbl.pack(side=tk.LEFT)

        govde = tk.Frame(s)
        self._kaydet(govde, bg="bg")
        govde.pack(fill=tk.BOTH, expand=True)
        # Sağ panel: seçili hücrenin ders notundaki gibi satır satır hesabı
        panel = self._kutu(govde, bg_k="kart", px=8, py=6)
        panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(8, 0))
        p_ust = tk.Frame(panel)
        self._kaydet(p_ust, bg="kart")
        p_ust.pack(fill=tk.X, pady=(0, 4))
        p_lbl = tk.Label(p_ust, text="Hücre hesabı", font=F_KALIN)
        self._kaydet(p_lbl, bg="kart", fg="metin")
        p_lbl.pack(side=tk.LEFT)
        ttk.Button(p_ust, text="Atla", style="Ornek.TButton",
                   command=lambda: self._aciklama_yaz(tur)).pack(side=tk.RIGHT)
        ttk.Button(p_ust, text="▶ Adım adım", style="Ornek.TButton",
                   command=lambda: self._aciklama_yaz(tur, animasyon=True)).pack(
            side=tk.RIGHT, padx=(0, 6))
        metin = tk.Text(panel, width=46, wrap=tk.NONE, font=F_KOD, relief=tk.FLAT,
                        highlightthickness=0, padx=6, pady=4, state=tk.DISABLED)
        self._kaydet(metin, bg="bg", fg="metin", insertbackground="metin")
        m_dy = ttk.Scrollbar(panel, orient=tk.VERTICAL, command=metin.yview)
        metin.configure(yscrollcommand=m_dy.set)
        m_dy.pack(side=tk.RIGHT, fill=tk.Y)
        metin.pack(fill=tk.BOTH, expand=True)
        self._metin_etiketle(metin)

        sol = tk.Frame(govde)
        self._kaydet(sol, bg="bg")
        sol.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ders_kutu, ders_tuval = self._tuval_kutusu(sol)
        isi_kutu, tuval = self._tuval_kutusu(sol)
        for t in (ders_tuval, tuval):
            t.bind("<Motion>", lambda e, t=t: self._isi_goster(tur, e, t))
            t.bind("<Button-1>", lambda e, t=t: self._hucre_tikla(tur, e, t))
        ders_tuval.bind("<Configure>", lambda _e: self._ders_boyutla(tur))
        tablo_kutu = tk.Frame(sol)
        self._kaydet(tablo_kutu, bg="bg")
        agac = self._agac_olustur(tablo_kutu)
        if not hasattr(self, "_matris_ui"):
            self._matris_ui: dict[str, dict] = {}
        self._matris_ui[tur] = {"gorunum": gorunum, "isi": isi_kutu, "tablo": tablo_kutu,
                                "ders": ders_kutu, "tuval": tuval, "dtuval": ders_tuval,
                                "bilgi": bilgi, "metin": metin, "secili": None,
                                "hucre": 0, "ust": 0, "geo": None,
                                "agac": agac, "dolu": False, "resim": None}
        ders_kutu.pack(fill=tk.BOTH, expand=True)

    def _metin_etiketle(self, metin: tk.Text) -> None:
        """Hesap panelindeki vurgu renklerini geçerli temaya göre ayarlar."""
        r = self._r
        metin.tag_configure("baslik", font=F_KALIN, foreground=r["metin"])
        metin.tag_configure("ikincil", font=F_KUCUK, foreground=r["ikincil"])
        metin.tag_configure("tutan", foreground=r["vurgu"])
        metin.tag_configure("sonuc", font=("Consolas", 10, "bold"), foreground=r["vurgu"])

    def _gorunum_degisti(self, tur: str) -> None:
        u = self._matris_ui[tur]
        secim = u["gorunum"].get()
        for gorunum in ("ders", "isi", "tablo"):
            if gorunum != secim:
                u[gorunum].pack_forget()
        u[secim].pack(fill=tk.BOTH, expand=True)
        if secim == "tablo":
            self._liste_doldur(tur)

    def _liste_doldur(self, tur: str) -> None:
        """'Liste' görünümünü yalnızca açıldığında doldurur; 256 sütun her hesapta yazılmaz."""
        u, analiz, bilgi = self._matris_ui[tur], self._son_analiz, self._son_bilgi
        if analiz is None or u["dolu"]:
            return
        matris, kose = (analiz.ddt, "a \\ b") if tur == "ddt" else (analiz.lat, "Γa \\ Γb")
        n = len(matris)
        _tablo_doldur(u["agac"], [kose, *(bilgi[j].hex for j in range(n))],
                      [(bilgi[i].hex, *satir) for i, satir in enumerate(matris)],
                      52 if n <= 16 else 44)
        u["dolu"] = True

    def _satir_yuksekligi(self, tur: str) -> int:
        """16 satıra kadar tabloyu pencereye sığdıran satır yüksekliği (18..26 piksel)."""
        n = len(self._son_analiz.ddt)
        yer = self._matris_ui[tur]["dtuval"].winfo_height()
        # Sekme henüz açılmadıysa tuval 1 pikseldir; açılınca <Configure> yeniden çizdirir.
        return max(18, min(26, (yer - 46) // (n + 2))) if yer > 1 else 26

    def _ders_boyutla(self, tur: str) -> None:
        """Pencere boyutu değişince slayt tablosunu yeni yüksekliğe göre yeniden çizer."""
        geo = self._matris_ui[tur]["geo"]
        if geo is not None and len(self._son_analiz.ddt) <= 16 \
                and geo[3] != self._satir_yuksekligi(tur):
            self._ders_ciz(tur)

    def _ders_ciz(self, tur: str) -> None:
        """Matrisi ders slaytlarındaki gibi çizer: eksen başlıkları, hex etiketler, kırmızı maks."""
        u = self._matris_ui[tur]
        t, r = u["dtuval"], self._r
        t.delete("all")
        u["geo"] = None
        analiz = getattr(self, "_son_analiz", None)
        if analiz is None:
            return
        matris = analiz.ddt if tur == "ddt" else analiz.lat
        n = len(matris)
        if n > DERS_SINIR:
            t.create_text(16, 16, anchor=tk.NW, width=560, font=F_UI, fill=r["ikincil"],
                          text=f"{n}×{n} tablo slayt biçiminde okunamayacak kadar büyük. "
                               "'Isı haritası' ya da 'Liste' görünümünü kullanın; hücreye "
                               "tıklayınca hesabı yine sağdaki panelde görünür.")
            t.configure(scrollregion=(0, 0, 600, 80))
            return
        cw, ch = (36, self._satir_yuksekligi(tur)) if n <= 16 else (30, 22) if n <= 32 else (26, 19)
        yazi, kalin = (F_DERS, F_DERS_K) if n <= 32 else (("Calibri", 9), ("Calibri", 9, "bold"))
        bas, hucre, cizgi = r["ders_bas"], r["ders_hucre"], r["ders_cizgi"]
        ust_eksen, sol_eksen = EKSENLER[tur]
        x0, y0 = 30 + cw, 10 + 2 * ch
        sag, alt = x0 + n * cw, y0 + n * ch
        t.create_rectangle(30, 10, x0, y0, fill=bas, outline=cizgi)
        t.create_rectangle(x0, 10, sag, 10 + ch, fill=bas, outline=cizgi)
        t.create_text((x0 + sag) / 2, 10 + ch / 2, text=ust_eksen, font=yazi, fill=r["metin"])
        t.create_rectangle(4, y0, 30, alt, fill=bas, outline=cizgi)
        t.create_text(17, (y0 + alt) / 2, text=sol_eksen, angle=90, font=yazi, fill=r["metin"])
        enbuyuk = analiz.max_ddt if tur == "ddt" else analiz.max_lat
        for k in range(n):
            t.create_rectangle(x0 + k * cw, 10 + ch, x0 + (k + 1) * cw, y0, fill=bas,
                               outline=cizgi)
            t.create_text(x0 + k * cw + cw / 2, 10 + ch * 1.5, text=f"{k:X}", font=yazi,
                          fill=r["metin"])
            t.create_rectangle(30, y0 + k * ch, x0, y0 + (k + 1) * ch, fill=bas, outline=cizgi)
            t.create_text(30 + cw / 2, y0 + k * ch + ch / 2, text=f"{k:X}", font=yazi,
                          fill=r["metin"])
        for i in range(n):
            for j in range(n):
                v = matris[i][j]
                ust = abs(v) == enbuyuk and not _onemsiz(tur, i, j)
                hx, hy = x0 + j * cw, y0 + i * ch
                t.create_rectangle(hx, hy, hx + cw, hy + ch, fill=hucre, outline=cizgi)
                t.create_text(hx + cw / 2, hy + ch / 2, text=str(v), font=kalin if ust else yazi,
                              fill=r["vurgu"] if ust else r["metin"])
        ad = "maks DDT (δ)" if tur == "ddt" else "maks |LAT|"
        alt_yazi = f"Kırmızı: {ad} = {enbuyuk} olan hücreler."
        if tur == "lat":
            m = n.bit_length() - 1
            alt_yazi += (f"   NLM_S = 2^{m - 1} − {enbuyuk} = {n // 2} − {enbuyuk} = "
                         f"{analiz.dogrusalsizlik}")
        t.create_text(x0, alt + 16, anchor=tk.W, text=alt_yazi, font=F_DERS, fill=r["metin"])
        u["geo"] = (x0, y0, cw, ch)
        t.configure(scrollregion=(0, 0, sag + 20, alt + 34))
        self._secim_ciz(tur)

    def _hucre_bul(self, tur: str, olay: tk.Event, tuval: tk.Canvas) -> tuple[int, int] | None:
        """Tıklanan ya da üstünde durulan hücrenin (satır, sütun) indisini bulur."""
        u = self._matris_ui[tur]
        analiz = getattr(self, "_son_analiz", None)
        if analiz is None:
            return None
        if tuval is u["dtuval"]:
            if u["geo"] is None:
                return None
            x0, y0, cw, ch = u["geo"]
        else:
            if not u["hucre"]:
                return None
            x0 = y0 = u["ust"]
            cw = ch = u["hucre"]
        j = int((tuval.canvasx(olay.x) - x0) // cw)
        i = int((tuval.canvasy(olay.y) - y0) // ch)
        n = len(analiz.ddt)
        return (i, j) if 0 <= i < n and 0 <= j < n else None

    def _hucre_tikla(self, tur: str, olay: tk.Event, tuval: tk.Canvas) -> None:
        hucre = self._hucre_bul(tur, olay, tuval)
        if hucre is not None:
            self._hucre_sec(tur, *hucre, animasyon=True)

    def _hucre_sec(self, tur: str, a: int, b: int, animasyon: bool = False) -> None:
        self._matris_ui[tur]["secili"] = (a, b)
        self._secim_ciz(tur)
        self._aciklama_yaz(tur, animasyon)

    def _secim_ciz(self, tur: str) -> None:
        """Seçili hücreyi hocanın notlarındaki gibi kırmızı halkayla işaretler."""
        u, r = self._matris_ui[tur], self._r
        for t in (u["dtuval"], u["tuval"]):
            t.delete("secim")
        if u["secili"] is None:
            return
        a, b = u["secili"]
        if u["geo"] is not None:
            x0, y0, cw, ch = u["geo"]
            hx, hy = x0 + b * cw, y0 + a * ch
            u["dtuval"].create_oval(hx - 4, hy - 3, hx + cw + 4, hy + ch + 3, outline=r["vurgu"],
                                    width=2, tags=("secim",))
        if u["hucre"]:
            k, ust = u["hucre"], u["ust"]
            u["tuval"].create_rectangle(ust + b * k, ust + a * k, ust + (b + 1) * k,
                                        ust + (a + 1) * k, outline=r["vurgu"], width=2,
                                        tags=("secim",))

    def _varsayilan_hucre(self, tur: str) -> tuple[int, int] | None:
        """İlk açılışta gösterilecek hücre: en büyük değerin ilk görüldüğü yer."""
        analiz = self._son_analiz
        if analiz is None:
            return None
        matris = analiz.ddt if tur == "ddt" else analiz.lat
        enbuyuk = analiz.max_ddt if tur == "ddt" else analiz.max_lat
        for i, satir in enumerate(matris):
            for j, v in enumerate(satir):
                if abs(v) == enbuyuk and not _onemsiz(tur, i, j):
                    return i, j
        return None

    def _hesap_satirlari(
        self, tur: str
    ) -> tuple[list[tuple[str, str]], list[tuple[str, bool]], list[tuple[str, str]]] | None:
        """Seçili hücrenin hesabını (başlık, x satırları, sonuç) ders notu biçiminde üretir."""
        u = self._matris_ui[tur]
        sb, analiz = self._son_sbox, getattr(self, "_son_analiz", None)
        if sb is None or analiz is None or u["secili"] is None:
            return None
        a, b = u["secili"]
        s, n = sb.tablo, len(sb.tablo)
        m = n.bit_length() - 1
        h = (m + 3) // 4

        def hx(v: int) -> str:
            return f"{v:0{h}X}"

        satirlar: list[tuple[str, bool]] = []
        if tur == "ddt":
            bas = [(f"XOR({hx(a)}, {hx(b)}) değerini elde edelim\n", "baslik"),
                   (f"S(x) ⊕ S(x ⊕ {hx(a)}) = {hx(b)} olan satırlar * ile işaretlidir.\n\n",
                    "ikincil")]
            for x in range(n):
                y = x ^ a
                fark = s[x] ^ s[y]
                satirlar.append((f"S({hx(x)}) XOR S({hx(y)}) = {hx(s[x])} XOR {hx(s[y])}"
                                 f"  →  {hx(fark)}{'   *' if fark == b else ''}\n", fark == b))
            say = sum(t for _, t in satirlar)
            son = [(f"\n{say} satır işaretli\n", "sonuc"),
                   (f"XOR({hx(a)}, {hx(b)}) = {say}\n", "sonuc")]
        else:
            def bit(v: int) -> str:
                return f"({v:0{m}b})"

            bas = [(f"LAT({hx(a)}, {hx(b)}) değerini elde edelim\n", "baslik"),
                   ("Γa•x = Γb•S(x) eşitliğini sağlayan satırlar * ile işaretlidir.\n\n",
                    "ikincil")]
            for x in range(n):
                sol = bin(a & x).count("1") & 1
                sag = bin(b & s[x]).count("1") & 1
                satirlar.append((f"{bit(a)}•{bit(x)} = {bit(b)}•{bit(s[x])}  →  "
                                 f"{sol}{'=' if sol == sag else '≠'}{sag}"
                                 f"{'   *' if sol == sag else ''}\n", sol == sag))
            say = sum(t for _, t in satirlar)
            son = [(f"\n{say} satır işaretli\n", "sonuc"),
                   (f"LAT({hx(a)}, {hx(b)}) = {say} − 2^{m - 1} = {say - n // 2}\n", "sonuc"),
                   (f"NLM_S = 2^{m - 1} − maks|LAT| = {n // 2} − {analiz.max_lat}"
                    f" = {analiz.dogrusalsizlik}\n", "baslik")]
        if n > 32:  # uzun listede sonuç aşağıda kaybolmasın diye başta da yazılır
            bas.append(son[1])
        return bas, satirlar, son

    def _metne_ekle(self, metin: tk.Text, parcalar: list[tuple[str, str]]) -> None:
        metin.configure(state=tk.NORMAL)
        for yazi, etiket in parcalar:
            metin.insert(tk.END, yazi, etiket)
        metin.configure(state=tk.DISABLED)

    def _anim_iptal(self, tur: str) -> None:
        """Süren hücre animasyonunu durdurur ve tablodaki sayaç rozetini kaldırır."""
        u = self._matris_ui[tur]
        self._durdur(tur)
        self._durdur(f"{tur}_rozet")
        for t in (u["dtuval"], u["tuval"]):
            t.delete("sayac")

    def _aciklama_yaz(self, tur: str, animasyon: bool = False) -> None:
        """Seçili hücrenin hesabını yazar; animasyonda satırlar tek tek akar, sayaç artar."""
        self._anim_iptal(tur)
        u = self._matris_ui[tur]
        metin = u["metin"]
        metin.configure(state=tk.NORMAL)
        metin.delete("1.0", tk.END)
        metin.configure(state=tk.DISABLED)
        parcalar = self._hesap_satirlari(tur)
        if parcalar is None:
            return
        bas, satirlar, son = parcalar
        # Satır uzunluğu m ile büyür (AES'te 57 karakter); panel en uzun satıra göre açılır.
        metin.configure(width=max(46, max(len(yazi) for yazi, _ in satirlar) + 1))
        self._metne_ekle(metin, bas)
        if not animasyon:
            self._metne_ekle(metin, [(y, "tutan" if t else "") for y, t in satirlar] + son)
            return
        gecikme = max(ANIM_EN_AZ_MS, ANIM_TOPLAM_MS // len(satirlar))

        def adim(i: int, say: int) -> None:
            if i == len(satirlar):
                self._metne_ekle(metin, son)
                metin.see(tk.END)
                self._zamanla(f"{tur}_rozet", 700, self._sayac_ciz, tur, None)
                return
            yazi, tutar = satirlar[i]
            self._metne_ekle(metin, [(yazi, "tutan" if tutar else "")])
            metin.see(tk.END)
            say += tutar
            self._sayac_ciz(tur, say, vurgu=tutar)
            self._zamanla(tur, gecikme, adim, i + 1, say)

        self._sayac_ciz(tur, 0)
        self._zamanla(tur, gecikme, adim, 0, 0)

    def _sayac_ciz(self, tur: str, say: int | None, vurgu: bool = False) -> None:
        """Seçili hücrenin üstünde, hesap ilerledikçe artan kırmızı sayaç rozetini çizer."""
        u, r = self._matris_ui[tur], self._r
        for t in (u["dtuval"], u["tuval"]):
            t.delete("sayac")
        if say is None or u["secili"] is None:
            return
        a, b = u["secili"]
        kutular = []
        if u["geo"] is not None:
            x0, y0, cw, ch = u["geo"]
            kutular.append((u["dtuval"], x0 + b * cw, y0 + a * ch, cw, ch))
        if u["hucre"]:
            k, ust = u["hucre"], u["ust"]
            kutular.append((u["tuval"], ust + b * k, ust + a * k, k, k))
        buyut = 3 if vurgu else 0
        for t, hx, hy, w, h in kutular:
            t.create_rectangle(hx - buyut, hy - buyut, hx + w + buyut, hy + h + buyut,
                               fill=r["vurgu"], outline=r["vurgu"], tags=("sayac",))
            t.create_text(hx + w / 2, hy + h / 2, text=str(say), fill=r["beyaz"],
                          font=F_DERS_K, tags=("sayac",))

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
        if not yaz:
            # Her hücreyi ayrı kutu çizmek AES'te 65 bin nesne demek; tek resim olarak basılır.
            renkler = {v: _isi_rengi(r, v, enbuyuk, tur == "lat")[0]
                       for v in {v for satir in matris for v in satir}}
            resim = tk.PhotoImage(master=t, width=n, height=n)
            resim.put(" ".join("{" + " ".join(renkler[v] for v in satir) + "}"
                               for satir in matris))
            u["resim"] = resim.zoom(hucre)  # başvuru tutulmazsa Tk resmi siler
            t.create_image(ust, ust, anchor=tk.NW, image=u["resim"])
        for i in range(n if yaz else 0):
            t.create_text(ust - 6, ust + i * hucre + hucre / 2, text=f"{i:X}", anchor=tk.E,
                          font=F_KUCUK, fill=r["ikincil"])
            t.create_text(ust + i * hucre + hucre / 2, ust - 10, text=f"{i:X}",
                          font=F_KUCUK, fill=r["ikincil"])
            for j in range(n):
                v = matris[i][j]
                renk, beyaz = _isi_rengi(r, v, enbuyuk, tur == "lat")
                x0, y0 = ust + j * hucre, ust + i * hucre
                t.create_rectangle(x0, y0, x0 + hucre, y0 + hucre, fill=renk,
                                   outline=r["kenar"])
                if v:
                    t.create_text(x0 + hucre / 2, y0 + hucre / 2, text=str(v), font=F_KUCUK,
                                  fill=r["beyaz"] if beyaz else r["metin"])
        if yaz:
            t.create_text(6, 10, anchor=tk.W, font=F_KUCUK, fill=r["ikincil"],
                          text="satır: a, sütun: b" if tur == "ddt" else "satır: Γa, sütun: Γb")
        t.configure(scrollregion=(0, 0, ust + n * hucre + 10, ust + n * hucre + 10))
        self._secim_ciz(tur)

    def _isi_goster(self, tur: str, olay: tk.Event, tuval: tk.Canvas) -> None:
        """Farenin altındaki hücrenin konumunu ve değerini yazar."""
        hucre = self._hucre_bul(tur, olay, tuval)
        if hucre is None:
            return
        i, j = hucre
        analiz = self._son_analiz
        assert analiz is not None
        if tur == "ddt":
            self._matris_ui[tur]["bilgi"].set(f"XOR({i:X}, {j:X}) = {analiz.ddt[i][j]}"
                                              "   (tıklayın: hesabı sağda)")
        else:
            self._matris_ui[tur]["bilgi"].set(f"LAT({i:X}, {j:X}) = {analiz.lat[i][j]}"
                                              "   (tıklayın: hesabı sağda)")

    def _arayuz_kur(self, kok: tk.Tk) -> None:
        self._kok = kok
        self._temalilar.clear()
        self._agaclar.clear()
        kok.title(BASLIK)
        # 16×16 tabloların tamamı açılışta görünsün diye ekran elverdiğince yüksek açılır
        gen, yuk = min(1180, kok.winfo_screenwidth() - 40), min(860, kok.winfo_screenheight() - 90)
        kok.geometry(f"{gen}x{yuk}+{(kok.winfo_screenwidth() - gen) // 2}+10")
        kok.minsize(1040, 640)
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
        ttk.Button(bas_satir, text="▶ Sunumu Başlat", style="Ornek.TButton",
                   command=self._sunum_baslat).pack(side=tk.RIGHT, padx=(0, 6))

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
        self._hesap_btn = ttk.Button(satir, text="Hesapla", width=14, style="Birincil.TButton",
                                     command=self._guncelle)
        self._hesap_btn.grid(row=0, column=4, sticky=tk.E)

        ornekler = self._ornek_satir = tk.Frame(self._ust_kart)
        self._kaydet(ornekler, bg="kart")
        ornekler.pack(fill=tk.X, pady=(10, 0))
        orn_lbl = tk.Label(ornekler, text="Hızlı Örnekler:", font=F_KUCUK)
        self._kaydet(orn_lbl, bg="kart", fg="ikincil")
        orn_lbl.pack(side=tk.LEFT, padx=(0, 8))
        for ad, p, f in ORNEKLER:
            btn = ttk.Button(ornekler, text=ad, style="Ornek.TButton",
                             command=lambda p=p, f=f: self._ornek_yukle(p, f))
            btn.pack(side=tk.LEFT, padx=(0, 6))
        self._sunum_satiri_kur()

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
        ttk.Button(sira_bar, text="Atla", style="Ornek.TButton",
                   command=self._gf_anim_atla).pack(side=tk.RIGHT)
        ttk.Button(sira_bar, text="▶ α kuvvetlerini üret", style="Ornek.TButton",
                   command=self._gf_anim_baslat).pack(side=tk.RIGHT, padx=(0, 6))
        gf_kutu, self._gf_tuval = self._tuval_kutusu(s1)
        gf_kutu.pack(fill=tk.X, pady=(0, 8))
        self._gf_tuval.configure(height=190)
        self._gf_tuval.bind("<Configure>", lambda _e: self._gf_yeniden_ciz())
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
        # Ders slaytlarındaki "Giriş / Çıkış" tablosu; listenin üstünde sabit yükseklikte durur
        sbox_kutu, self._sbox_tuval = self._tuval_kutusu(s2)
        uretim_bar = tk.Frame(s2)
        self._kaydet(uretim_bar, bg="bg")
        uretim_bar.pack(fill=tk.X, pady=(0, 8))
        ttk.Button(uretim_bar, text="Atla", style="Ornek.TButton",
                   command=self._sbox_anim_atla).pack(side=tk.RIGHT)
        ttk.Button(uretim_bar, text="▶ S-kutusunu üret", style="Ornek.TButton",
                   command=self._sbox_anim_baslat).pack(side=tk.RIGHT, padx=(0, 6))
        self._uretim_var = tk.StringVar(kok, value=URETIM_IPUCU)
        u_adim = tk.Label(uretim_bar, textvariable=self._uretim_var, font=F_KALIN, anchor=tk.W)
        self._kaydet(u_adim, bg="bg", fg="mavi")
        u_adim.pack(side=tk.LEFT, fill=tk.X, expand=True)
        sbox_kutu.pack(fill=tk.X, pady=(0, 8))
        self._sbox_tuval.configure(height=170)
        self._sbox_agac = self._agac_olustur(s2)

        self._defter = defter
        self._matris_sekmesi(defter, "3. DDT", DDT_FORMUL)
        self._matris_sekmesi(defter, "4. LAT", LAT_FORMUL)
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
        self._sbox_ders_ciz()
        self._gf_yeniden_ciz()
        for tur in ("ddt", "lat"):
            self._metin_etiketle(self._matris_ui[tur]["metin"])
            self._isi_ciz(tur)
            self._ders_ciz(tur)

    def _sbox_ders_ciz(self) -> None:
        """S-kutusunu ders notundaki tablo biçiminde çizer (küçükse yatay, büyükse 16'lı ızgara)."""
        t, r, sb = self._sbox_tuval, self._r, self._son_sbox
        self._durdur("sbox")
        self._uretim_var.set(URETIM_IPUCU)
        self._dizi_yaz(len(self._sbox_hex))
        t.delete("all")
        if sb is None:
            return
        tablo, n, m = sb.tablo, len(sb.tablo), sb.m
        h = (m + 3) // 4
        bas, hucre, cizgi = r["ders_bas"], r["ders_hucre"], r["ders_cizgi"]
        ifade = sb.ifade if len(sb.ifade) <= 40 else sb.ifade[:37] + "..."
        t.create_text(8, 14, anchor=tk.W, font=F_DERS_BAS, fill=r["metin"],
                      text=f"{self._gf_polinom(self._son_cisim.polinom, 'x')}  "
                           "indirgenemez polinomu ve  "
                           f"X → {ifade}  haritalama fonksiyonu ile üretilmiş S-kutusu")
        y0 = 34
        if n <= 16:
            # 4 satır: Hex / Giriş / Çıkış / Hex (ikili satırlar arada)
            sutun, satir_y, etiket_g = max(38, 10 * m + 16), 24, 64
            satirlar = (("Hex", [f"{x:X}" for x in range(n)], False),
                        ("Giriş", [f"{x:0{m}b}" for x in range(n)], True),
                        ("Çıkış", [f"{v:0{m}b}" for v in tablo], True),
                        ("Hex", [f"{v:X}" for v in tablo], False))
            for k, (ad, degerler, kalin) in enumerate(satirlar):
                yy = y0 + k * satir_y
                t.create_rectangle(8, yy, 8 + etiket_g, yy + satir_y, fill=bas, outline=cizgi)
                t.create_text(14, yy + satir_y / 2, anchor=tk.W, text=ad,
                              font=F_DERS_K if kalin else F_DERS, fill=r["metin"])
                for i, d in enumerate(degerler):
                    x = 8 + etiket_g + i * sutun
                    cikis = k >= 2  # son iki satır S(x): üretim animasyonunda tek tek dolar
                    t.create_rectangle(x, yy, x + sutun, yy + satir_y, fill=hucre, outline=cizgi,
                                       tags=(f"k{i}", "kutu") if cikis else ())
                    t.create_text(x + sutun / 2, yy + satir_y / 2, text=d,
                                  font=F_DERS_K if kalin else F_DERS, fill=r["metin"],
                                  tags=(f"d{i}", "deger") if cikis else ())
            alt = y0 + 4 * satir_y
        else:
            # AES slaytındaki gibi: satır = yüksek basamak(lar), sütun = düşük 4 bit
            sutun, satir_y, sol = 14 + 9 * h, 21, 8 + 12 * max(1, h - 1) + 20
            t.create_rectangle(8, y0, sol, y0 + satir_y, fill=bas, outline=cizgi)
            t.create_text((8 + sol) / 2, y0 + satir_y / 2, text="x \\ y", font=F_DERS,
                          fill=r["metin"])
            for j in range(16):
                x = sol + j * sutun
                t.create_rectangle(x, y0, x + sutun, y0 + satir_y, fill=bas, outline=cizgi)
                t.create_text(x + sutun / 2, y0 + satir_y / 2, text=f"{j:x}", font=F_DERS_K,
                              fill=r["metin"])
            for i in range(n // 16):
                yy = y0 + (i + 1) * satir_y
                t.create_rectangle(8, yy, sol, yy + satir_y, fill=bas, outline=cizgi)
                t.create_text((8 + sol) / 2, yy + satir_y / 2, text=f"{i:x}", font=F_DERS_K,
                              fill=r["metin"])
                for j in range(16):
                    x = sol + j * sutun
                    t.create_rectangle(x, yy, x + sutun, yy + satir_y, fill=hucre,
                                       outline=cizgi, tags=(f"k{16 * i + j}", "kutu"))
                    t.create_text(x + sutun / 2, yy + satir_y / 2,
                                  text=f"{tablo[16 * i + j]:0{h}x}", font=F_DERS,
                                  fill=r["metin"], tags=(f"d{16 * i + j}", "deger"))
            alt = y0 + (n // 16 + 1) * satir_y
        bbox = t.bbox("all")
        t.configure(scrollregion=(0, 0, bbox[2] + 10, alt + 10), height=min(alt + 12, 300))

    # --- S-kutusunun x = 0'dan başlayarak tek tek üretilmesi (ders notu 4. hafta) --------------
    def _dizi_yaz(self, adet: int) -> None:
        """S-kutusu dizisinin ilk adet elemanını üstteki kutuya yazar."""
        self._dizi_var.set("[" + ", ".join(self._sbox_hex[:adet]) + "]" if self._sbox_hex else "")

    def _sbox_anim_baslat(self) -> None:
        self._sbox_ders_ciz()
        if self._son_sbox is None:
            return
        self._sbox_tuval.itemconfigure("deger", state=tk.HIDDEN)
        self._sbox_tuval.yview_moveto(0)
        self._zamanla("sbox", 300, self._sbox_kare, 0)

    def _sbox_anim_atla(self) -> None:
        self._sbox_ders_ciz()
        self._sbox_agac.selection_set(())

    def _sbox_kare(self, x: int) -> None:
        """x girişinin çıktısını tabloya yazar, hesabını gösterir ve sıradaki x'e geçer."""
        t, r, sb = self._sbox_tuval, self._r, self._son_sbox
        n = len(sb.tablo)
        t.itemconfigure("kutu", fill=r["ders_hucre"])
        if x >= n:
            self._sbox_agac.selection_set(())
            self._uretim_var.set(f"S-kutusu tamamlandı: {n} girişin hepsi hesaplandı"
                                 f" ({'birebir' if sb.birebir else 'birebir değil'}).")
            return
        # Büyük S-kutularında bir karede birkaç giriş işlenir; toplam süre ~10 sn'yi aşmaz.
        son = min(x + max(1, n // 256), n) - 1
        for i in range(x, son + 1):
            t.itemconfigure(f"d{i}", state=tk.NORMAL)
        t.itemconfigure(f"k{son}", fill=r["secim"])
        self._uretim_var.set(self._uretim_adimi(son))
        self._dizi_yaz(son + 1)
        satir = self._sbox_agac.get_children()[son]
        self._sbox_agac.selection_set(satir)
        self._sbox_agac.see(satir)
        alt, boy = t.bbox(f"k{son}")[3], float(t.cget("scrollregion").split()[3])
        if alt > t.canvasy(t.winfo_height()):
            t.yview_moveto((alt + 8 - t.winfo_height()) / boy)
        self._zamanla("sbox", max(40, 9000 // n), self._sbox_kare, son + 1)

    def _uretim_adimi(self, x: int) -> str:
        """x → S(x) hesabını yazar; tek üslü haritalamada α kuvvetleriyle ara adımları gösterir."""
        sb, bilgi = self._son_sbox, self._son_bilgi
        y, us, k = sb.tablo[x], _us_bul(sb.ifade), bilgi[x].kuvvet_indeksi
        son = f"S({bilgi[x].hex}) = {bilgi[y].hex}"
        if us is None or k is None:
            return f"x = {bilgi[x].hex}   →   f(x) = {sb.ifade[:40]}   →   {son}"
        kalan = k * us % (len(sb.tablo) - 1)
        indirgeme = f" = α^{kalan}" if kalan != k * us else ""
        return (f"x = {bilgi[x].hex} = α^{k}   →   (α^{k})^{us} = α^{k * us}{indirgeme}"
                f"   →   {son}")

    # --- GF(2^m) elemanlarının α ile çarpılarak üretilmesi (ders notu 3. hafta) ---------------
    def _gf_durum_kur(self) -> None:
        """Animasyonu α^0 = 1 durumuna getirir; indirgeme polinomunu cisimden çıkarır."""
        self._durdur("gf")
        c = self._son_cisim
        if c is None:
            self._gf_durum = None
            self._gf_yeniden_ciz()
            return
        m = c.m
        # x^m mod P(x) = x^(m−1) · x ; P = x^m + (bu kalan)
        kalan = c.carp(1 << (m - 1), 2)
        ad = "α" if c.uretec == 2 else "x"
        self._gf_durum = {"v": 1, "k": 0, "faz": 0, "m": m, "P": (1 << m) | kalan, "ad": ad,
                          "kalan": kalan, "tasma": False, "bitti": False,
                          "liste": [f"{ad}^0 = 1"],
                          "not": f"▶ ile {ad}^0 = 1'den başlayıp her adımda {ad} ile çarpılır "
                                 "(bitler sola kayar); derece m olursa P(x) ile XOR yapılır."}
        self._gf_yeniden_ciz()

    def _gf_polinom(self, v: int, ad: str) -> str:
        terimler = [("1" if k == 0 else ad if k == 1 else f"{ad}^{k}")
                    for k in range(v.bit_length() - 1, -1, -1) if v >> k & 1]
        return " + ".join(terimler) or "0"

    def _gf_anim_baslat(self) -> None:
        self._gf_durum_kur()
        if self._gf_durum is not None:
            boyut = 1 << self._gf_durum["m"]
            # Büyük cisimde bir karede birkaç kuvvet üretilir; yoksa GF(2^10) dakikalar sürer.
            self._zamanla("gf", 400, self._gf_adim, max(40, 3600 // boyut),
                          max(1, boyut // 64))

    def _gf_anim_atla(self) -> None:
        if self._gf_durum is None:
            return
        self._durdur("gf")
        while self._gf_durum is not None and not self._gf_durum["bitti"]:
            self._gf_tek_adim()
        self._gf_yeniden_ciz()

    def _gf_adim(self, gecikme: int, tekrar: int) -> None:
        for _ in range(tekrar):
            self._gf_tek_adim()
        self._gf_yeniden_ciz()
        d = self._gf_durum
        if d is not None and not d["bitti"]:
            # İndirgeme adımı izlenebilsin diye taşma karesinde biraz beklenir
            self._zamanla("gf", gecikme * (3 if d["tasma"] else 1), self._gf_adim, gecikme, tekrar)

    def _gf_tek_adim(self) -> None:
        """Bir adım: α ile çarp (sola kaydır) ya da taşmışsa P(x) ile XOR'la."""
        d = self._gf_durum
        if d is None or d["bitti"]:
            return
        m, ad = d["m"], d["ad"]
        if d["faz"] == 0:
            d["v"] <<= 1
            d["k"] += 1
            if d["v"] >> m & 1:
                d["faz"], d["tasma"] = 1, True
                d["not"] = (f"Derece {m} oldu: {ad}^{m} = {self._gf_polinom(d['kalan'], ad)} "
                            f"kuralıyla indirgenir (P = {d['P']:b} ile XOR)")
                return
            d["not"] = f"{ad} ile çarpıldı (bitler sola kaydı), taşma yok"
        else:
            d["v"] ^= d["P"]
            d["faz"], d["tasma"] = 0, False
            d["not"] = f"{d['P']:0{m + 1}b} ile XOR yapıldı, taşan bit silindi"
        d["liste"].append(f"{ad}^{d['k']} = {self._gf_polinom(d['v'], ad)}")
        if d["v"] == 1 or d["k"] >= (1 << m) - 1:
            d["bitti"] = True
            if d["k"] == (1 << m) - 1:
                d["not"] = (f"{ad}^{d['k']} = 1: sıfırdan farklı {d['k']} elemanın hepsi "
                            f"üretildi, {ad} ilkel elemandır.")
            else:
                d["not"] = (f"{ad}^{d['k']} = 1: yalnızca {d['k']} eleman üretildi, {ad} ilkel "
                            f"değil. Bu cismin üreteci {self._son_cisim.uretec}.")

    def _gf_yeniden_ciz(self) -> None:
        """GF animasyonunun güncel karesini çizer: kuvvet, bit kutuları, açıklama, liste."""
        t, r, d = self._gf_tuval, self._r, getattr(self, "_gf_durum", None)
        t.delete("all")
        if d is None:
            return
        m, ad, v = d["m"], d["ad"], d["v"]
        t.create_text(18, 42, anchor=tk.W, text=f"{ad}^{d['k']}", font=("Segoe UI", 20, "bold"),
                      fill=r["metin"])
        kare, ara, x0 = 34, 6, 120
        for i, k in enumerate(range(m, -1, -1)):
            x = x0 + i * (kare + ara)
            bir = v >> k & 1
            t.create_text(x + kare / 2, 14, text=f"x{k}", font=F_KUCUK, fill=r["ikincil"])
            if k == m and not d["tasma"]:
                t.create_rectangle(x, 24, x + kare, 24 + kare, outline=r["kenar"], dash=(3, 3))
                continue
            if k == m:
                dolgu, yazi, kenar = r["vurgu"], r["beyaz"], r["vurgu"]
            else:
                dolgu = r["mavi"] if bir else r["bg"]
                yazi, kenar = (r["beyaz"] if bir else r["mavi"]), r["mavi"]
            t.create_rectangle(x, 24, x + kare, 24 + kare, fill=dolgu, outline=kenar, width=2)
            t.create_text(x + kare / 2, 24 + kare / 2, text=str(bir), font=F_KALIN, fill=yazi)
        sag = x0 + (m + 1) * (kare + ara) + 10
        t.create_text(sag, 42, anchor=tk.W, font=F_DEG, fill=r["metin"],
                      text=f"= {self._gf_polinom(v & ((1 << m) - 1) if not d['tasma'] else v, ad)}")
        t.create_text(18, 80, anchor=tk.W, font=F_UI, fill=r["vurgu"] if d["tasma"] else r["mavi"],
                      text=d["not"])
        genislik = max(t.winfo_width(), 700) - 36
        liste = t.create_text(18, 100, anchor=tk.NW, width=genislik, font=F_KOD,
                              fill=r["ikincil"], text="     ".join(d["liste"]))
        alt = t.bbox(liste)[3] + 10
        t.configure(scrollregion=(0, 0, genislik + 36, alt))
        t.yview_moveto(1.0)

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
                                  command=self._sema_oynat, font=F_KOD)
        self._secim.pack(side=tk.LEFT, padx=(6, 12))
        self._secim.bind("<Return>", lambda _e: self._sema_oynat())
        ttk.Button(bar, text="▶ Oynat", style="Ornek.TButton", command=self._sema_oynat).pack(
            side=tk.LEFT, padx=(0, 12))
        acik = tk.Label(
            bar,
            text="Bir giriş seçin ya da alttaki listeden tıklayın; bitlerin S-kutusundan "
                 "geçip çıkışa gidişi gösterilir.",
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
        self._sema_oynat()

    def _sema_oynat(self) -> None:
        """Seçili girişin bitlerini kutudan geçirip çıkışa taşır; çıkış en sonda görünür."""
        self._sema_ciz()
        if self._sema_geo is not None:
            self._tuval.itemconfigure("cikis", state=tk.HIDDEN)
            self._jeton_ciz(self._sema_geo["gx"], self._sema_geo["x"])
            self._zamanla("sema", 250, self._sema_kare, 1)

    def _jeton_ciz(self, sol: float, deger: int) -> None:
        """Yolda ilerleyen bit kutucuklarını verilen sütuna dizer."""
        t, r, g = self._tuval, self._r, self._sema_geo
        for i, yy in enumerate(g["ys"]):
            bir = deger >> (len(g["ys"]) - 1 - i) & 1
            t.create_oval(sol + 2, yy + 2, sol + g["kare"] - 2, yy + g["kare"] - 2,
                          fill=r["mavi"] if bir else r["bg"], outline=r["vurgu"], width=2,
                          tags=("jeton",))
            t.create_text(sol + g["kare"] / 2, yy + g["kare"] / 2, text=str(bir), font=F_KALIN,
                          fill=r["beyaz"] if bir else r["mavi"], tags=("jeton",))

    def _sema_kare(self, i: int) -> None:
        """Canlı şemanın i. karesi: girişten kutuya, kutuda bekleme, kutudan çıkışa."""
        t, g = self._tuval, self._sema_geo
        cikista = SEMA_YOL + SEMA_KUTU
        if i <= SEMA_YOL:
            t.move("jeton", (g["kx0"] - g["kare"] - g["gx"]) / SEMA_YOL, 0)
        elif i == SEMA_YOL + 1:  # bitler kutuda: S(x) uygulanıyor
            t.delete("jeton")
            t.itemconfigure("kutu", outline=self._r["vurgu"], width=4)
        elif i == cikista:
            t.itemconfigure("kutu", outline=self._r["mavi"], width=2)
            self._jeton_ciz(g["kx1"], g["y"])
        elif cikista < i <= cikista + SEMA_YOL:
            t.move("jeton", (g["cx"] - g["kx1"]) / SEMA_YOL, 0)
        elif i > cikista + SEMA_YOL:
            t.delete("jeton")
            t.itemconfigure("cikis", state=tk.NORMAL)
            return
        self._zamanla("sema", SEMA_KARE_MS, self._sema_kare, i + 1)

    def _sema_ciz(self) -> None:
        """Üstte seçili girişin bit düzeyinde yolunu, altta tüm x → S(x) eşlemesini çizer."""
        r = self._r
        t, sb, bilgi = self._tuval, self._son_sbox, self._son_bilgi
        self._durdur("sema")
        self._sema_geo = None
        t.delete("all")
        if sb is None:
            return
        n, m, tablo = len(sb.tablo), sb.m, sb.tablo
        try:
            x = int(self._secili_var.get()) % n
        except (tk.TclError, ValueError):
            x = 0
        self._secili_var.set(x)  # kutudaki sayı her zaman çizilen girişle aynı kalsın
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
        self._sema_geo = {"gx": gx, "cx": cx, "kx0": kx0, "kx1": kx1, "kare": kare, "x": x, "y": y,
                          "ys": [bit_y0 + i * (kare + ara) for i in range(m)]}
        t.create_text(gx + kare / 2, ky0 - 26, text="GİRİŞ  x", font=F_KALIN, fill=r["metin"])
        t.create_text(cx + kare / 2, ky0 - 26, text="ÇIKIŞ  S(x)", font=F_KALIN, fill=r["metin"])
        t.create_rectangle(kx0, ky0, kx1, ky1, fill=r["kart"], outline=r["mavi"], width=2,
                           tags=("kutu",))
        t.create_text(orta, (ky0 + ky1) / 2 - 14, text="S-KUTUSU", font=F_BAS, fill=r["mavi"])
        t.create_text(orta, (ky0 + ky1) / 2 + 12, width=240,
                      text=f"S(x) = {sb.ifade if len(sb.ifade) <= 50 else sb.ifade[:47] + '...'}",
                      font=F_KOD, fill=r["metin"])
        for i in range(m):
            bit = m - 1 - i
            yy = bit_y0 + i * (kare + ara)
            for sol, deger, etiket in ((gx, x, ()), (cx, y, ("cikis",))):
                bir = deger >> bit & 1
                t.create_rectangle(sol, yy, sol + kare, yy + kare, outline=r["mavi"],
                                   fill=r["mavi"] if bir else r["bg"], tags=etiket)
                t.create_text(sol + kare / 2, yy + kare / 2, text=str(bir), font=F_KALIN,
                              fill=r["beyaz"] if bir else r["mavi"], tags=etiket)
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
                      fill=r["metin"], tags=("cikis",))
        t.create_text(orta, alt + 28, font=F_DEG, fill=r["mavi"], tags=("cikis",),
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
                      width=3, arrow=tk.LAST, tags=("cikis",))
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

    # --- Sunum modu: dört adımı sırayla açar ve animasyonlarını oynatır -------------------------
    def _sunum_satiri_kur(self) -> None:
        """Sunum boyunca 'Hızlı Örnekler' satırının yerini alan anlatım ve düğmeler."""
        self._sunum_satir = tk.Frame(self._ust_kart)
        self._kaydet(self._sunum_satir, bg="kart")
        self._sunum_var = tk.StringVar(self._kok)
        for metin, komut in (("Bitir", self._sunum_bitir), ("Sonraki", self._sunum_ilerle)):
            ttk.Button(self._sunum_satir, text=metin, style="Ornek.TButton", command=komut).pack(
                side=tk.RIGHT, padx=(6, 0))
        self._duraklat_btn = ttk.Button(self._sunum_satir, text="Duraklat", width=9,
                                        style="Ornek.TButton", command=self._sunum_duraklat)
        self._duraklat_btn.pack(side=tk.RIGHT, padx=(6, 0))
        lbl = tk.Label(self._sunum_satir, textvariable=self._sunum_var, font=F_KALIN, anchor=tk.W)
        self._kaydet(lbl, bg="kart", fg="mavi")
        lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _sunum_adimlari(self) -> tuple[tuple[str, int, str, Callable, Callable], ...]:
        """(animasyon adı, sekme, anlatım, başlat, sonuca atla) beşlileri."""
        c, sb = self._son_cisim, self._son_sbox
        return (
            ("gf", 0, f"1/4  Cisim: {self._gf_durum['ad']} kuvvetleriyle GF(2^{c.m}) elemanları "
                      "üretiliyor", self._gf_anim_baslat, self._gf_anim_atla),
            ("sbox", 1, f"2/4  S-kutusu: her x için S(x) = {sb.ifade[:30]} hesaplanıyor",
             self._sbox_anim_baslat, self._sbox_anim_atla),
            ("ddt", 2, "3/4  DDT: seçili giriş farkı kaç kez seçili çıkış farkını veriyor?",
             lambda: self._aciklama_yaz("ddt", True), lambda: self._aciklama_yaz("ddt")),
            ("lat", 3, "4/4  LAT: maskelenmiş giriş ve çıkış kaç kez eşit oluyor?",
             lambda: self._aciklama_yaz("lat", True), lambda: self._aciklama_yaz("lat")),
        )

    def _sunum_baslat(self) -> None:
        self._guncelle()  # kutulara yazılıp henüz hesaplanmamış giriş varsa sunum onu kullanır
        if self._son_cisim is None:
            return
        self._ornek_satir.pack_forget()
        self._sunum_satir.pack(fill=tk.X, pady=(10, 0))
        self._sunum_no = -1
        self._sunum_ilerle()

    def _sunum_ilerle(self) -> None:
        """Süren adımı sonucuna atlatır, sıradaki sekmeyi açıp animasyonunu başlatır."""
        self._duraklat_ayarla(False)
        adimlar = self._sunum_adimlari()
        if self._sunum_no >= len(adimlar):
            return
        if self._sunum_no >= 0:
            adimlar[self._sunum_no][4]()
        self._sunum_no += 1
        if self._sunum_no == len(adimlar):
            self._durdur("sunum")
            a = self._son_analiz
            self._sunum_var.set(f"Sonuç: δ = {a.max_ddt},  maks |LAT| = {a.max_lat},  "
                                f"NLM = {a.dogrusalsizlik}")
            return
        _, sekme, anlatim, baslat, _ = adimlar[self._sunum_no]
        self._defter.select(sekme)
        self._sunum_var.set(anlatim)
        baslat()
        self._zamanla("sunum", 100, self._sunum_izle, 0)

    def _sunum_izle(self, bekleme: int) -> None:
        """Adımın animasyonu bitince kısa bir süre bekleyip sonrakine geçer."""
        if self._sunum_adimlari()[self._sunum_no][0] in self._isler:
            bekleme = 0
        elif bekleme >= SUNUM_BEKLE:
            self._sunum_ilerle()
            return
        self._zamanla("sunum", 100, self._sunum_izle, bekleme + 1)

    def _duraklat_ayarla(self, durum: bool) -> None:
        self._duraklatildi = durum
        self._duraklat_btn.configure(text="Devam" if durum else "Duraklat")

    def _sunum_duraklat(self) -> None:
        self._duraklat_ayarla(not self._duraklatildi)

    def _sunum_bitir(self) -> None:
        """Sunumu kapatır; yarım kalan adımı sonucuna getirip örnek düğmelerini geri koyar."""
        if self._sunum_no is None:
            return
        self._durdur("sunum")
        self._duraklat_ayarla(False)
        adimlar = self._sunum_adimlari()
        if self._sunum_no < len(adimlar):
            adimlar[self._sunum_no][4]()
        self._sunum_no = None
        self._sunum_satir.pack_forget()
        self._ornek_satir.pack(fill=tk.X, pady=(10, 0))

    def _guncelle(self) -> None:
        """Hesaplar ve gösterir; uzun hesapta düğmede 'Hesaplanıyor…' yazar."""
        self._sunum_bitir()
        self._hesap_btn.configure(text="Hesaplanıyor…")
        self._kok.configure(cursor="watch")
        self._kok.update_idletasks()
        try:
            self._hesapla_ve_goster()
        finally:
            self._hesap_btn.configure(text="Hesapla")
            self._kok.configure(cursor="")

    def _hesapla_ve_goster(self) -> None:
        try:
            cisim, elemanlar, sbox, analiz = self._hesapla(
                self._polinom_var.get(), self._ifade_var.get(), self._sira_var.get()
            )
        except ValueError as hata:
            mesaj = str(hata)
            self._uyari_var.set(mesaj if len(mesaj) <= 140 else mesaj[:137] + "...")
            if not self._uyari_serit.winfo_ismapped():
                self._uyari_serit.pack(fill=tk.X, pady=(0, 8), before=self._ust_kart)
            self._son_cisim = None
            self._gf_durum_kur()
            self._sbox_hex = []
            self._durdur("kart")
            for v in self._kart_vars:
                v.set("-")
            self._birebir_durum = "notr"
            self._birebir_kart_yenile()
            for agac in self._agaclar:
                _tablo_doldur(agac, [], [])
            self._son_sbox, self._son_analiz = None, None
            self._sema_ciz()
            self._sbox_ders_ciz()
            for tur in ("ddt", "lat"):
                self._matris_ui[tur]["secili"] = None
                self._isi_ciz(tur)
                self._ders_ciz(tur)
                self._aciklama_yaz(tur)
            return

        if self._uyari_serit.winfo_ismapped():
            self._uyari_serit.pack_forget()
        self._uyari_var.set("")
        self._son_cisim = cisim

        self._kart_vars[0].set(f"GF(2^{cisim.m}) • {cisim.boyut} eleman")
        self._kart_vars[1].set("Evet" if sbox.birebir else "Hayır")
        self._kart_vars[2].set(f"δ = {analiz.max_ddt}")
        enfazla = _nlm_ust_siniri(cisim.m)
        oran = f" (%{round(100 * analiz.dogrusalsizlik / enfazla)})" if enfazla > 0 else ""
        self._kart_vars[3].set(
            f"|LAT| = {analiz.max_lat} • NLM = {analiz.dogrusalsizlik}/{enfazla}{oran}"
        )
        self._birebir_durum = "basari" if sbox.birebir else "hata"
        self._birebir_kart_yenile()

        bilgi = {e.ondalik: e for e in elemanlar}
        self._gf_doldur(elemanlar)
        self._sbox_hex = [bilgi[v].hex for v in sbox.tablo]
        sbox_satir = [
            (x, bilgi[x].ikili, bilgi[x].hex, sx, bilgi[sx].ikili, bilgi[sx].hex)
            for x, sx in enumerate(sbox.tablo)
        ]
        _tablo_doldur(self._sbox_agac, SBOX_BASLIK, sbox_satir)

        n = len(analiz.ddt)
        self._son_sbox, self._son_bilgi = sbox, bilgi
        self._secim.configure(to=n - 1)
        self._sema_ciz()
        self._sbox_ders_ciz()
        self._son_analiz = analiz
        for tur in ("ddt", "lat"):
            u = self._matris_ui[tur]
            u["dolu"] = False
            if n > DERS_SINIR and u["gorunum"].get() == "ders":
                u["gorunum"].set("isi")  # büyük tablo slayt biçimine sığmaz
            self._gorunum_degisti(tur)
            u["secili"] = self._varsayilan_hucre(tur)
            self._isi_ciz(tur)
            self._ders_ciz(tur)
            self._aciklama_yaz(tur)
        self._gf_durum_kur()
        self._kartlari_say(analiz, enfazla, oran)

    def _kartlari_say(self, analiz: AnalizSonuc, enfazla: int, oran: str) -> None:
        """δ, |LAT| ve NLM değerlerini 0'dan sayarak yazar (son karede kesin değer)."""
        def kare(i: int) -> None:
            f = i / SAYMA_KARE
            self._kart_vars[2].set(f"δ = {round(analiz.max_ddt * f)}")
            self._kart_vars[3].set(
                f"|LAT| = {round(analiz.max_lat * f)} • NLM = "
                f"{round(analiz.dogrusalsizlik * f)}/{enfazla}{oran if i == SAYMA_KARE else ''}"
            )
            if i < SAYMA_KARE:
                self._zamanla("kart", 25, kare, i + 1)

        # Kesin değer hemen yazılır; olay döngüsü çalışınca kareler 0'dan tekrar sayar.
        kare(SAYMA_KARE)
        self._zamanla("kart", 1, kare, 0)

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
        # Ders notundaki yazım: α^7 = α^3 + α + 1. Bu yalnızca üreteç α = x iken doğrudur;
        # AES gibi üreteci x olmayan cisimlerde polinom x cinsinden bırakılır.
        x_uretec = self._son_cisim is not None and self._son_cisim.uretec == 2
        satirlar = [(e.ondalik, e.ikili, e.hex, e.kuvvet,
                     e.polinom.replace("x", "α") if x_uretec else e.polinom,
                     e.ters, e.polinom) for e in elemanlar]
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
