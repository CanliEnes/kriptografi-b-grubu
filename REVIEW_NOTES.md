# Kod İnceleme Notları ve Edge Case Listesi

Bu dosya, 3 grubun `main` üzerinde birleşmesinin ardından yapılan entegrasyon incelemesinde yakalanan iyileştirme noktalarını ve test edilmesi gereken uç durumları (edge cases) özetler.

---

## 1. Tamamlanan Düzeltmeler

- [x] **[Grup 1]** `GF2m.carp` negatif `b` girdisinde sonsuz döngüye girme ve `topla`/`carp`/`us` metotlarında `m`-bit aralık maskesi eksikliği giderildi (`src/gf2m/field.py`, `tests/test_gf2m.py`).
- [x] **[Grup 3]** Büyük derecede donma (`MAKS_M = 10` sınırı) ve hata sonrası eski sonuçların ekranda kalması sorunu `cca87fd` commit'i ile giderildi.

---

## 2. Açık İyileştirme Notları

### Yüksek Öncelikli
1. **[Grup 1 + `AGENTS.md`] Ters anlamlı hata mesajı (`src/gf2m/field.py:90`, `AGENTS.md:102`):**
   - İndirgenebilir polinom (`x^4 + 1`) girildiğinde `"Polinom indirgenemez: 'x^4 + 1'"` yazıyor; Türkçede tam tersi anlama geliyor.
   - **Öneri:** `"Polinom indirgenemez değil: '...'"` (veya `"Polinom indirgenebilir: '...'"`) olarak güncellenmeli (`tests/test_ui.py` mock mesajı dahil).
2. **[Grup 1] `polinom_ayristir` dev üs bellek taşması (`src/gf2m/field.py:40`):**
   - `"x^1000000000"` gibi bir girdide `1 << int(terim[2:])` derece kontrolüne gelmeden belleği taşırır.
   - **Öneri:** `us = int(terim[2:])` için üst sınır (ör. `us > 32` → `ValueError`) eklenmeli.
3. **[Grup 2 + Grup 3] Derin parantezde yakalanmayan `RecursionError` (`src/sbox/generator.py`, `src/ui/window.py:375`):**
   - `(((...x...)))` (~500+ iç içe parantez) `RecursionError` fırlatıyor; UI yalnızca `ValueError` yakaladığı için Tkinter callback'i çöküyor.
   - **Öneri:** `_Ayristirici` içinde parantez derinlik sınırı (ör. max 32 → `ValueError`) eklenmeli.

### Orta Öncelikli
4. **[Grup 1] `polinom_ayristir` eksik biçimler ve `bool` sızıntısı (`src/gf2m/field.py:18-43`):**
   - `"0b10011"` formatı reddediliyor (`0x` destekleniyor, `0b` eksik; Grup 2 `0b` destekliyor).
   - `"x^4 + 0"` içindeki `"0"` terimi tanınmıyor.
   - `polinom_ayristir(True)` Python'da `bool` bir `int` alt sınıfı olduğu için geçiyor (`isinstance(polinom, bool)` reddedilmeli).
5. **[Grup 1] `kontrol=False` ile `elemanlar("kuvvet")` çıktısı (`src/gf2m/field.py:105-109`):**
   - İndirgenebilir polinom + `kontrol=False` durumunda `uretec == 0` olduğundan `elemanlar("kuvvet")` 15 kez tekrarlayan `0` döndürüyor; `self.uretec == 0` iken `ValueError` fırlatılması daha sağlıklı.
6. **[Grup 2] Çarpma sonrası tekli işaret tutarsızlığı (`src/sbox/generator.py:152`):**
   - `-2 * x` çalışırken `2 * -x` `ValueError` veriyor (`_terim` içinde `self._carpan()` yerine `self._isaretli()` çağrılmalı).
7. **[Grup 2] `Kriptanaliz._dogrula` içinde `n == 1` ve `bool` açığı (`src/sbox/analysis.py:28-32`):**
   - `analiz_et([0])` geçiyor ancak `1 // 2 = 0` nedeniyle hatalı LAT üretiyor (`n < 2` reddedilmeli).
   - `[True, False]` geçiyor (`isinstance(y, bool)` reddedilmeli).

### Düşük Öncelikli (UX & Süreç)
8. **[Grup 3] UI ufak iyileştirmeler (`src/ui/window.py`):**
   - Kart metninde `"NLM"` yerine standart `"NL"` (veya `"Doğrusalsızlık"`) yazılması daha net olur.
   - `"Kopyala"` butonuna tıklandığında kısa `"Kopyalandı"` geri bildirimi eklenebilir.
   - `MAKS_M = 10` (1024×1024 `Treeview`) bazı makinelerde birkaç saniye gecikme yaratabilir; istenirse `MAKS_M = 8` veya hesaplama sırasında bekleme imleci (`watch`) eklenebilir.
9. **[Süreç] `AGENTS.md` satır bütçeleri:**
   - Mevcut dosya boyutları Bölüm 6 hedeflerini aşıyor; kodlar temiz ve okunabilir olduğu için hedefler gerçek yapıya göre güncellenebilir.

---

## 3. Edge Case Kontrol Listesi

### A. Polinom ve $GF(2^m)$ (Grup 1)
- Boş metin (`""`, `"   "`), geçersiz karakter (`"y + 1"`, `"1*x^4 + x + 1"`), yarım yazım (`"x^"`, `"0x"`, `"0xZZ"`).
- Farklı gösterimler: `"0b10011"`, `"10011"`, `"0x13"`, `"X^4 + X + 1"`, `"x^4 + 0"`, `"x^1 + 1"`, `"x^0"`.
- Tekrarlı terim sadeleştirmesi: `"x^4 + x^4 + x^3 + x + 1"` → `x^3 + x + 1`.
- Derece sınırları: `m = 0` (`"1"`), `m = 1` (`"x + 1"`), `m = 2` (`"x^2 + x + 1"`), `m = 8` (AES), `m > MAKS_M`, çok büyük üs (`"x^1000000"`).
- İndirgenebilir polinomlar: `x^4 + 1`, `x^3 + x^2 + x`, `x^4 + x^2 + 1`.
- İndirgenemez ama **ilkel olmayan** polinomlar: `x^4 + x^3 + x^2 + x + 1` ($\alpha = 3$), AES `x^8 + x^4 + x^3 + x + 1` ($\alpha = 3$).
- Özel aritmetik durumları: `ters(0) == 0`, `us(0, 0) == 1`, `us(0, -1) == 0`, `us(a, 2^m - 1) == 1`, negatif ve `>= 2^m` argümanlar, `bool` girdisi.

### B. Haritalama ve S-Kutusu (Grup 2 — P2)
- Boş ifade (`""`, `"   "`), yarım ifade (`"x +"`, `"x^"`), dengesiz parantez (`"(x+1"`, `"x)"`), derin parantez (`"((...))"`).
- Cisim dışı sabit: $GF(2^4)$ için `"16"`, `"0x10"`, `"0b10000"`.
- İşaret ve çarpım biçimleri: `"-x"`, `"2 * -x"`, `"2x^-1 + 1"`, `"(x+1)2"`, `"2 3"`, `"x / 2"`.
- Üs uç durumları: `x^0`, `x^-1`, `x^(-1)`, `x**-1`, `x^2^3`, `(x^2)^3`, `x^1.5`, `ters(x + 1)^2`.
- Birebir olmayan haritalamalar: sabit (`"5"`), `x^3` ($GF(2^4)$'te $\gcd(3, 15) = 3$), `x^0`.
- Doğrusal haritalama: `x^2` (Frobenius: birebir ama `max_ddt = N`, `dogrusalsizlik = 0`).

### C. DDT & LAT Kriptanalizi (Grup 2 — P3)
- Geçersiz S-kutusu: `[]`, `[0]`, 2'nin kuvveti olmayan uzunluk `[0, 1, 2]`, aralık dışı `[0, 4, 1, 2]`, negatif `[0, -1]`, `bool` `[True, False]`.
- Sabit S-kutusu (`[5]*16`): `max_ddt = 16`, `max_lat = 8`, `dogrusalsizlik = 0`.
- Birim S-kutusu (`list(range(N))`): `max_ddt = N`, `max_lat = N/2`, `dogrusalsizlik = 0`.
- Birebir olmayan APN örneği (`x^3` üzerinde $GF(2^4)$): `max_ddt = 2`, `max_lat = 4`, `dogrusalsizlik = 4`.
- Büyük boyut performansı: AES `m = 8` (`N = 256`) → `max_ddt = 4`, `max_lat = 16`, `dogrusalsizlik = 112`.

### D. Arayüz ve Entegrasyon (Grup 3 — P4)
- Açılışta varsayılan örnek (`x^4 + x + 1`, `x^-1`) ile otomatik hesaplama.
- Hatalı polinom/ifade → kırmızı uyarı şeridi + eski sonuçların temizlenmesi → geçerli girişte şeridin kapanması.
- `Enter` ile hesaplama, hızlı örnek butonlarıyla art arda geçiş (`GF(2^4)` ↔ `AES GF(2^8)`).
- S-kutusu şema sekmesinde `Spinbox`'a boş/geçersiz değer yazılması, `n > SEMA_SINIR` (`AES`) görünümü, birebir olmayan S-kutusu çakışma vurgusu.
