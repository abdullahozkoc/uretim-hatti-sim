# Halı dokuma salonu simülasyonu: tasarım

Bu modül, fabrikanın 14 yüz yüze halı tezgâhını, her tezgâhtaki halfeyi (dokuma ustası) ve telciyi (yardımcısı), renk
değişimi ekibini, teknisyenleri ve çözgü ekibini birlikte modeller. Amaç, iş etüdü ile
beslenen bir model üzerinde değişikliklerin **m²/vardiya**ya ve çalışma/dokuma durumlarına
etkisini önceden görmektir. Ölçüm ve kullanım adımları için ayrıntılı rehber: "Halı Dokuma
İş Etüdü Rehberi" (Claude Docs).

## Kaynak etiketleri

- `FABRİKA`: fabrikadan gelen sabit bilgi (tezgâh listesi, personel düzeni, renk ekibinin varlığı)
- `VARSAYIM`: henüz ölçülmedi (devir dağılımı, sıra sıklığı, kopuş, süreler, olasılıklar)
- `ÖLÇÜM: ...`: iş etüdünden geldi (`python -m src.hali.is_etudu analiz` yazar)

## Tezgâhlar

| Tezgâh | Marka | Tarak (10 cm) | En | Renk | Tarak sayısı |
|---|---|---|---|---|---|
| T01 | Schönherr | 42 | 5 m | 8 | 2100 |
| T02, T05, T13, T14 | Van De Wiele | 42 | 4 m | 7 | 1680 |
| T03, T04 | Van De Wiele | 42 | 4 m | 7 | 1716 |
| T06 | Schönherr | 50 | 4 m | 6 | 2000 |
| T07, T08 | Schönherr | 50 | 4 m | 8 | 2000 |
| T09 | Van De Wiele-Schönherr | 50 | 4 m | 8 | 2000 |
| T10 | Van De Wiele | 50 | 4 m | 8 | 2020 |
| T11 | Schönherr | 70 | 4 m | 8 | 2800 |
| T12 | Van De Wiele | 50 | 4 m | 8 | 2000 |

Model 14 tezgâhı (T01-T14) içerir.

### m² (KARMEN ile aynı formül)

Çift yüz m² = atkı ÷ atkı sıklığı (sıra / m) × tezgâh eni × örgü katsayısı.

- "Devir", KARMEN'deki atkı sayacının dakikadaki artışıdır (atkı/dk).
- Atkı sıklığı = 10 cm'deki hav sırası × 10 (fabrika hav sırasını sayar).
- Örgü katsayısı **kaliteye** bağlıdır, tezgâha değil: 1/2V = 1, 1+1/2V = 0,5, 1/3V = 1/3W = 2/3,
  2/3V = 2/3W = 4/3 (KARMEN Örgü tipleri tablosu). Fabrika ölçümü: 1+1/2V, sıklık 510, 27.312 atkı →
  iki halı toplam 26,76 m (testte doğrulanır).
- Her tezgâhın `kaliteler` listesi (Kalite, pay) vardır; her yeni topta paylara göre bir kalite
  seçilir. Kalitenin kendi devri (`Kalite.devir`) varsa tezgâhın devri yerine o kullanılır.

Varsayımlar (KARMEN kalite kartlarıyla değiştirilmeli): hav sırası tarak × 1,5 (10 cm'de), örgü 1/2V
(T11: 1/3V, KARMEN 6.18); devir Üçgen(70, 85, 100) atkı/dk, her yeni topta yeniden çekilir.

### Kopuşlar

KARMEN'in altı kopuş türü (DOK-K01 atkı, K02 jüt, K03 hav, K04 çözgü, K05 diğer, K06 gücü)
**100 bin atkı başına** tanımlanır (`kopus_100k`); bu yüzden devir artınca saatteki kopuş da artar.
Tezgâhın `kopus_100k` değeri genel değerin yerine geçer; yoksa genel değer × `kopus_carpani`.
Atkı, jüt ve diğer kopuşu halfenin, hav, çözgü ve gücü kopuşu telcinin işidir (VARSAYIM).
Müdahale süresi grup bazında (`atki_mudahale`, `cozgu_mudahale`) ya da koda özel (`kopus_mudahale`).

### Takvim, vardiyalar ve durdurmalar

- Ölçüm `baslangic` tarihinde başlar (bir vardiya başı); ısınma ondan öncedir.
  Vardiyalar A 08-16, B 16-24, C 00-08; C vardiyası önceki günün gecesine yazılır (KARMEN).
  Fabrika pazar günü de çalışır; takvimde tatil yoktur.
- `vardiya_ekipleri=True`: her vardiyanın ayrı halfe/telci ekibi (H01-A, TL01-B ...); kişi yalnız kendi
  vardiyasında çalışır. `devamsizlik_orani`: kişinin vardiyaya gelmeme olasılığı; işine aynı ekip ve
  roldeki komşusu bakar.
- `destek_hafta_sonu=False`: cumartesi-pazar teknisyen, renk ve çözgü ekibi yoktur; renk değişimini halfe
  yapar, arıza ve çözgü değişimi pazartesiyi bekler ("destek bekleme").
- `durdurmalar`: ileri tarihli tezgâh durdurmaları (tezgâh, başlangıç, bitiş, tür, açıklama). Türler:
  kapalı ve iş yok → `kapali` (planlanan süre dışı, KARMEN DOK-P04); planlı bakım, revizyon, çözgü/iplik
  bekliyor, diğer → `planli_durus`. Tezgâh dokurken durdurma hemen başlar; bir işi bekliyorsa iş bitince.
  `dokuma_planli` = dokuma ÷ (1 − kapalı).

## Personel ve işler

| İş | Rol (varsayım) | Tezgâhı durdurur mu |
|---|---|---|
| Atkı/jüt/diğer kopuşu, top indirme, desen ayarı, halı kontrolü/düzeltme | Halfe | Kontrol hariç evet |
| Çözgü/hav/gücü kopuşu, bobin/cağlık besleme | Telci | Kopuş evet; besleme `besleme_tolerans_dk` (20 dk) içinde yapılmazsa iplik biter, tezgâh durur |
| Renk değişimi | Ekip (%85), kalan halfe | Evet |
| Çözgü değişimi | Çözgü ekibi | Evet |
| Arıza | Teknisyen (2) | Evet |

Rol eşlemesi `is_rolleri` parametresindedir. `telci_yardim=True` iken telci, kendi
tezgâhındaki `yardim_isleri`ni (varsayılan atkı kopuşu ve kontrol) halfe meşgulse üstlenir.

## Mola

İki ayrı seçim:

| Parametre | Seçenekler |
|---|---|
| `mola_zamani` | `toplu`: herkes aynı anda çıkar · `ayri`: personel `mola_dalga_sayisi` dalga halinde ayrı ayrı çıkar |
| `mola_kapsama` | `yok`: kimse bakmaz · `komsu`: aynı roldeki komşu bakar · `capraz`: aynı tezgâhın halfesi ve telcisi birbirine bakar · `yedek`: `yedek_sayisi` kadar yüzer personel bakar |

Herkes aynı anda çıkarsa komşu ya da çapraz kapsama işe yaramaz (bakacak kişi de moladadır);
yalnızca yedek personel bakabilir.

## Yorgunluk ve öğrenme

- **Yorgunluk:** iş süresi × (1 + min(`yorgunluk_orani` × son moladan/vardiya başından beri saat,
  `yorgunluk_tavan`)); gece vardiyasına `yorgunluk_gece_ek` eklenir. Molada sıfırlanır.
  Varsayılan saatte %3, tavan %25 (VARSAYIM).
- **Öğrenme:** `deneyim` listesindeki kişiler (ad, başlangıç tekrar sayısı) için iş süresi ×
  max(1, (tekrar / `ogrenme_standart_tekrar`)^log2(`ogrenme_orani`)); tekrar iş türü başına sayılır.
  Varsayılan oran 0,85, standart süreye 500. tekrarda ulaşılır (VARSAYIM). Listede olmayan deneyimlidir.
- **Ölçüm:** zaman etüdü formuna `mola_sonrasi_dk` (gözlem anında son moladan beri geçen dakika) ve yeni
  personel için `tekrar` (o işi kaçıncı kez yaptığı) yazılır. `yorgunluk_analiz` saat başına artışı
  doğrusal regresyonla, `ogrenme_analiz` Wright eğrisini log-log regresyonla tahmin eder; analiz
  komutu bunları parametrelere `ÖLÇÜM` olarak yazar. Yorgunluk etkisi küçük ve eleman süreleri
  değişken olduğundan anlamlı bir eğim için yüzlerce gözlem gerekir.

## Senaryolar

H0 temel (herkes aynı anda mola) · H1 ayrı mola + komşu · H2 ayrı mola + halfe↔telci · H3 ayrı mola +
yedek · H4 1 telci/2 tezgâh · H5 1 halfe/2 tezgâh · H6 H4 + H2 · H7 2 renk ekibi · H8 renk değişimi
SMED −%40 · H9 kopuş −%30 · H10 MTBF ×1,5 · H11 devir +%10 (kopuş +%20) · H12 telci yardımı ·
H13 yorgunluk yok · H14 yorgunluk ×2 · H15 4 yeni halfe (öğrenme). Yeni senaryo için
`src/hali/senaryo.py` içindeki `SENARYOLAR` sözlüğüne bir satır eklenir.

## Formlar (`data/hali/is_etudu/`)

| Form | Modelde |
|---|---|
| `zaman_etudu.csv` | İş sürelerinin dağılımı (normal süre); `mola_sonrasi_dk` ve `tekrar` sütunlarıyla yorgunluk ve öğrenme |
| `is_ornekleme.csv` | Doğrulama: durum oranları (tur bazında güven aralığı) |
| `kopus_kayitlari.csv` | Kopuş sıklığı, müdahale süresi, bekleme |
| `ariza_kayitlari.csv` | MTBF, onarım süresi |
| `renk_degisimi_kayitlari.csv` | Renk değişimi süresi, ekip payı |
| `devir_kayitlari.csv` | Tezgâh başına devir dağılımı |
| `uretim_kayitlari.csv` | Doğrulama: m²/vardiya |

Örnek satırlar `ORNEK` etiketlidir ve analizde atlanır. `python -m src.hali.is_etudu ornek`
modelden sentetik bir saha veri seti üretir (`data/hali/ornek_saha/`), böylece analiz
zinciri gerçek veri gelmeden denenebilir.

Modele *normal süre* girer: mola ve kişisel ihtiyaç modelde ayrı olaylardır, standart süredeki
tolerans payı eklenirse kayıplar iki kez sayılır.
