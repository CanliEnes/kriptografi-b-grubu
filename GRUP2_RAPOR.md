# Grup 2 Raporu: S-Kutusu Üretimi, DDT ve LAT

Kocaeli Üniversitesi, Kriptografi dersi, grup projesi (Problem 2 ve Problem 3).

## 1. Görev

| Problem | Görev | Dosya |
|---|---|---|
| P2 | Kullanıcının yazdığı haritalama fonksiyonuna göre S-kutusu oluşturmak | `src/sbox/generator.py` |
| P3 | Bu S-kutusunun DDT ve LAT tablolarını oluşturmak | `src/sbox/analysis.py` |
| Test | İki problemin kabul ve doğruluk testleri | `tests/test_sbox_analysis.py` |

Grup 2, Grup 1'in GF(2^m) cismini (`topla`, `carp`, `us`, `ters`) kullanır. GF aritmetiğini kendisi yeniden yazmaz. Hazır kütüphane ya da kopyalanmış tablo yoktur; yalnızca Python standart kütüphanesi (`re`, `typing`, `unittest`) kullanılır.

## 2. S-kutusu üretimi (P2)

Kullanıcının ifadesi bir kez ayrıştırılır, bir fonksiyona derlenir ve her x ∈ GF(2^m) için çalıştırılır: `S = [f(x) for x in cisim]`. `eval` kullanılmaz. İfadeyi okuyan ayrıştırıcıyı (özyinelemeli iniş) kendimiz yazdık.

| Yazım | Anlamı (hepsi GF(2^m) içinde) |
|---|---|
| `x`, `a` / `α` | Değişken, cismin üreteci |
| `11`, `0xB`, `0b1011` | Sabit (0 ≤ sabit < 2^m) |
| `+`, `-` | Toplama = XOR (karakteristik 2'de `-a = a`) |
| `*`, yan yana (`2x`, `3(x+1)`) | Çarpma (`cisim.carp`) |
| `/` | Bölme: `a / b = a · ters(b)` |
| `^`, `**` | Üs; negatif olabilir (`x^-1`) |
| `ters(...)`, `inv(...)` | Çarpımsal ters (`ters(0) = 0`, AES kuralı) |

Birebirlik kontrolü: S-kutusu ancak bütün çıktıları farklıysa birebirdir (permütasyondur). Birebir değilse şifre çözülemez.

## 3. DDT ve LAT (P3)

```
DDT[Δx][Δy] = #{ x : S(x) ⊕ S(x ⊕ Δx) = Δy }
LAT[a][b]   = #{ x : ⟨a,x⟩ = ⟨b,S(x)⟩ } − N/2        ⟨u,v⟩ = (u AND v)'nin paritesi
δ           = max DDT[Δx][Δy]      (Δx ≠ 0)
max|LAT|    = max |LAT[a][b]|      ((a,b) ≠ (0,0))
NL          = N/2 − max|LAT|       (doğrusalsızlık)
```

- **DDT:** İki döngüyle doğrudan sayılır, O(N²).
- **LAT:** Doğrudan sayım O(N³) işlem ister. Bunun yerine her b sütunu için hızlı Walsh-Hadamard dönüşümü kullanılır, toplam O(N² log N). Dönüşüm `W_b(a) = 2·LAT[a][b]` değerini verir. Parite değerleri bir kez tablolanır.

## 4. Doğrulanan sonuçlar

| S-kutusu | δ | max\|LAT\| | NL | Not |
|---|---|---|---|---|
| GF(2^4), x⁻¹ | 4 | 4 | 4 | Kabul değeri |
| GF(2^4), x (birim) | 16 | 8 | 0 | Tamamen doğrusal, en kötü durum |
| GF(2^4), x³ | 2 | 4 | 4 | Birebir değil (gcd(3,15) = 3) |
| Ders slaytı S-kutusu | 4 | 4 | 4 | DDT[8][15] = 4, LAT[7][12] = 0 |
| AES GF(2^8), x⁻¹ | 4 | 16 | 112 | ters(0x53) = 0xCA |
| Gerçek AES S-kutusu | 4 | 16 | 112 | S(0) = 0x63, S(1) = 0x7C, S(0x53) = 0xED |

Ders slaytındaki (5. hafta) S-kutusunun DDT ve LAT tabloları programın çıktısıyla hücre hücre karşılaştırıldı: iki tablodaki 512 değerin tamamı aynı.

Gerçek AES S-kutusu (ters alma ve afin dönüşüm), bilinen polinom gösterimi programa girilerek üretildi. 256 değerin tamamı FIPS-197'deki tanımdan hesaplanan tabloyla aynı çıktı:

```
0x05*x^254 + 0x09*x^253 + 0xF9*x^251 + 0x25*x^247 + 0xF4*x^239 + 0x01*x^223 + 0xB5*x^191 + 0x8F*x^127 + 0x63
```

## 5. Yenilemede düzeltilen hatalar

| # | Sorun (önce) | Şimdi |
|---|---|---|
| 1 | 400 kat iç içe parantez ya da `ters(ters(...))` programı `RecursionError` ile çökertiyordu; arayüz bu hatayı yakalamadığı için pencere de bozuluyordu. | İç içe en fazla 64 kat parantez kabul ediliyor. Fazlası anlaşılır bir hata mesajı veriyor. Yan yana yazılan yüzlerce parantez ise serbest. |
| 2 | `-2*x` çalışırken `2*-x` ve `x*-1` reddediliyordu. | İşaret çarpma ve bölmeden sonra da yazılabiliyor. |
| 3 | Bölme yoktu (`x / 2` geçersiz karakter hatası veriyordu). | `a / b = a · ters(b)` olarak eklendi. |
| 4 | Hata mesajındaki konum bir eksik gösteriliyordu (`x $ 2` için "konum 2"). | Doğru konum gösteriliyor ("konum 3"). |
| 5 | `x^2^3` ve `(x+1)2` için mesaj belirsizdi ("Beklenmeyen ifade parçası"). | Mesaj ne yapılacağını söylüyor ("(x^2)^3 gibi parantezle yazın", "sayı yalnızca terimin başında yazılabilir"). |
| 6 | Çok uzun hatalı ifadede hata mesajı ifadenin tamamını içeriyordu ve uyarı şeridi taşıyordu. | Mesajdaki ifade 60 karakterde kısaltılıyor. |
| 7 | `analiz_et([0])` hata vermeden yanlış bir LAT üretiyordu (N = 1'de N/2 tam sayı değil). | N ≥ 2 zorunlu. |
| 8 | `[True, False]` geçerli S-kutusu sayılıyordu; `None` gibi girdiler `ValueError` yerine `TypeError` veriyordu. | Hepsi açıklamalı `ValueError` veriyor. |
| 9 | Kopyalanan metinlerdeki `−`, `·`, `×`, `÷` işaretleri tanınmıyordu. | Bunlar da kabul ediliyor. |

## 6. Testler

`python -m unittest discover -s tests` komutuyla bütün proje testleri çalışır. 66 testin hepsi geçiyor; bunların 31'i Grup 2'ye ait. Grup 2 testleri neleri kapsıyor:

- **Kabul değerleri:** Proje yönergesindeki S-kutusu tabloları, slayt S-kutusu, AES değerleri.
- **Kaba kuvvetle karşılaştırma:** Hızlı Walsh-Hadamard ile hesaplanan LAT ve DDT, tanımdan tek tek sayılan değerlerle karşılaştırılıyor. Örnek olarak bilinen S-kutuları ve N = 2 ile 32 arasında rastgele S-kutuları kullanılıyor.
- **Rastgele ifadeler:** Dilbilgisine uygun 600 rastgele ifade, testteki bağımsız bir hesapla karşılaştırılıyor.
- **Matematiksel özellikler:** Her DDT satırının toplamı N, DDT değerleri çift, LAT için Parseval eşitliği (Σ_a LAT[a][b]² = N²/4).
- **Hatalı girdiler:** 30 hatalı ifade, iç içe binlerce parantez ve 12 geçersiz S-kutusu.

Testlerin hataları gerçekten yakaladığını da kontrol ettik: koda bilerek 7 farklı hata ekleyip her birinde testlerin başarısız olduğunu gördük. Ayrıca hesaplama kısmı 458.691 rastgele girdiyle denendi (28.339'u geçerli bir S-kutusu üretti); `ValueError` dışında hiçbir hata çıkmadı.

## 7. Arayüzde gösterim

Grup 2'nin ürettiği sonuçlar arayüzün şu sekmelerinde görünür:

| Sekme | Gösterilen |
|---|---|
| 2. S-Kutusu | S(x) tablosu; üretim adım adım canlandırılabilir |
| 3. DDT, 4. LAT | Tablolar, ısı haritası ve seçilen hücrenin hesabı |
| 5. S-Kutusu Şeması | Girişlerin çıkışlara eşlenmesi |
| 6. Sunum | Üretimden kriptanalize altı animasyonlu sahne; girilen polinom ve fonksiyonun gerçek sonuçlarını kullanır |

## 8. Çalıştırma

```
python app.py                              # Arayüz
python -m unittest discover -s tests -v    # Tüm testler
```
