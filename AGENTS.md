# AGENTS.md — Ortak Proje Tarifi (Tek Kaynak)

Bu dosya projedeki **tüm ekip üyeleri ve yapay zekâ kodlama ajanları** için tek doğru kaynaktır.
Her grup kendi yapay zekâsına **önce bu dosyayı ve `src/contracts.py`'yi** okutur, sonra kendi görev kartını (Bölüm 9) verir.

Hedef: 3 grup ayrı ayrı çalışsa bile birleştirilen kod **tek elden çıkmış gibi** görünmeli. Yani adlandırma, stil, hata mesajı ve çıktı biçimi her yerde aynı olmalı; **hiçbir parça "sırıtmamalı"**.

---

## 0. Altın Kurallar (herkes, her satırda)

1. **Hazır kütüphane yok.** Yalnızca Python standart kütüphanesi kullanılır; izin verilenler: `abc`, `dataclasses`, `typing`, `re`, `tkinter` (`ttk`, `messagebox`), `unittest`.
   `numpy`, `sympy`, `galois`, `pyfinite`, `pycryptodome`, `cryptography`, `pandas`, `PyQt` vb. **yasak**. Bütün matematik (GF çarpma, ters, DDT, LAT) elle yazılır.
2. **Hazır tablo yok.** AES S-kutusu, ters tablosu, α-kuvvet tablosu gibi değerler koda **yapıştırılmaz**, hesaplanır. Sabit değer yalnızca testlerde beklenen sonuç olarak yazılır.
3. **Gereksiz satır yok.**
   - Ölü kod, yorum satırına alınmış eski kod, `print` ile hata ayıklama, kullanılmayan import/değişken bırakılmaz.
   - Aynı işi yapan ikinci bir yardımcı fonksiyon yazılmaz. Başka grubun kontratında olan bir işlem **yeniden yazılmaz, çağrılır** (ör. Grup 2 GF çarpmasını kendisi yazmaz, `cisim.carp()` çağırır).
   - Kontratta olmayan **public** fonksiyon/sınıf eklenmez. Gerekli yardımcılar `_` ile başlar ve dosya içinde kalır.
   - Okunabilirliği bozmadan en kısa doğru çözüm tercih edilir. Satır bütçeleri Bölüm 6'da.
4. **Kontrat sabittir.** `src/contracts.py` ve `app.py` grup branch'lerinde değiştirilmez. İmza değişikliği gerekiyorsa yöneticiyle konuşulur, `main`'e ayrı PR açılır.
5. **Herkes kendi dosyasında.** Bir grup yalnızca Bölüm 2'deki kendi dosyalarına dokunur.

---

## 1. Problemler

| # | Problem (ödev metni) | Grup |
|---|---|---|
| P1 | Girilen indirgenemez polinom altında **GF(2^m)** sonlu cisminin elemanlarını üretiniz. | **Grup 1** |
| P2 | Kullanıcının girdiği **haritalama fonksiyonuna göre S-kutusu** oluşturan fonksiyonu yazınız. | **Grup 2** |
| P3 | Bu S-kutusunun **LAT ve DDT** tablolarını oluşturacak fonksiyonu yazınız. | **Grup 2** |
| P4 | Tüm fonksiyonları **bir arayüz üzerinde** çalışacak şekilde tasarlayınız. | **Grup 3** |

Arayüzün tamamı tek grupta (Grup 3) kalır. Böylece görünüm tek elden çıkar ve sekmeler arasında stil farkı olmaz.

---

## 2. Dosya Sahipliği ve Branch'ler

| Grup | Branch | Sahip olduğu dosyalar | Uyguladığı kontrat |
|---|---|---|---|
| **Yönetici** | `main` | `AGENTS.md`, `README.md`, `src/contracts.py`, `app.py`, `tests/test_contracts.py` | Tüm soyutlamalar |
| **Grup 1** | `feat/grup1-gf2m` | `src/gf2m/field.py`, `tests/test_gf2m.py` | `SonluCisimBase` → `GF2m` |
| **Grup 2** | `feat/grup2-sbox-analiz` | `src/sbox/generator.py`, `src/sbox/analysis.py`, `tests/test_sbox_analysis.py` | `SKutusuUreticiBase` → `SKutusuUretici`, `KriptanalizBase` → `Kriptanaliz` |
| **Grup 3** | `feat/grup3-ui` | `src/ui/window.py`, `tests/test_ui.py` | `UygulamaArayuzuBase` → `UygulamaArayuzu` |

`__init__.py` dosyaları hazırdır, değiştirilmez. Yeni dosya açılmaz; her şey yukarıdaki dosyalara sığar.

```text
kriptografi/
├── app.py                 # [YÖNETİCİ] Parçaları birbirine bağlar (DI)
├── src/
│   ├── contracts.py       # [YÖNETİCİ] Ortak veri modelleri + soyut sınıflar
│   ├── gf2m/field.py      # [GRUP 1] GF2m, polinom_ayristir, polinom_metne_cevir, indirgenemez_mi
│   ├── sbox/generator.py  # [GRUP 2] SKutusuUretici
│   ├── sbox/analysis.py   # [GRUP 2] Kriptanaliz (DDT, LAT, özet)
│   ├── ui/window.py       # [GRUP 3] UygulamaArayuzu (Tkinter)
│   └── ui/sunum.py        # [GRUP 3] Sunum sekmesi: animasyonlu sahneler
└── tests/                 # Her grup kendi test dosyası
```

---

## 3. Veri Akışı

```text
Kullanıcı ──"x^4 + x + 1"──► GF2m (G1) ──cisim──► SKutusuUretici (G2) ──SBoxSonuc──► Kriptanaliz (G2) ──AnalizSonuc──► Arayüz (G3)
                                │                                                                                      ▲
                                └──────────────── eleman_tablosu() → list[GFElemanBilgi] ──────────────────────────────┘
```

- Gruplar birbirini **yalnızca `src.contracts` üzerinden** tanır.
  - Grup 2, `src.gf2m`'yi import **etmez**; kendisine verilen `cisim` nesnesini kullanır.
  - Grup 3, `src.gf2m` veya `src.sbox`'ı import **etmez**; `self.cisim_sinifi`, `self.sbox_uretici`, `self.analizci` üzerinden çalışır.
- Bütün elemanlar `int` (bit maskesi) olarak taşınır. Metne çevirme işini **yalnızca Grup 1** yapar (`GFElemanBilgi` alanları). Grup 3 bu metinleri olduğu gibi gösterir, kendi biçimlendiricisini yazmaz.

---

## 4. Ortak Sözlük (adlar her yerde aynı)

| Kavram | Kodda adı | Not |
|---|---|---|
| İndirgeme polinomu | `polinom` | `int` bit maskesi, ör. `0b10011` |
| Derece | `m` | `polinom.bit_length() - 1` |
| Eleman sayısı | `boyut` (yerel değişkende `n`) | `2 ** m` |
| Üreteç (α) | `uretec` | Bölüm 7.1'deki kurala göre seçilir |
| Polinom ilkel mi | `ilkel_mi` | α = x üreteç ise `True` |
| Cisim nesnesi | `cisim` | `SonluCisimBase` örneği |
| Haritalama ifadesi | `ifade` | ör. `"x^-1"` |
| S-kutusu listesi | `s_kutusu` | `list[int]`, uzunluk `n` |
| Giriş / çıkış farkı | `dx`, `dy` | DDT indisleri |
| Giriş / çıkış maskesi | `a`, `b` | LAT indisleri |
| Bit iç çarpımı ⟨a, x⟩ | `_parite(a & x)` | Grup 2'nin dosya içi yardımcısı |

---

## 5. Kod Stili (sırıtmaması için)

- **Adlandırma:** Türkçe kelimeler, **ASCII harflerle** (`dogrusalsizlik`, `uretec`, `ters`). Değişken ve fonksiyon adlarında `ı ş ğ ü ö ç` kullanılmaz. Sınıflar `PascalCase`, fonksiyon ve değişkenler `snake_case`, sabitler `BUYUK_HARF`.
- **Docstring ve yorumlar:** Türkçe, Türkçe karakterli, tek satır. Stub'lardaki mevcut docstring'ler korunur. Satır içi yorum yalnızca "neden" sorusunu cevaplar, "ne yapıyor"u değil.
- **Tip ipuçları:** `contracts.py` ile aynı yazım: `list[int]`, `str | int`, `int | None`.
- **Hata dili:** Hatalı girdi her zaman `ValueError` olarak fırlatılır. Mesaj Türkçe olur ve girdiyi tırnak içinde gösterir:
  `raise ValueError(f"Polinom indirgenebilir, indirgenemez olmalı: '{metin}'")`, `raise ValueError(f"Geçersiz ifade: '{ifade}'")`.
- **Ekrana yazma:** `src/` içinde `print` yok. Kullanıcıya gösterilen her şey arayüzden geçer.
- **Biçim:** 4 boşluk girinti, satır ≤ 100 karakter, dosya sonunda tek boş satır.

---

## 6. Satır Bütçesi (yol gösterici üst sınır, docstring hariç)

| Dosya | Hedef |
|---|---|
| `src/gf2m/field.py` | ≤ 130 satır |
| `src/sbox/generator.py` | ≤ 50 satır |
| `src/sbox/analysis.py` | ≤ 45 satır |
| `src/ui/window.py` | ≤ 220 satır |

Bütçe aşılıyorsa önce tekrar eden kod aranır, sonra yöneticiye danışılır.

---

## 7. Parça Parça Tarif

Her grubun işi **alt görevlere** bölünmüştür. Grup içinde kişi başına bir alt görev verilebilir. Alt görevler aynı dosyada olduğu için birleştirmeyi grubun bir kişisi yapar.

### 7.1 Grup 1 — P1: GF(2^m) (`src/gf2m/field.py`)

**1a · `polinom_ayristir(polinom) -> int`**
- `int` gelirse olduğu gibi döner.
- Metin: boşluklar silinir, küçük harfe çevrilir.
  - `0x` ile başlıyorsa hex okunur (`"0x13"` → `19`).
  - Yalnızca `0` ve `1`'den oluşuyorsa ikili okunur (`"10011"` → `19`).
  - Değilse `+` ile terimlere bölünür: `x^k` → `1 << k`, `x` → `2`, `1` → `1`. Terimler **XOR** ile birleşir, yani tekrar eden terim birbirini götürür.
- Bunların dışında kalan her şey `ValueError` fırlatır.

**1b · `polinom_metne_cevir(deger) -> str`**
- Büyük üsten küçüğe ve `" + "` ile birleştirilir.
- Terim biçimleri: `x^k` (k ≥ 2), `x`, `1`. Sıfır için `"0"` döner.
- Örnek: `0b1011` → `"x^3 + x + 1"`.

**1c · `indirgenemez_mi(polinom) -> bool`**
- Derece `m ≥ 1` olmalıdır.
- Derecesi `1 .. m // 2` olan **her** polinoma bölünüp bölünmediği dosya içi `_mod(a, b)` ile (XOR'lu uzun bölme) denenir. Hiçbirine bölünmüyorsa `True`.
- Örnek: `x^4 + x + 1` → `True`, `x^4 + 1` → `False`.

**1d · Aritmetik (`topla`, `carp`, `us`, `ters`)**
- `topla(a, b)` = `a ^ b`.
- `carp(a, b)`: kaydır ve topla. `b`'nin her 1 bitinde `a` sonuca XOR'lanır, `a` bir sola kaydırılır, `m`. bit taşarsa `polinom` ile XOR'lanır. Bu, AES'teki `xtime` mantığının aynısıdır.
- `us(taban, us)`: kare al ve çarp. Kurallar:
  - `us == 0` → `1`
  - negatif üs → `us(ters(taban), -us)`
  - `taban == 0` ve negatif üs → `0`
- `ters(a)` = `us(a, boyut - 2)` (Fermat). `ters(0) == 0` kendiliğinden sağlanır. Ayrı bir arama döngüsü yazılmaz.

**1e · `GF2m.__init__`, `elemanlar`, `eleman_tablosu`**
- `__init__` şu alanları doldurur: `polinom`, `m`, `boyut`, `uretec`, `ilkel_mi`. `kontrol=True` ve polinom indirgenemez değilse `ValueError` fırlatılır. Desteklenen aralık `2 ≤ m ≤ 16` (m = 1'de `x` cismin elemanı değildir).
- **Üreteç kuralı:**
  - `x` (yani `2`) elemanının mertebesi `boyut - 1` ise: `uretec = 2`, `ilkel_mi = True`.
  - Değilse: mertebesi `boyut - 1` olan **en küçük** eleman `uretec` olur, `ilkel_mi = False`.
  - `kontrol=False` ile indirgenebilir polinom verilirse cisim oluşmaz: `uretec = 0`, `ilkel_mi = False`. Hiçbir döngü sonsuza dönmemelidir.
- `elemanlar("polinom")` → `[0, 1, ..., boyut-1]`.
- `elemanlar("kuvvet")` → `[0, α^0, α^1, ..., α^(boyut-2)]`.
- `eleman_tablosu(sira)` her eleman için bir `GFElemanBilgi` döndürür:

| Alan | Biçim | 11 için örnek (`x^4 + x + 1`) |
|---|---|---|
| `ondalik` | `int` | `11` |
| `ikili` | `m` haneli, sıfır dolgulu | `"1011"` |
| `hex` | `"0x"` + büyük harf, `ceil(m/4)` hane | `"0xB"` (m=8'de `"0x0B"`) |
| `polinom` | 1b'nin çıktısı | `"x^3 + x + 1"` |
| `kuvvet_indeksi` | `k` (0 için `None`) | `7` |
| `kuvvet` | `"α^k"` (0 için `"-"`) | `"α^7"` |
| `ters` | `int` | `5` |

**Kabul değerleri (`tests/test_gf2m.py`'ye eklenecek):**
- `x^4 + x + 1` için α^0..α^14:
  `0001 0010 0100 1000 0011 0110 1100 1011 0101 1010 0111 1110 1111 1101 1001`
- m = 4'teki indirgenemez polinomlar yalnızca `10011`, `11001` ve `11111`'dir.
- `x^4 + x^3 + x^2 + x + 1` indirgenemezdir ama ilkel değildir: x'in mertebesi 5'tir. Bu yüzden `ilkel_mi = False`, `uretec = 3` olur.
- `x^3 + x + 1` altında tersler: `[0, 1, 5, 6, 7, 2, 3, 4]`.
- AES `x^8 + x^4 + x^3 + x + 1`: `carp(0x57, 0x83) == 0xC1`, `ters(0x53) == 0xCA`.

### 7.2 Grup 2 — P2: S-kutusu (`src/sbox/generator.py`)

**2a · İfade dilbilgisi** (`olustur` buna göre ayrıştırır, dosya içi `_terim_hesapla` ile)
```text
ifade    := terim ( "+" terim )*
terim    := [ sabit "*" ] taban  |  sabit
taban    := "x" [ "^" tamsayi ]  |  "ters(x)"
sabit    := ondalik | "0x" hex          (0 ≤ sabit < boyut)
tamsayi  := [ "-" ] rakam+
```
- Boşluklar yok sayılır, büyük/küçük harf fark etmez.
- Anlamlar:
  - `+` → `cisim.topla`
  - `*` → `cisim.carp`
  - `x^k` → `cisim.us(x, k)`
  - `ters(x)` ve `x^-1` → `cisim.ters(x)`
- Dilbilgisine uymayan ifade ya da `boyut` dışındaki bir sabit `ValueError` fırlatır.
- Ayrıştırma için `re` yeterlidir. Ayrı bir tokenizer veya sınıf yazılmaz.

**2b · `olustur(cisim, ifade) -> SBoxSonuc`**
- `tablo = [f(x) for x in cisim.elemanlar("polinom")]`
- `birebir = len(set(tablo)) == cisim.boyut`
- `m = cisim.m`, `ifade` kullanıcının yazdığı metin (boşluklar kırpılmış).

**Kabul değerleri (`x^4 + x + 1`):**

| İfade | S-kutusu | Birebir |
|---|---|---|
| `x^-1` | `0 1 9 14 13 11 7 6 15 2 12 5 10 4 3 8` | ✔ |
| `2*x^-1 + 1` | `1 3 0 14 8 4 15 13 12 5 10 11 6 9 7 2` | ✔ |
| `ters(x) + 3` | `3 2 10 13 14 8 4 5 12 1 15 6 9 7 0 11` | ✔ |
| `x^7` | `0 1 11 13 9 14 6 7 12 5 8 3 15 2 4 10` | ✔ |
| `x^3` | — | ✘ (gcd(3, 15) = 3) |

### 7.3 Grup 2 — P3: DDT ve LAT (`src/sbox/analysis.py`)

**2c · `ddt_olustur(s_kutusu)`**
- `n = len(s_kutusu)`. Her `dx` ve `x` için `ddt[dx][s[x] ^ s[x ^ dx]] += 1`.
- İki döngüden ibarettir, `O(n²)`.

**2d · `lat_olustur(s_kutusu)` ve `analiz_et`**
- `LAT[a][b] = #{x : ⟨a,x⟩ = ⟨b,S(x)⟩} − n/2` (sapma biçimi, `LAT[0][0] = n/2`).
- Hız için önce `_parite` tablosu bir kere hesaplanır (`int.bit_count() & 1`). Böylece m = 8'de de birkaç saniyede biter.
- `analiz_et` şunları döndürür:
  - `max_ddt` = `dx ≠ 0` satırlarının en büyüğü
  - `max_lat` = `(a, b) ≠ (0, 0)` için en büyük `|LAT|`
  - `dogrusalsizlik = n // 2 - max_lat`

**Kabul değerleri:**
- `x^-1` S-kutusu (yukarıda): `max_ddt = 4`, `max_lat = 4`, `dogrusalsizlik = 4`.
- `x^2` S-kutusu: `max_ddt = 16`, `dogrusalsizlik = 0`. Bu S-kutusu doğrusaldır, yorum için iyi bir örnektir.
- Ders slaytındaki S-kutusu `3 D A 2 1 7 B 5 C E F 6 9 8 0 4`: `DDT[8][15] = 4`, `LAT[7][12] = 0`, `max_ddt = 4`, `dogrusalsizlik = 4`.

### 7.4 Grup 3 — P4: Arayüz (`src/ui/window.py`)

Görünüm, Bölüm 9'daki **Pembe Tema UI Tasarım Rehberi**ne birebir uyar. Rehberdeki renkler ve yazı tipleri dosyanın başında **tek bir sabitler bloğunda** tanımlanır; kodun içine dağınık renk kodu yazılmaz.

**3a · Pencere iskeleti (rehberdeki 3 katman)**
- Pencere başlığı: `"Kriptografi Laboratuvarı — GF(2^m), S-Kutusu, DDT & LAT"`. Tema: `ttk.Style` ile `clam`.
- Katmanlar:
  1. **Üst kontrol kartı:** polinom ve haritalama girişleri, **Hesapla** (`Enter` ile de çalışır) ve hızlı örnek butonları.
  2. **Özet metrik çubuğu:** 4 mini kart.
  3. **4 sekmeli alan:** `1. GF(2^m)`, `2. S-Kutusu`, `3. DDT`, `4. LAT`.

**3b · Tek tablo yardımcısı**
- Bütün tablolar **tek bir** dosya içi `_tablo_doldur(agac, basliklar, satirlar)` fonksiyonuyla zebra satırlı `ttk.Treeview`'e basılır. Dört sekme için dört ayrı tablo kodu yazılmaz.
- Sekmelerin içeriği:
  - **GF:** `GFElemanBilgi` alanları sütun olur.
  - **S-kutusu:** `x → S(x)` tablosu.
  - **DDT/LAT:** satırlar `dx`/`a`, sütunlar `dy`/`b`.
- Metinler Grup 1'in `GFElemanBilgi` alanlarından olduğu gibi alınır, arayüzde yeniden biçimlendirilmez.

**3c · Akış ve hata yönetimi**
- **Hesapla** sırasıyla şunları çağırır:
  1. `self.cisim_sinifi(polinom)`
  2. `self.sbox_uretici.olustur(cisim, ifade)`
  3. `self.analizci.analiz_et(sbox.tablo)`
- Açılışta varsayılan örnek (`x^4 + x + 1`, `x^-1`) bu akışla otomatik hesaplanır.
- `ValueError` yakalanır, mesajı rehberdeki **ince kırmızı uyarı şeridinde** gösterilir. Başka bir hata türü yakalanmaz.
- S-kutusu birebir değilse analiz yine yapılır, `Birebir` kartında **Hayır** görünür.
- Metrik kartları `max_ddt`, `max_lat` ve `dogrusalsizlik` değerlerini gösterir.

**3d · Test ve entegrasyon**
- `tests/test_ui.py`'de `tests/test_contracts.py`'deki sahte sınıflar örnek alınır. Bu sayede arayüz, G1 ve G2 bitmeden denenebilir.
- Testte pencere açılmaz, yalnızca hesaplama metodu çağrılır. Bunun için arayüz hesaplama ile çizimi ayıran bir dosya içi metot (`_hesapla`) içerir.

---

## 8. Git, Birleştirme Sırası ve "Bitti" Tanımı

**Akış**
```bash
git checkout main && git pull
git checkout <grubun-branch'i>
# ... çalış ...
python -m unittest discover -s tests -v
git push -u origin <grubun-branch'i>   # sonra main'e Pull Request
```

- **Commit mesajı biçimi:** `feat(grup1): GF2m carp ve ters eklendi`, `test(grup2): DDT kabul testleri`, `fix(grup3): bos polinom hatasi`.
- **Birleştirme sırası:** Grup 1 → Grup 2 → Grup 3. Sonra gelen grup PR açmadan önce `main`'i kendi branch'ine çeker.
- **Bir PR "bitti" sayılmadan önce şunların hepsi tamam olmalı:**
  - [ ] Kendi test dosyasındaki `@unittest.skip` kaldırıldı ve Bölüm 7'deki kabul değerleri teste eklendi.
  - [ ] `python -m unittest discover -s tests -v` tamamen yeşil.
  - [ ] Yalnızca kendi dosyalarına dokunuldu (`git diff --stat main` ile kontrol edildi).
  - [ ] Standart kütüphane dışında import yok, `print` yok, ölü kod yok, satır bütçesi aşılmadı.
  - [ ] Adlar Bölüm 4'teki sözlükle aynı, hata mesajları Bölüm 5'teki kalıpta.

**Son entegrasyon (yönetici):** Her şey birleşince `python app.py` çalıştırılır. Şu demo yapılır:
1. `x^4 + x + 1` ve `x^-1` girilir, DDT/LAT sonuçları kabul değerleriyle karşılaştırılır.
2. `x^4 + 1` girilir, hata mesajının çıktığı görülür.
3. `x^8 + x^4 + x^3 + x + 1` ile 256'lık tablo denenir.

---

## 9. Yapay Zekâya Verilecek Görev Kartları

Her kart **aynen** kopyalanır. Kartın başındaki ortak paragraf, üç grubun yapay zekâsının aynı kurallarla yazmasını sağlar.

> **Ortak paragraf (her kartın başına):**
> Önce `AGENTS.md` ve `src/contracts.py` dosyalarını baştan sona oku. Bölüm 0'daki altın kurallar kesindir: yalnızca standart kütüphane kullan, hazır tablo yapıştırma, gereksiz satır/yardımcı/print/yorum ekleme, kontrat dışı public isim üretme, başka grubun işini yeniden yazma. Bölüm 4'teki adları ve Bölüm 5'teki stili birebir kullan. İşin sonunda `python -m unittest discover -s tests -v` çalıştır ve Bölüm 8'deki "bitti" listesini tek tek doğrula.

**Grup 1 kartı:** Ortak paragraf + "Yalnızca `src/gf2m/field.py` ve `tests/test_gf2m.py` üzerinde çalış. Bölüm 7.1'deki 1a–1e alt görevlerini sırayla uygula. Kabul değerlerini teste ekle ve `@unittest.skip` satırını kaldır."

**Grup 2 kartı:** Ortak paragraf + "Yalnızca `src/sbox/generator.py`, `src/sbox/analysis.py` ve `tests/test_sbox_analysis.py` üzerinde çalış. `src.gf2m`'yi import etme, cisim işlemlerini `cisim` nesnesi üzerinden çağır. Bölüm 7.2 ve 7.3'teki 2a–2d alt görevlerini uygula. Grup 1 birleşmeden önce `analysis.py` ile başla, çünkü bu dosya cisme bağlı değil. Kabul değerlerini teste ekle ve `@unittest.skip` satırını kaldır."

**Grup 3 kartı:** Ortak paragraf + "Yalnızca `src/ui/window.py` ve `tests/test_ui.py` üzerinde çalış. `src.gf2m` veya `src.sbox`'ı import etme. Bölüm 7.4'teki 3a–3d alt görevlerini ve Pembe Tema UI Tasarım Rehberi'ni uygula (`ttk.Style` `clam` teması). Bütün tabloları tek `_tablo_doldur` yardımcısıyla çiz. Grup 1 ve 2 birleşmeden önce sahte sınıflarla test et."

#### Grup 3 İçin Pembe Tema UI Tasarım Rehberi
- **Renk Paleti:**
  - Ana arka plan: `#FFF5F8` | Kart / üst panel yüzeyi: `#FFFFFF` | Kenarlık: `#F9CFE0`
  - Ana metin: `#3B0A2A` | İkincil / ipucu metni: `#8A5A75`
  - Birincil buton ve seçili sekme: `#DB2777` (hover `#BE185D`, yazı `#FFFFFF`)
  - Başarı: `#15803D` (zemin `#F0FDF4`) | Hata: `#B91C1C` (zemin `#FEE2E2`)
  - Isı haritası: artı değerler pembe, LAT'taki eksi değerler turkuaz `#0F766E` | En büyük değer: kırmızı `#B00020`
- **Yazı Tipleri:** Başlık ve kontroller `Segoe UI` (10–13 pt); tablo, ikili/hex ve DDT/LAT matrisleri `Consolas` (10 pt, sabit genişlik).
- **Ekran Düzeni (3 Sade Katman):**
  1. **Üst Kontrol Kartı:** İndirgenemez polinom girişi (`x^4 + x + 1`), haritalama fonksiyonu girişi (`x^-1`), sağda `Hesapla` butonu (`Enter` destekli) ve altta 3–4 hızlı örnek butonu.
  2. **Özet Metrik Çubuğu (4 Mini Beyaz Kart):** `Cisim & Boyut`, `Birebir (Evet/Hayır)`, `Max DDT (δ)`, `Max |LAT| & Doğrusalsızlık`.
  3. **4 Sekmeli Alan (`ttk.Notebook`):**
     - `1. GF(2^m)`: `Polinom Sırası / Kuvvet Sırası (α^k)` seçimi + zebra satırlı tablo (`Ondalık | Hex | İkili | Polinom | Kuvvet | α gösterimi | Ters`).
     - `2. S-Kutusu`: Üstte kopyalanabilir dizi kutusu, altta `x → S(x)` tablosu.
     - `3. DDT`: Üstte formül açıklaması + yatay/dikey kaydırmalı monospace matris.
     - `4. LAT`: Üstte formül açıklaması + yatay/dikey kaydırmalı monospace matris.
- **Davranış:** Açılışta varsayılan örnek (`x^4 + x + 1`, `x^-1`) otomatik hesaplı gelsin; hatalı girişlerde uygulama çökmeden üstte ince kırmızı uyarı şeridi gösterilsin.
