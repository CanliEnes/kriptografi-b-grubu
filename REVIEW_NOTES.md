# Kod İnceleme Notları ve Edge Case Listesi

Bu dosya, 3 grubun `main` üzerinde birleşmesinin ardından yapılan entegrasyon incelemesinde yakalanan iyileştirme noktalarını ve test edilmesi gereken uç durumları (edge cases) özetler.

---

## 1. Tamamlanan Düzeltmeler

### Grup 1 — `src/gf2m/field.py`
- [x] `GF2m.carp` negatif `b` girdisinde sonsuz döngüye giriyordu; `topla`/`carp`/`us` metotlarında `m`-bit aralık maskesi eksikti (`4eedd45`).
- [x] İndirgenebilir polinomda mesaj ters anlam veriyordu (`"Polinom indirgenemez: ..."`). Artık `"Polinom indirgenebilir, indirgenemez olmalı: 'x^4 + 1'"` yazıyor; `AGENTS.md`'deki örnek de düzeltildi (`8fa8f55`, `b905d19`).
- [x] `"0b10011"` gösterimi ve `"x^4 + 0"` içindeki `0` terimi artık tanınıyor (`8fa8f55`).
- [x] `"x^1000000000"` gibi dev üsler belleği taşırmıyor, `ValueError` veriyor (`b905d19`).
- [x] S-kutusu ifadesindeki binlerce haneli üsler arayüzü saniyelerce donduruyordu; üs `2^m − 1` ile kısaltılıyor (`f72be28`).

### Grup 2 — `src/sbox/`
- [x] Derin iç içe parantez `RecursionError` vermiyor; en fazla 64 kat kabul ediliyor, fazlası `ValueError` (`84107ff`).
- [x] `2 * -x` ve `x / 2` çalışıyor (`84107ff`).
- [x] `analiz_et([0])` ve `analiz_et([True, False])` reddediliyor (`84107ff`).

### Grup 3 — `src/ui/`
- [x] Büyük derecede donma (`MAKS_M = 10` sınırı) ve hata sonrası eski sonuçların ekranda kalması giderildi (`cca87fd`).
- [x] Hesaplama sürerken bekleme imleci gösteriliyor; AES ısı haritası tek resim olarak çizildiği için hızlandı (`f72be28`).
- [x] S-kutusu üretim animasyonu, canlı şema ve animasyonlu `6. Sunum` sekmesi eklendi (`f72be28`, `76cd3ea`).

---

## 2. Açık Notlar

Aşağıdakilerin hiçbiri arayüzden girilen bir değerle yanlış sonuç üretmez.

1. **[Grup 1] `polinom_ayristir(True)`:** `bool` reddedilmeden geri dönüyor. Arayüz her zaman metin gönderir; `GF2m(True)` zaten `ValueError` verir.
2. **[Grup 1] `kontrol=False` ile `elemanlar("kuvvet")`:** İndirgenebilir polinomda üreteç olmadığı için (`uretec = 0`) anlamlı bir kuvvet listesi yoktur, sonuç `[0, 1, 0, 0, ...]` olur. Arayüz `kontrol=False` kullanmaz.
3. **[Grup 3] `Kopyala` düğmesi:** Kopyalama çalışıyor, ancak ekranda "Kopyalandı" bilgisi gösterilmiyor.
4. **[Süreç] Satır bütçeleri:** Dosyalar `AGENTS.md` Bölüm 6'daki yol gösterici hedefleri aşıyor.

**Bilinçli karar:** Doğrusal olmama ölçütü ders notlarında `NLM_S` diye geçtiği için arayüzde `NL` yerine `NLM` yazıyor.

---

## 3. Edge Case Kontrol Listesi

A, B ve C listeleri 20.12.2026'da güncel kodda çalıştırıldı. Geçersiz girdilerin hepsi açıklamalı `ValueError` verdi; tek istisna Bölüm 2'deki `polinom_ayristir(True)` notudur.

### A. Polinom ve $GF(2^m)$ (Grup 1)
- Boş metin (`""`, `"   "`), geçersiz karakter (`"y + 1"`, `"1*x^4 + x + 1"`), yarım yazım (`"x^"`, `"0x"`, `"0xZZ"`) → `ValueError`.
- Farklı gösterimler: `"0b10011"`, `"10011"`, `"0x13"`, `"X^4 + X + 1"`, `"x^4 + 0"`, `"x^1 + 1"`, `"x^0"` → kabul edilir.
- Tekrarlı terim sadeleştirmesi: `"x^4 + x^4 + x^3 + x + 1"` → `x^3 + x + 1`.
- Derece sınırları: `m = 0` (`"1"`), `m = 1` (`"x + 1"`), `m = 2` (`"x^2 + x + 1"`), `m = 8` (AES), `m > MAKS_M`, çok büyük üs (`"x^1000000"`). `m < 2` ve `m > 16` cisim kurulurken, `m > MAKS_M` arayüzde reddedilir.
- İndirgenebilir polinomlar: `x^4 + 1`, `x^3 + x^2 + x`, `x^4 + x^2 + 1` → `ValueError`.
- İndirgenemez ama **ilkel olmayan** polinomlar: `x^4 + x^3 + x^2 + x + 1` ($\alpha = 3$), AES `x^8 + x^4 + x^3 + x + 1` ($\alpha = 3$).
- Özel aritmetik durumları: `ters(0) == 0`, `us(0, 0) == 1`, `us(0, -1) == 0`, `us(a, 2^m - 1) == 1`, negatif ve `>= 2^m` argümanlar, `bool` girdisi.

### B. Haritalama ve S-Kutusu (Grup 2 — P2)
- Boş ifade (`""`, `"   "`), yarım ifade (`"x +"`, `"x^"`), dengesiz parantez (`"(x+1"`, `"x)"`), derin parantez (`"((...))"`, 64 kata kadar serbest) → `ValueError`.
- Cisim dışı sabit: $GF(2^4)$ için `"16"`, `"0x10"`, `"0b10000"` → `ValueError`.
- İşaret ve çarpım biçimleri: `"-x"`, `"2 * -x"`, `"2x^-1 + 1"`, `"x / 2"` → kabul edilir; `"(x+1)2"`, `"2 3"` → `ValueError`.
- Üs uç durumları: `x^0`, `x^-1`, `x^(-1)`, `x**-1`, `(x^2)^3`, `ters(x + 1)^2` → kabul edilir; `x^2^3` (belirsiz) ve `x^1.5` → `ValueError`.
- Birebir olmayan haritalamalar: sabit (`"5"`), `x^3` ($GF(2^4)$'te $\gcd(3, 15) = 3$), `x^0`.
- Doğrusal haritalama: `x^2` (Frobenius: birebir ama `max_ddt = N`, `dogrusalsizlik = 0`).

### C. DDT & LAT Kriptanalizi (Grup 2 — P3)
- Geçersiz S-kutusu: `[]`, `[0]`, 2'nin kuvveti olmayan uzunluk `[0, 1, 2]`, aralık dışı `[0, 4, 1, 2]`, negatif `[0, -1]`, `bool` `[True, False]` → `ValueError`.
- Sabit S-kutusu (`[5]*16`): `max_ddt = 16`, `max_lat = 8`, `dogrusalsizlik = 0`.
- Birim S-kutusu (`list(range(N))`): `max_ddt = N`, `max_lat = N/2`, `dogrusalsizlik = 0`.
- Birebir olmayan APN örneği (`x^3` üzerinde $GF(2^4)$): `max_ddt = 2`, `max_lat = 4`, `dogrusalsizlik = 4`.
- Büyük boyut performansı: AES `m = 8` (`N = 256`) → `max_ddt = 4`, `max_lat = 16`, `dogrusalsizlik = 112`.

### D. Arayüz ve Entegrasyon (Grup 3 — P4)
- Açılışta varsayılan örnek (`x^4 + x + 1`, `x^-1`) ile otomatik hesaplama.
- Hatalı polinom/ifade → kırmızı uyarı şeridi + eski sonuçların temizlenmesi → geçerli girişte şeridin kapanması.
- `Enter` ile hesaplama, hızlı örnek butonlarıyla art arda geçiş (`GF(2^4)` ↔ `AES GF(2^8)`).
- S-kutusu şema sekmesinde `Spinbox`'a boş/geçersiz değer yazılması, `n > SEMA_SINIR` (`AES`) görünümü, birebir olmayan S-kutusu çakışma vurgusu.
- Sunum sekmesi: en küçük ve en büyük cisim (`GF(2^2)`, `GF(2^10)`), birebir olmayan S-kutusu, koyu tema, en küçük pencere (1040×640), sunum sürerken sekme ve tema değiştirme.
