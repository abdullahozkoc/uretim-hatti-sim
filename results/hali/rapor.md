# Halı dokuma salonu: senaryo raporu

> Tezgâh bilgileri (marka, tarak, en, renk, tarak sayısı) ve personel düzeni fabrikadan gelir;
> devir, sıra sıklığı, kopuş, süre ve olasılıkların hepsi **VARSAYIM**dır. Sonuçlar yöntemi ve
> yönleri gösterir; sayılar iş etüdü ölçümleriyle güncellenince anlam kazanır.
> 20 replikasyon, 7 gün (+8 saat ısınma), ortak rastgele sayılar, %95 güven aralığı. Ana ölçüt m²/vardiya.

## Tezgâhlar

| Tezgâh   | Marka                  |   Tarak (10 cm) |   En (m) |   Renk |   Tarak sayısı | Kalite         |   Hav sırası (10 cm) | Örgü   | Devir (atkı/dk)    |   Ort. m²/saat (kesintisiz, çift yüz) |
|:---------|:-----------------------|----------------:|---------:|-------:|---------------:|:---------------|---------------------:|:-------|:-------------------|--------------------------------------:|
| T01      | Schönherr              |              42 |        5 |      8 |           2100 | T01-varsayılan |                   63 | 1/2V   | Üçgen(70, 85, 100) |                                  40.5 |
| T02      | Van De Wiele           |              42 |        4 |      7 |           1680 | T02-varsayılan |                   63 | 1/2V   | Üçgen(70, 85, 100) |                                  32.4 |
| T03      | Van De Wiele           |              42 |        4 |      7 |           1716 | T03-varsayılan |                   63 | 1/2V   | Üçgen(70, 85, 100) |                                  32.4 |
| T04      | Van De Wiele           |              42 |        4 |      7 |           1716 | T04-varsayılan |                   63 | 1/2V   | Üçgen(70, 85, 100) |                                  32.4 |
| T05      | Van De Wiele           |              42 |        4 |      7 |           1680 | T05-varsayılan |                   63 | 1/2V   | Üçgen(70, 85, 100) |                                  32.4 |
| T06      | Schönherr              |              50 |        4 |      6 |           2000 | T06-varsayılan |                   75 | 1/2V   | Üçgen(70, 85, 100) |                                  27.2 |
| T07      | Schönherr              |              50 |        4 |      8 |           2000 | T07-varsayılan |                   75 | 1/2V   | Üçgen(70, 85, 100) |                                  27.2 |
| T08      | Schönherr              |              50 |        4 |      8 |           2000 | T08-varsayılan |                   75 | 1/2V   | Üçgen(70, 85, 100) |                                  27.2 |
| T09      | Van De Wiele-Schönherr |              50 |        4 |      8 |           2000 | T09-varsayılan |                   75 | 1/2V   | Üçgen(70, 85, 100) |                                  27.2 |
| T10      | Van De Wiele           |              50 |        4 |      8 |           2020 | T10-varsayılan |                   75 | 1/2V   | Üçgen(70, 85, 100) |                                  27.2 |
| T11      | Schönherr              |              70 |        4 |      8 |           2800 | T11-varsayılan |                  105 | 1/3V   | Üçgen(70, 85, 100) |                                  13   |
| T12      | Van De Wiele           |              50 |        4 |      8 |           2000 | T12-varsayılan |                   75 | 1/2V   | Üçgen(70, 85, 100) |                                  27.2 |
| T13      | Van De Wiele           |              42 |        4 |      7 |           1680 | T13-varsayılan |                   63 | 1/2V   | Üçgen(70, 85, 100) |                                  32.4 |
| T14      | Van De Wiele           |              42 |        4 |      7 |           1680 | T14-varsayılan |                   63 | 1/2V   | Üçgen(70, 85, 100) |                                  32.4 |

![Tezgâh üretimi](tezgah_uretim.png)

## Senaryo karşılaştırması

| Senaryo   | Açıklama                                                           |   Personel | Salon m²/vardiya   | Tezgâh başına m²/vardiya   | Dokuma oranı   | Personel bekleme oranı   | Halfe doluluğu   | Ort. yorgunluk çarpanı   | Telci doluluğu   | m² / personel-saat   | Δ m²/vardiya      | Δ %   |
|:----------|:-------------------------------------------------------------------|-----------:|:-------------------|:---------------------------|:---------------|:-------------------------|:-----------------|:-------------------------|:-----------------|:---------------------|:------------------|:------|
| H0        | Temel: tezgâh başına 1 halfe + 1 telci, herkes aynı anda molada    |         28 | 2313 ± 12          | 165.2 ± 0.9                | 0.709 ± 0.004  | 0.077 ± 0.001            | 0.170 ± 0.002    | 1.025 ± 0.000            | 0.116 ± 0.001    | 10.3 ± 0.1           | -                 | -     |
| H1        | Ayrı ayrı mola, komşu aynı rol bakar                               |         28 | 2441 ± 12          | 174.4 ± 0.8                | 0.749 ± 0.004  | 0.026 ± 0.000            | 0.182 ± 0.002    | 1.028 ± 0.000            | 0.125 ± 0.001    | 10.9 ± 0.1           | +129 [+123, +134] | +5.6  |
| H2        | Ayrı ayrı mola, halfe ve telci birbirine bakar                     |         28 | 2448 ± 10          | 174.9 ± 0.7                | 0.751 ± 0.004  | 0.024 ± 0.000            | 0.172 ± 0.002    | 1.029 ± 0.000            | 0.132 ± 0.001    | 10.9 ± 0.0           | +136 [+130, +141] | +5.9  |
| H3        | Ayrı ayrı mola, yedek personel bakar (+2 kişi)                     |         30 | 2425 ± 12          | 173.2 ± 0.9                | 0.744 ± 0.004  | 0.029 ± 0.000            | 0.158 ± 0.001    | 1.042 ± 0.000            | 0.108 ± 0.001    | 10.1 ± 0.1           | +113 [+106, +120] | +4.9  |
| H4        | 1 telci / 2 tezgâh                                                 |         21 | 2282 ± 12          | 163.0 ± 0.9                | 0.700 ± 0.004  | 0.091 ± 0.001            | 0.168 ± 0.002    | 1.025 ± 0.000            | 0.237 ± 0.002    | 13.6 ± 0.1           | -31 [-38, -24]    | -1.3  |
| H5        | 1 halfe / 2 tezgâh                                                 |         21 | 2254 ± 13          | 161.0 ± 0.9                | 0.691 ± 0.004  | 0.102 ± 0.001            | 0.341 ± 0.003    | 1.025 ± 0.000            | 0.113 ± 0.001    | 13.4 ± 0.1           | -58 [-66, -51]    | -2.5  |
| H6        | 1 telci / 2 tezgâh + ayrı mola, birbirine bakar                    |         21 | 2366 ± 12          | 169.0 ± 0.9                | 0.727 ± 0.004  | 0.055 ± 0.001            | 0.171 ± 0.002    | 1.028 ± 0.000            | 0.256 ± 0.002    | 14.1 ± 0.1           | +54 [+46, +62]    | +2.3  |
| H7        | Renk ekibi 2'ye çıkar                                              |         28 | 2348 ± 7           | 167.7 ± 0.5                | 0.720 ± 0.002  | 0.078 ± 0.001            | 0.172 ± 0.001    | 1.025 ± 0.000            | 0.118 ± 0.001    | 10.5 ± 0.0           | +35 [+26, +44]    | +1.5  |
| H8        | SMED: renk değişimi %40 kısa                                       |         28 | 2381 ± 7           | 170.1 ± 0.5                | 0.730 ± 0.002  | 0.079 ± 0.001            | 0.172 ± 0.001    | 1.025 ± 0.000            | 0.119 ± 0.001    | 10.6 ± 0.0           | +69 [+59, +78]    | +3.0  |
| H9        | İplik kalitesi: kopuşlar %30 az                                    |         28 | 2430 ± 10          | 173.6 ± 0.7                | 0.745 ± 0.003  | 0.062 ± 0.001            | 0.171 ± 0.002    | 1.024 ± 0.000            | 0.098 ± 0.001    | 10.8 ± 0.0           | +118 [+110, +125] | +5.1  |
| H10       | Önleyici bakım: arıza aralığı ×1,5                                 |         28 | 2328 ± 11          | 166.3 ± 0.8                | 0.714 ± 0.004  | 0.078 ± 0.001            | 0.171 ± 0.002    | 1.025 ± 0.000            | 0.117 ± 0.001    | 10.4 ± 0.1           | +15 [+7, +23]     | +0.7  |
| H11       | Devir +%10 (saatteki kopuş hızla artar; atkı başına kopuş da +%10) |         28 | 2440 ± 11          | 174.3 ± 0.8                | 0.680 ± 0.003  | 0.086 ± 0.001            | 0.171 ± 0.002    | 1.025 ± 0.000            | 0.126 ± 0.001    | 10.9 ± 0.0           | +128 [+120, +135] | +5.5  |
| H12       | Telci, halfenin atkı kopuşu ve kontrolüne yardım eder              |         28 | 2341 ± 11          | 167.2 ± 0.8                | 0.718 ± 0.004  | 0.067 ± 0.001            | 0.148 ± 0.002    | 1.024 ± 0.000            | 0.141 ± 0.001    | 10.4 ± 0.1           | +28 [+22, +34]    | +1.2  |
| H13       | Yorgunluk yok (karşılaştırma için)                                 |         28 | 2324 ± 11          | 166.0 ± 0.8                | 0.713 ± 0.003  | 0.076 ± 0.001            | 0.167 ± 0.002    | 1.000 ± 0.000            | 0.114 ± 0.001    | 10.4 ± 0.0           | +12 [+7, +17]     | +0.5  |
| H14       | Yorgunluk iki kat (saatte %6)                                      |         28 | 2304 ± 11          | 164.6 ± 0.8                | 0.706 ± 0.004  | 0.078 ± 0.001            | 0.173 ± 0.002    | 1.049 ± 0.000            | 0.118 ± 0.001    | 10.3 ± 0.1           | -9 [-13, -5]      | -0.4  |
| H15       | 4 yeni halfe işe başlar (öğrenme eğrisi)                           |         28 | 2286 ± 10          | 163.3 ± 0.7                | 0.700 ± 0.003  | 0.079 ± 0.001            | 0.187 ± 0.002    | 1.025 ± 0.000            | 0.114 ± 0.001    | 10.2 ± 0.0           | -27 [-33, -20]    | -1.1  |

Δ sütunu H0'a göre eşleştirilmiş farktır; aralık sıfırı içeriyorsa "(anlamsız)".

![Tezgâh durumları](tezgah_durumlari.png)

![Halfe durumları](halfe_durumlari.png)

![Telci durumları](telci_durumlari.png)

## Kişi başına tezgâh sayısı (makine girişimi eğrisi)

Net katkı/vardiya = m²/vardiya × 60 TL − personel × 8 saat × 250 TL (ikisi de VARSAYIM).

### Telci

|   tezgah_kisi |   kisi_sayisi |   personel_sayisi |   m2_vardiya |   tezgah_verimi |   girisim |   telci_doluluk |   m2_personel_saat |   net_katki_vardiya |
|--------------:|--------------:|------------------:|-------------:|----------------:|----------:|----------------:|-------------------:|--------------------:|
|             1 |            14 |                28 |      2312.42 |           0.709 |     0.077 |           0.115 |             10.309 |             82745   |
|             2 |             7 |                21 |      2280.22 |           0.698 |     0.09  |           0.236 |             13.545 |             94813   |
|             3 |             5 |                19 |      2251.54 |           0.689 |     0.102 |           0.333 |             14.78  |             97092.2 |
|             4 |             4 |                18 |      2207.88 |           0.676 |     0.117 |           0.415 |             15.301 |             96472.6 |

![Telci atama eğrisi](atama_egrisi_telci.png)

### Halfe

|   tezgah_kisi |   kisi_sayisi |   personel_sayisi |   m2_vardiya |   tezgah_verimi |   girisim |   halfe_doluluk |   m2_personel_saat |   net_katki_vardiya |
|--------------:|--------------:|------------------:|-------------:|----------------:|----------:|----------------:|-------------------:|--------------------:|
|             1 |            14 |                28 |      2312.42 |           0.709 |     0.077 |           0.17  |             10.309 |             82745   |
|             2 |             7 |                21 |      2255.54 |           0.691 |     0.101 |           0.341 |             13.399 |             93332.5 |
|             3 |             5 |                19 |      2216.26 |           0.679 |     0.12  |           0.476 |             14.549 |             94975.9 |

![Halfe atama eğrisi](atama_egrisi_halfe.png)

## Yorgunluk

İş süresi, son moladan (ya da vardiya başından) bu yana geçen her saat için
%3 uzar, tavan %25; molada sıfırlanır (VARSAYIM).
Ölçmek için: zaman etüdü gözlemlerine vardiya saatini yazın; `zaman_etudu_analiz` saat başına eğimi verir.

![Yorgunluk](yorgunluk_egrisi.png)

## Öğrenme eğrisi (4 yeni halfe, 14 gün)

Yeni halfenin iş süresi Wright eğrisiyle (tekrar / 500)^log2(0.85)
çarpanı alır; 500. tekrardan sonra standart süreye iner (VARSAYIM).

|   gun |   H0 |   H15 |
|------:|-----:|------:|
|     1 | 2333 |  2280 |
|     2 | 2328 |  2281 |
|     3 | 2326 |  2277 |
|     4 | 2343 |  2319 |
|     5 | 2312 |  2298 |
|     6 | 2323 |  2300 |
|     7 | 2299 |  2307 |
|     8 | 2299 |  2245 |
|     9 | 2355 |  2324 |
|    10 | 2318 |  2307 |
|    11 | 2304 |  2314 |
|    12 | 2308 |  2307 |
|    13 | 2317 |  2295 |
|    14 | 2260 |  2301 |

![Öğrenme](ogrenme_egrisi.png)

## Bir vardiyanın zaman çizelgesi (H0, 2. gün ilk vardiya)

![Zaman çizelgesi](zaman_cizelgesi.png)

## Sanal iş örneklemesi: kaç gözlem turu yeter?

Her turda bütün tezgâhlar, halfeler ve telciler bir kez gözlenir
(98 gözlem/tur). Tablo, rastgele zamanlı turlarla tahmin edilen
oranların gerçek (simülasyondaki) orandan en çok kaç puan saptığını gösterir.

|   tur |   gozlem_tur_basina |   halfe_maks_hata |   telci_maks_hata |   tezgah_maks_hata |
|------:|--------------------:|------------------:|------------------:|-------------------:|
|    10 |                  98 |             0.088 |             0.082 |              0.051 |
|    25 |                  98 |             0.053 |             0.054 |              0.041 |
|    50 |                  98 |             0.045 |             0.044 |              0.029 |
|   100 |                  98 |             0.03  |             0.031 |              0.02  |
|   200 |                  98 |             0.02  |             0.022 |              0.012 |
|   400 |                  98 |             0.018 |             0.019 |              0.01  |

![Yakınsama](is_ornekleme_yakinsama.png)
