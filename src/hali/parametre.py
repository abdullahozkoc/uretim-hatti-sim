"""Halı dokuma salonu parametreleri.

Bütün sayılar tek yerde durur ve her birinin bir `kaynak` etiketi vardır:
"VARSAYIM" (henüz ölçülmedi), "FABRİKA" (fabrikadan gelen sabit bilgi) ya da
"ÖLÇÜM: ..." (iş etüdünden geldi). Ölçüm geldikçe `src.hali.is_etudu`
fonksiyonları ya da JSON dosyası (`data/hali/parametreler.json`) ile değiştirilir.

Birimler: süreler dakika; kopuş sıklığı 100 bin atkı başına (KARMEN ile aynı), arıza
sıklığı dokuma saati başına; uzunluklar metre; tarak ve hav sırası sıklığı 10 cm başına.

m² KARMEN ile aynı formülle hesaplanır (çift yüz):
    m² = atkı ÷ atkı sıklığı (sıra / m) × tezgâh eni × örgü katsayısı
Örgü katsayısı kaliteye bağlıdır (1/2V = 1, 1+1/2V = 0,5, 1/3V = 2/3, 2/3V = 4/3).
Modeldeki "devir", KARMEN'deki atkı sayacının dakikadaki artışıdır (atkı/dk).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields, replace
from functools import cached_property
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

VARSAYIM = "VARSAYIM"
FABRIKA = "FABRİKA"
ROLLER = ("halfe", "telci")          # halfe: dokuma ustası · telci: yardımcısı
ROL_ETIKET = {"halfe": "Halfe (dokuma ustası)", "telci": "Telci (yardımcı)", "yedek": "Yedek"}


# --------------------------------------------------------------------- dağılım
@dataclass(frozen=True)
class Dagilim:
    """Rastgele süre/uzunluk/hız. tip: sabit | ucgen | ustel | normal | lognormal | ampirik.

    sabit: a=değer · ucgen: (a=min, b=en olası, c=maks) · ustel: a=ortalama
    normal / lognormal: a=ortalama, b=standart sapma · ampirik: veri listesinden çekiliş
    """
    tip: str
    a: float = 0.0
    b: float = 0.0
    c: float = 0.0
    veri: tuple = ()
    kaynak: str = VARSAYIM

    def ornek(self, rng: np.random.Generator) -> float:
        t = self.tip
        if t == "sabit":
            return self.a
        if t == "ucgen":
            return float(rng.triangular(self.a, self.b, self.c)) if self.c > self.a else self.a
        if t == "ustel":
            return float(rng.exponential(self.a))
        if t == "normal":
            return max(0.0, float(rng.normal(self.a, self.b)))
        if t == "lognormal":
            s2 = np.log(1 + (self.b / self.a) ** 2)
            return float(rng.lognormal(np.log(self.a) - s2 / 2, np.sqrt(s2)))
        if t == "ampirik":
            return float(self.veri[rng.integers(len(self.veri))])
        raise ValueError(f"Bilinmeyen dağılım tipi: {t}")

    @property
    def ortalama(self) -> float:
        if self.tip == "ucgen":
            return (self.a + self.b + self.c) / 3
        if self.tip == "ampirik":
            return float(np.mean(self.veri))
        return self.a

    def olcekle(self, k: float) -> "Dagilim":
        """Değeri k katına çıkarır (ör. SMED ile %40 kısalma: k=0.6)."""
        return replace(self, a=self.a * k, b=self.b * k, c=self.c * k, veri=tuple(v * k for v in self.veri))

    def __str__(self) -> str:
        if self.tip == "ucgen":
            return f"Üçgen({self.a:g}, {self.b:g}, {self.c:g})"
        if self.tip == "ustel":
            return f"Üstel(ort {self.a:g})"
        if self.tip in ("normal", "lognormal"):
            return f"{self.tip.capitalize()}({self.a:g}, ss {self.b:g})"
        if self.tip == "ampirik":
            return f"Ampirik(n={len(self.veri)}, ort {self.ortalama:.2f})"
        return f"Sabit({self.a:g})"


def ucgen(mn, md, mx, kaynak=VARSAYIM) -> Dagilim:
    return Dagilim("ucgen", mn, md, mx, kaynak=kaynak)


def ustel(ort, kaynak=VARSAYIM) -> Dagilim:
    return Dagilim("ustel", ort, kaynak=kaynak)


def sabit(x, kaynak=VARSAYIM) -> Dagilim:
    return Dagilim("sabit", x, kaynak=kaynak)


# --------------------------------------------------------------------- kalite
# KARMEN Kalite tanımları › Örgü tipleri varsayılanları (kullanıcı tablosu, 2026-11-24)
ORGU_KATSAYILARI = {"1/2V": 1.0, "1+1/2V": 0.5, "1/3V": 2 / 3, "1/3W": 2 / 3, "2/3V": 4 / 3, "2/3W": 4 / 3}


def m2_cift_yuz(atki: float, siklik_m: float, en_m: float, orgu_katsayisi: float = 1.0) -> float:
    """KARMEN'in çift yüz m² formülü: atkı ÷ sıklık (sıra / m) × en × örgü katsayısı."""
    return atki / siklik_m * en_m * orgu_katsayisi


@dataclass(frozen=True)
class Kalite:
    """Dokunan kalite: hav sırası sıklığı (10 cm'de; ×10 = KARMEN atkı sıklığı) ve örgü tipi.

    devir: bu kalitede tezgâhın devri (atkı/dk); None ise tezgâhın kendi devir dağılımı kullanılır.
    """
    ad: str
    siklik_10cm: float
    orgu: str = "1/2V"
    orgu_katsayisi: float = 1.0
    devir: Dagilim | None = None
    kaynak: str = VARSAYIM

    @property
    def siklik_m(self) -> float:
        return self.siklik_10cm * 10

    def m2_atki(self, en_m: float) -> float:
        """Bir atkının çift yüz m²'si."""
        return m2_cift_yuz(1.0, self.siklik_m, en_m, self.orgu_katsayisi)


def kalite(ad: str, siklik_10cm: float, orgu: str = "1/2V", katsayi: float | None = None,
           kaynak: str = VARSAYIM, devir: Dagilim | None = None) -> Kalite:
    """Örgü tipinden katsayıyı bulan kısa yol (tabloda yoksa katsayi verilmelidir)."""
    k = ORGU_KATSAYILARI.get(orgu) if katsayi is None else katsayi
    if k is None:
        raise ValueError(f"Bilinmeyen örgü tipi: {orgu} (katsayi verin)")
    return Kalite(ad, float(siklik_10cm), orgu, float(k), devir, kaynak)


# ---------------------------------------------------------------------- kopuş
# KARMEN duruş kodları DOK-K01..K06 -> (ad, modeldeki iş grubu). İş grubu işin rolünü ve müdahale
# süresini belirler: atki_kopusu halfede, cozgu_kopusu telcide (VARSAYIM, `is_rolleri` ile değişir).
KOPUS_TURLERI = {
    "K01": ("Atkı", "atki_kopusu"), "K02": ("Jüt", "atki_kopusu"), "K03": ("Hav", "cozgu_kopusu"),
    "K04": ("Çözgü", "cozgu_kopusu"), "K05": ("Diğer", "atki_kopusu"), "K06": ("Gücü", "cozgu_kopusu"),
}
# 100 bin atkı başına kopuş (VARSAYIM; 85 atkı/dk'da eski 1,5 atkı + 2,0 çözgü/hav kopuşu / saat'e denk)
VARSAYILAN_KOPUS_100K = (("K01", 22.0), ("K02", 4.0), ("K03", 20.0), ("K04", 15.0), ("K05", 3.4), ("K06", 4.2))


# ------------------------------------------------------------- tezgâh durdurma
# Tür -> (etiket, tezgâh durumu). "kapali" süresi planlanan çalışma süresinin dışındadır (KARMEN DOK-P04),
# "planli_durus" planlı duruştur (KARMEN DOK-P03 gibi).
DURDURMA_TURLERI = {
    "kapali": ("Kapalı", "kapali"), "is_yok": ("İş / program yok", "kapali"),
    "bakim": ("Planlı bakım", "planli_durus"), "revizyon": ("Revizyon / büyük bakım", "planli_durus"),
    "cozgu_bekleme": ("Çözgü / iplik bekliyor", "planli_durus"), "diger": ("Diğer planlı durdurma", "planli_durus"),
}
TARIH_BICIMI = "%Y-%m-%d %H:%M"


def tarih_oku(x) -> datetime:
    if isinstance(x, datetime):
        return x
    x = str(x).strip()
    for b in (TARIH_BICIMI, "%Y-%m-%d"):
        try:
            return datetime.strptime(x, b)
        except ValueError:
            pass
    raise ValueError(f"Tarih biçimi YYYY-AA-GG SS:DD olmalı: {x}")


@dataclass(frozen=True)
class Durdurma:
    """İleri tarihli tezgâh durdurması: [bas, bit) aralığında tezgâh dokumaz."""
    tezgah: str
    bas: str                 # "YYYY-AA-GG SS:DD"
    bit: str
    tur: str = "kapali"
    aciklama: str = ""

    def __post_init__(self):
        if self.tur not in DURDURMA_TURLERI:
            raise ValueError(f"Durdurma türü: {', '.join(DURDURMA_TURLERI)}")
        if tarih_oku(self.bit) <= tarih_oku(self.bas):
            raise ValueError(f"{self.tezgah}: durdurmanın bitişi başlangıçtan sonra olmalı")

    @property
    def durum(self) -> str:
        return DURDURMA_TURLERI[self.tur][1]


# --------------------------------------------------------------------- tezgâh
@dataclass(frozen=True)
class Tezgah:
    """Bir tezgâhın sabit bilgileri, dokuduğu kaliteler ve devri.

    tarak: 10 cm'deki tarak (çözgü) sıklığı · kaliteler: (Kalite, pay) çiftleri; her yeni topta
    paylara göre bir kalite seçilir · devir: atkı/dk dağılımı (kalitenin kendi devri yoksa)
    kopus_100k: (KARMEN kopuş kodu, 100 bin atkıda kopuş) — verilen kodlarda genel değerin yerine geçer;
    verilmeyen kodlarda genel değer × kopus_carpani kullanılır.
    """
    ad: str
    marka: str
    tarak: int
    en_m: float
    renk: int
    tarak_sayisi: int
    kaliteler: tuple[tuple[Kalite, float], ...] = ()
    devir: Dagilim = field(default_factory=lambda: ucgen(70, 85, 100))
    kopus_carpani: float = 1.0
    kopus_100k: tuple[tuple[str, float], ...] = ()
    kaynak: str = FABRIKA          # marka, tarak, en, renk, tarak sayısı

    @property
    def ana_kalite(self) -> Kalite:
        if not self.kaliteler:
            raise ValueError(f"{self.ad}: kalite tanımlı değil")
        return max(self.kaliteler, key=lambda kp: kp[1])[0]

    def kalite_sec(self, rng: np.random.Generator) -> Kalite:
        if len(self.kaliteler) == 1:
            return self.kaliteler[0][0]
        pay = np.array([p for _, p in self.kaliteler], float)
        return self.kaliteler[int(rng.choice(len(pay), p=pay / pay.sum()))][0]

    def m2_dk(self, devir: float, k: Kalite) -> float:
        """Dakikada çift yüz m² (KARMEN formülü)."""
        return devir * k.m2_atki(self.en_m)

    def hiz_m_dk(self, devir: float, k: Kalite) -> float:
        """Dakikada dokunan halı boyu (her iki yüzde aynı boy): m² ÷ (en × 2)."""
        return self.m2_dk(devir, k) / (self.en_m * 2)


# (ad, marka, tarak/10 cm, en m, renk, tarak sayısı) — fabrikadan, 2026-11-18
_FABRIKA_TEZGAHLARI = (
    ("T01", "Schönherr", 42, 5, 8, 2100),
    ("T02", "Van De Wiele", 42, 4, 7, 1680),
    ("T03", "Van De Wiele", 42, 4, 7, 1716),
    ("T04", "Van De Wiele", 42, 4, 7, 1716),
    ("T05", "Van De Wiele", 42, 4, 7, 1680),
    ("T06", "Schönherr", 50, 4, 6, 2000),
    ("T07", "Schönherr", 50, 4, 8, 2000),
    ("T08", "Schönherr", 50, 4, 8, 2000),
    ("T09", "Van De Wiele-Schönherr", 50, 4, 8, 2000),
    ("T10", "Van De Wiele", 50, 4, 8, 2020),
    ("T11", "Schönherr", 70, 4, 8, 2800),
    ("T12", "Van De Wiele", 50, 4, 8, 2000),
    ("T13", "Van De Wiele", 42, 4, 7, 1680),
    ("T14", "Van De Wiele", 42, 4, 7, 1680),
)


# Tezgah 11'in kalitesi 1/3V örgüyle dokunur (KARMEN 6.18, kullanıcı 2026-11-24)
_FABRIKA_ORGU = {"T11": "1/3V"}


def fabrika_tezgahlari() -> tuple[Tezgah, ...]:
    """Fabrikanın 14 tezgâhı (T01-T14). Kalite VARSAYIM: hav sırası tarak × 1,5 (10 cm'de), örgü 1/2V
    (T11: 1/3V). Gerçek değerler KARMEN kalite kartlarından gelmelidir.

    Çok renkli ve sık tezgâhlarda kopuş biraz daha sık varsayılır (VARSAYIM).
    """
    return tuple(
        Tezgah(ad, marka, tarak, float(en), renk, ts,
               kaliteler=((kalite(f"{ad}-varsayılan", round(tarak * 1.5), _FABRIKA_ORGU.get(ad, "1/2V")), 1.0),),
               kopus_carpani=round(1.0 + 0.05 * (renk - 7) + 0.004 * (tarak - 42), 3))
        for ad, marka, tarak, en, renk, ts in _FABRIKA_TEZGAHLARI)


def tezgah_uret(n: int, sablon: Tezgah | None = None) -> tuple[Tezgah, ...]:
    """Panel ve testler için n adet aynı tezgâh (şablon varsayılan: T02 tipi)."""
    s = sablon or fabrika_tezgahlari()[1]
    return tuple(replace(s, ad=f"T{i + 1:02d}") for i in range(n))


# Hangi iş hangi rolün? (sahada farklıysa değiştirin)
VARSAYILAN_ROLLER = (("atki_kopusu", "halfe"), ("top_indirme", "halfe"), ("ayar", "halfe"),
                     ("renk_degisimi", "halfe"), ("kontrol", "halfe"), ("cozgu_kopusu", "telci"),
                     ("besleme", "telci"))
VARDIYA_HARFLERI = "ABC"          # A 08-16, B 16-24, C 00-08 (KARMEN)


# ------------------------------------------------------------------- parametre
@dataclass(frozen=True)
class HaliParam:
    # Salon
    tezgahlar: tuple[Tezgah, ...] = field(default_factory=fabrika_tezgahlari)

    # Personel: her tezgâhta bir halfe ve bir telci (fabrika bilgisi)
    halfe_basina_tezgah: int = 1
    telci_basina_tezgah: int = 1
    vardiya_ekipleri: bool = True            # A, B, C vardiyalarının ayrı ekipleri (False: aynı kişiler 24 saat)
    devamsizlik_orani: float = 0.0           # bir kişinin bir vardiyaya gelmeme olasılığı; işine komşusu bakar
    is_rolleri: tuple[tuple[str, str], ...] = VARSAYILAN_ROLLER

    # Siparişler ve değişimler
    top_uzunlugu: Dagilim = field(default_factory=lambda: ucgen(20, 30, 40))   # m
    renk_degisim_olasiligi: float = 0.30     # yeni topta renk/ürün değişimi gerekme olasılığı
    desen_degisim_olasiligi: float = 0.40    # renk değişmeden desen değişimi (kısa ayar)
    renk_ekibi: int = 1                      # renk değişimi ekibi sayısı
    renk_ekip_payi: float = 0.85             # renk değişimlerinin ekipçe yapılan payı ("büyük oranda")
    renk_degisim: Dagilim = field(default_factory=lambda: ucgen(60, 90, 150))
    ayar: Dagilim = field(default_factory=lambda: ucgen(10, 20, 40))           # desen değişimi / ayar

    # Kopuşlar: 100 bin atkı başına, KARMEN kodlarıyla (tezgâhın kopuş çarpanı ya da kendi değeriyle)
    kopus_100k: tuple[tuple[str, float], ...] = VARSAYILAN_KOPUS_100K
    atki_mudahale: Dagilim = field(default_factory=lambda: ucgen(0.5, 1.0, 2.0))     # atkı grubu (halfe)
    cozgu_mudahale: Dagilim = field(default_factory=lambda: ucgen(1.0, 2.5, 5.0))    # çözgü grubu (telci)
    kopus_mudahale: tuple[tuple[str, Dagilim], ...] = ()     # koda özel müdahale süresi (KARMEN Kopuş süreleri)

    # Diğer personel işleri
    top_indirme: Dagilim = field(default_factory=lambda: ucgen(6, 10, 15))
    besleme_aralik: Dagilim = field(default_factory=lambda: ustel(45))         # dokuma dk; tezgâhı durdurmaz
    besleme_sure: Dagilim = field(default_factory=lambda: ucgen(2, 3, 5))
    besleme_tolerans_dk: float = 20.0        # besleme bu kadar gecikirse iplik biter, tezgâh durur (inf: durmaz)
    kontrol_aralik: Dagilim = field(default_factory=lambda: ustel(30))         # halı yüzü kontrolü / hata düzeltme
    kontrol_sure: Dagilim = field(default_factory=lambda: ucgen(2, 4, 8))      # tezgâhı durdurmaz
    yurume_tezgah_arasi: float = 0.15        # dk / tezgâh aralığı
    yurume_sabit: float = 0.10
    secim_kurali: str = "oncelikli"          # fifo | en_yakin | oncelikli (duran tezgâh önce)

    # Arıza ve bakım
    ariza_mtbf_saat: float = 40.0
    ariza_onarim: Dagilim = field(default_factory=lambda: ucgen(20, 45, 120))
    teknisyen_sayisi: int = 2
    destek_hafta_sonu: bool = True           # False: cumartesi-pazar teknisyen, renk ve çözgü ekibi yok

    # Çözgü
    cozgu_uzunlugu_m: float = 600.0
    cozgu_degisim: Dagilim = field(default_factory=lambda: ucgen(120, 180, 300))
    cozgu_ekibi: int = 1

    # Vardiya, mola, kişisel ihtiyaç
    vardiya_dk: float = 480.0
    molalar: tuple[tuple[float, float], ...] = ((120, 15), (240, 30), (360, 15))
    mola_zamani: str = "toplu"               # toplu: herkes aynı anda · ayri: ayrı ayrı (sırayla)
    mola_kapsama: str = "yok"                # molada kim bakar: yok | komsu | capraz | yedek
    yedek_sayisi: int = 2                    # kapsama "yedek" iken yüzer personel sayısı
    mola_dalga_sayisi: int = 4               # ayrı ayrı molada personel kaç dalgada çıkar

    # Telci halfeye yardım eder mi? (telci boştayken kendi tezgâhının bu işlerini de alır)
    telci_yardim: bool = False
    yardim_isleri: tuple[str, ...] = ("atki_kopusu", "kontrol")

    # Yorgunluk: iş süresi çarpanı = 1 + oran × (son moladan / vardiya başından beri geçen saat), tavanla sınırlı
    yorgunluk_orani: float = 0.03            # saat başına %3 yavaşlama (VARSAYIM)
    yorgunluk_tavan: float = 0.25
    yorgunluk_gece_ek: float = 0.0           # gece vardiyasında (3. vardiya) ek çarpan, ör. 0.05

    # Öğrenme eğrisi (Wright): n'inci tekrarın süresi ∝ n^b, b = log2(öğrenme oranı).
    # Ölçülen (standart) süreler deneyimli personeli temsil eder: standart_tekrar'dan sonra çarpan 1.
    ogrenme_orani: float = 0.85
    ogrenme_standart_tekrar: int = 500
    deneyim: tuple[tuple[str, int], ...] = ()   # (personel, başlangıç tekrar sayısı); listede yoksa deneyimli
    kisisel_aralik: Dagilim = field(default_factory=lambda: ustel(120))
    kisisel_sure: Dagilim = field(default_factory=lambda: ucgen(3, 5, 10))

    # Koşu ve takvim: ölçüm `baslangic`ta başlar (bir vardiya başı olmalı); ısınma ondan öncedir.
    sure_gun: float = 7.0
    isinma_dk: float = 480.0
    baslangic: str = "2026-01-05 08:00"      # pazartesi, A vardiyası
    durdurmalar: tuple[Durdurma, ...] = ()   # ileri tarihli tezgâh durdurmaları
    # geçmiş dönemi yeniden oynatırken hangi tezgahta hangi andan itibaren hangi kalite dokundu:
    # ((tezgah, "YYYY-AA-GG SS:DD", kalite adı), ...). Boşsa kalite tezgahın kalite paylarından rastgele seçilir.
    kalite_plani: tuple[tuple[str, str, str], ...] = ()

    kaynaklar: tuple[tuple[str, str], ...] = (
        ("tezgahlar", FABRIKA), ("halfe_basina_tezgah", FABRIKA), ("telci_basina_tezgah", FABRIKA),
        ("renk_ekip_payi", "FABRİKA (\"büyük oranda\"), oran VARSAYIM"))

    # ----------------------------------------------------------- türetilenler
    @property
    def tezgah_sayisi(self) -> int:
        return len(self.tezgahlar)

    @property
    def ekip_sayisi(self) -> int:
        return 3 if self.vardiya_ekipleri else 1

    def kisi_sayisi(self, rol: str) -> int:
        """Bir vardiyadaki (bir ekipteki) kişi sayısı."""
        m = self.halfe_basina_tezgah if rol == "halfe" else self.telci_basina_tezgah
        return -(-self.tezgah_sayisi // m)

    @property
    def halfe_sayisi(self) -> int:
        return self.kisi_sayisi("halfe")

    @property
    def personel_sayisi(self) -> int:
        """Bir vardiyadaki personel (yedek dahil); toplam kadro = bu × ekip_sayisi."""
        return sum(self.kisi_sayisi(r) for r in ROLLER) + (self.yedek_sayisi if self.mola_kapsama == "yedek" else 0)

    @property
    def mola_duzeni(self) -> str:
        """Kısa ad: "toplu", "ayri", "ayri+komsu", "ayri+capraz", "ayri+yedek" ..."""
        return self.mola_zamani + ("" if self.mola_kapsama == "yok" else f"+{self.mola_kapsama}")

    @property
    def vardiya_basina_dk(self) -> float:
        return self.vardiya_dk

    @property
    def bitis_dk(self) -> float:
        return self.isinma_dk + self.sure_gun * 1440

    # ---------------------------------------------------------------- takvim
    @cached_property
    def baslangic_t(self) -> datetime:
        return tarih_oku(self.baslangic)

    @cached_property
    def koken(self) -> datetime:
        """Simülasyon saatinin sıfırı: ölçüm başlangıcı − ısınma."""
        return self.baslangic_t - timedelta(minutes=self.isinma_dk)

    def tarih(self, t: float) -> datetime:
        return self.koken + timedelta(minutes=float(t))

    def dakika(self, x) -> float:
        """Takvim tarihini simülasyon dakikasına çevirir."""
        return (tarih_oku(x) - self.koken).total_seconds() / 60

    @cached_property
    def _koken_dk(self) -> float:
        return self.koken.hour * 60 + self.koken.minute

    def _gun_dk(self, t: float) -> float:
        return (self._koken_dk + t) % 1440

    def vardiya_bas(self, t: float) -> float:
        """t anını içeren vardiyanın başladığı simülasyon dakikası."""
        return t - (self._gun_dk(t) % self.vardiya_dk)

    def vardiya_harf(self, t: float) -> str:
        """A 08-16, B 16-24, C 00-08."""
        return VARDIYA_HARFLERI[(int(self._gun_dk(t) // self.vardiya_dk) - 1) % 3]

    def hafta_sonu(self, t: float) -> bool:
        return self.tarih(t).weekday() >= 5

    def dogrula(self) -> None:
        if self.vardiya_dk != 480:
            raise ValueError("vardiya_dk 480 olmalı (A 08-16, B 16-24, C 00-08)")
        b = self.baslangic_t
        if b.minute or b.hour not in (0, 8, 16):
            raise ValueError("baslangic bir vardiya başı olmalı (08:00, 16:00 ya da 00:00)")
        adlar = {t.ad for t in self.tezgahlar}
        for d in self.durdurmalar:
            if d.tezgah not in adlar:
                raise ValueError(f"Durdurmadaki tezgâh tanımlı değil: {d.tezgah}")
        for t in self.tezgahlar:
            if not t.kaliteler:
                raise ValueError(f"{t.ad}: kalite tanımlı değil")
        bilinmeyen = {k for k, _ in self.kopus_100k} - set(KOPUS_TURLERI)
        if bilinmeyen:
            raise ValueError(f"Bilinmeyen kopuş kodu: {', '.join(sorted(bilinmeyen))}")

    # ------------------------------------------------------------- kopuş
    def kopus_oranlari(self, tz: Tezgah) -> dict[str, float]:
        """Tezgâhın 100 bin atkıdaki kopuşları, kod kod."""
        genel = {k: v * tz.kopus_carpani for k, v in self.kopus_100k}
        return {**genel, **dict(tz.kopus_100k)}

    def kopus_olcekle(self, k: float, grup: str | None = None) -> "HaliParam":
        """Bütün (ya da bir iş grubundaki) kopuş oranlarını k ile çarpar (genel ve tezgâha özel)."""
        def ol(kod, v):
            return v * k if grup is None or KOPUS_TURLERI[kod][1] == grup else v
        return replace(self, kopus_100k=tuple((kd, ol(kd, v)) for kd, v in self.kopus_100k),
                       tezgahlar=tuple(replace(t, kopus_100k=tuple((kd, ol(kd, v)) for kd, v in t.kopus_100k))
                                       for t in self.tezgahlar))

    def kopus_mudahale_dag(self, kod: str) -> Dagilim:
        d = dict(self.kopus_mudahale)
        if kod in d:
            return d[kod]
        return self.atki_mudahale if KOPUS_TURLERI[kod][1] == "atki_kopusu" else self.cozgu_mudahale

    def rol(self, is_turu: str) -> str:
        return dict(self.is_rolleri)[is_turu]

    def kaynak(self, alan: str) -> str:
        d = dict(self.kaynaklar)
        if alan in d:
            return d[alan]
        deger = getattr(self, alan)
        return deger.kaynak if isinstance(deger, Dagilim) else VARSAYIM

    def olcum_ile(self, alan: str, deger, aciklama: str) -> "HaliParam":
        """Bir alanı ölçülmüş değerle değiştirir ve kaynağını işaretler."""
        etiket = f"ÖLÇÜM: {aciklama}"
        if isinstance(deger, Dagilim):
            deger = replace(deger, kaynak=etiket)
        k = dict(self.kaynaklar)
        k[alan] = etiket
        return replace(self, **{alan: deger}, kaynaklar=tuple(k.items()))

    def tezgah_guncelle(self, ad: str, **degisiklik) -> "HaliParam":
        """Tek bir tezgâhın alanlarını değiştirir (ör. ölçülmüş devir dağılımı)."""
        yeni = tuple(replace(t, **degisiklik) if t.ad == ad else t for t in self.tezgahlar)
        if yeni == self.tezgahlar and ad not in {t.ad for t in self.tezgahlar}:
            raise KeyError(ad)
        return replace(self, tezgahlar=yeni)

    def tablo(self):
        """Parametre, değer ve kaynak tablosu (rapor ve panel için)."""
        import pandas as pd
        satirlar = []
        for f in fields(self):
            if f.name in ("kaynaklar", "tezgahlar", "durdurmalar"):
                continue
            v = getattr(self, f.name)
            satirlar.append({"Parametre": f.name, "Değer": str(v), "Kaynak": self.kaynak(f.name)})
        return pd.DataFrame(satirlar)

    def tezgah_tablosu(self):
        import pandas as pd
        satir = []
        for t in self.tezgahlar:
            k = t.ana_kalite
            dv = (k.devir or t.devir)
            satir.append({
                "Tezgâh": t.ad, "Marka": t.marka, "Tarak (10 cm)": t.tarak, "En (m)": t.en_m, "Renk": t.renk,
                "Tarak sayısı": t.tarak_sayisi, "Kalite": k.ad, "Hav sırası (10 cm)": k.siklik_10cm,
                "Örgü": k.orgu, "Örgü katsayısı": round(k.orgu_katsayisi, 3), "Devir (atkı/dk)": str(dv),
                "Ort. m²/saat (kesintisiz, çift yüz)": round(t.m2_dk(dv.ortalama, k) * 60, 1),
                "Kopuş /100 bin atkı": round(sum(self.kopus_oranlari(t).values()), 1),
                "Kaynak": t.kaynak, "Kalite kaynağı": k.kaynak, "Devir kaynağı": dv.kaynak})
        return pd.DataFrame(satir)

    def durdurma_tablosu(self):
        import pandas as pd
        return pd.DataFrame([{"Tezgâh": d.tezgah, "Başlangıç": d.bas, "Bitiş": d.bit,
                              "Tür": DURDURMA_TURLERI[d.tur][0], "Açıklama": d.aciklama} for d in self.durdurmalar],
                            columns=["Tezgâh", "Başlangıç", "Bitiş", "Tür", "Açıklama"])

    # ------------------------------------------------------------------- JSON
    def sozluk(self) -> dict:
        return asdict(self)

    @classmethod
    def sozlukten(cls, d: dict) -> "HaliParam":
        d = dict(d)

        def dag(x):
            return Dagilim(**{**x, "veri": tuple(x.get("veri", ()))}) if isinstance(x, dict) else x

        for f in fields(cls):
            if f.name in d and isinstance(d[f.name], dict):
                d[f.name] = dag(d[f.name])
        def kal(x):
            return Kalite(**{**x, "devir": dag(x["devir"]) if x.get("devir") else None})

        if "tezgahlar" in d:
            d["tezgahlar"] = tuple(Tezgah(**{**t, "devir": dag(t["devir"]),
                                             "kaliteler": tuple((kal(k), float(p)) for k, p in t.get("kaliteler", ())),
                                             "kopus_100k": tuple(tuple(x) for x in t.get("kopus_100k", ()))})
                                   for t in d["tezgahlar"])
        if "durdurmalar" in d:
            d["durdurmalar"] = tuple(Durdurma(**x) for x in d["durdurmalar"])
        if "kopus_mudahale" in d:
            d["kopus_mudahale"] = tuple((k, dag(v)) for k, v in d["kopus_mudahale"])
        for k in ("molalar", "kaynaklar", "is_rolleri", "deneyim", "kopus_100k", "kalite_plani"):
            if k in d:
                d[k] = tuple(tuple(m) for m in d[k])
        if "yardim_isleri" in d:
            d["yardim_isleri"] = tuple(d["yardim_isleri"])
        return cls(**d)

    def kaydet(self, yol) -> None:
        Path(yol).write_text(json.dumps(self.sozluk(), ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def yukle(cls, yol) -> "HaliParam":
        return cls.sozlukten(json.loads(Path(yol).read_text(encoding="utf-8")))
