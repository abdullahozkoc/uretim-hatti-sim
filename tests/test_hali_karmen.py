"""KARMEN uyumu: örgü katsayılı m², atkı başına kopuş, besleme, vardiya ekipleri, takvim ve durdurmalar."""
from dataclasses import replace

import pytest

from src.hali.model import TEZGAH_DURUMLARI, kos
from src.hali.parametre import (KOPUS_TURLERI, ORGU_KATSAYILARI, Durdurma, HaliParam, fabrika_tezgahlari, kalite,
                                m2_cift_yuz, sabit)

KISA = HaliParam(sure_gun=1.0)
SADE = dict(kopus_100k=(), ariza_mtbf_saat=0, besleme_aralik=sabit(1e9), kontrol_aralik=sabit(1e9),
            cozgu_uzunlugu_m=1e9, top_uzunlugu=sabit(1e9))


def test_m2_formulu_fabrika_olcumunu_tutar():
    # Fabrika ölçümü (2026-11-24): 1+1/2V, sıklık 510, 27.312 atkı -> iki halı toplam 26,76 m
    m2 = m2_cift_yuz(27_312, 510, en_m=1.0, orgu_katsayisi=ORGU_KATSAYILARI["1+1/2V"])
    assert m2 == pytest.approx(26.76, rel=0.002)          # en 1 m iken m² = iki halının toplam boyu
    assert m2_cift_yuz(1000, 500, 4.0, 1.0) == pytest.approx(8.0)
    assert ORGU_KATSAYILARI["1/3V"] == pytest.approx(2 / 3)


def test_fabrika_tezgahi_11_ucte_iki_orgude():
    t = fabrika_tezgahlari()
    assert t[10].ana_kalite.orgu == "1/3V" and t[10].ana_kalite.orgu_katsayisi == pytest.approx(2 / 3)
    assert all(x.ana_kalite.orgu == "1/2V" for i, x in enumerate(t) if i != 10)


def test_modelin_m2si_atki_uzerinden_karmen_formulu():
    k1, k2 = kalite("A", 50, "1/2V"), kalite("B", 51, "1+1/2V")
    tz = tuple(replace(t, kaliteler=((k1, 1.0),) if i % 2 else ((k2, 1.0),)) for i, t in enumerate(fabrika_tezgahlari()))
    r = kos(replace(KISA, tezgahlar=tz), 3)
    for (_, s), t in zip(r.tezgah.iterrows(), tz):
        k = t.ana_kalite
        assert s["m2"] == pytest.approx(m2_cift_yuz(s["atki"], k.siklik_m, t.en_m, k.orgu_katsayisi), rel=1e-9)


def test_kalite_karisimi_ve_kaliteye_ozel_devir():
    k1 = kalite("Hızlı", 50, devir=sabit(120))
    k2 = kalite("Yavaş", 50, devir=sabit(60))
    tz = tuple(replace(t, kaliteler=((k1, 1.0), (k2, 1.0))) for t in fabrika_tezgahlari())
    r = kos(replace(KISA, tezgahlar=tz, top_uzunlugu=sabit(3.0), sure_gun=2.0), 1)
    assert r.tezgah["ort_devir"].between(61, 119).all()


def test_kopus_atki_basina_hizla_artar():
    def kopus(devir):
        tz = tuple(replace(t, devir=sabit(devir), kopus_carpani=1.0) for t in fabrika_tezgahlari())
        p = replace(HaliParam(sure_gun=3.0), tezgahlar=tz, **{**SADE, "kopus_100k": (("K01", 50.0), ("K04", 50.0))})
        return kos(p, 2).ozet
    yavas, hizli = kopus(60), kopus(120)
    assert yavas["kopus_100k"] == pytest.approx(100, rel=0.08)
    assert hizli["kopus_100k"] == pytest.approx(100, rel=0.08)
    assert hizli["kopus_dokuma_saati"] == pytest.approx(2 * yavas["kopus_dokuma_saati"], rel=0.12)


def test_kopus_turleri_karmen_kodlari_ve_tezgaha_ozel_oran():
    assert set(KOPUS_TURLERI) == {"K01", "K02", "K03", "K04", "K05", "K06"}
    tz = list(fabrika_tezgahlari())
    tz[0] = replace(tz[0], kopus_100k=(("K03", 300.0),))
    r = kos(replace(KISA, tezgahlar=tuple(tz)), 4)
    t1 = r.tezgah.iloc[0]
    assert t1["kopus_K03"] > 3 * r.tezgah.iloc[1:]["kopus_K03"].mean()
    assert r.tezgah[[f"kopus_{k}" for k in KOPUS_TURLERI]].sum(axis=1).equals(r.tezgah["kopus"])
    assert HaliParam().kopus_olcekle(0.5, "cozgu_kopusu").kopus_100k[2][1] == pytest.approx(10.0)


def test_geciken_besleme_tezgahi_durdurur():
    yuk = dict(telci_basina_tezgah=4, besleme_aralik=sabit(20.0), besleme_sure=sabit(6.0))
    durur = kos(replace(KISA, besleme_tolerans_dk=1.0, **yuk), 1).ozet
    durmaz = kos(replace(KISA, besleme_tolerans_dk=float("inf"), **yuk), 1).ozet
    assert durur["tz:besleme"] > 0.01
    assert durmaz["tz:besleme"] == 0
    assert durur["m2_vardiya"] < durmaz["m2_vardiya"]


def test_vardiya_ekipleri_yalniz_kendi_vardiyasinda_calisir():
    p = HaliParam(sure_gun=2.0)
    r = kos(p, 1)
    assert r.ozet["kadro"] == 84 and r.ozet["personel_sayisi"] == 28
    assert set(r.personel["ekip"]) == {"A", "B", "C"}
    i = r.isler
    harf = i["baslama"].map(p.vardiya_harf)
    ekip = i["personel"].str[-1]
    assert (harf == ekip).mean() > 0.98                 # vardiya sonunda biten iş birkaç dakika taşabilir
    tek = kos(replace(p, vardiya_ekipleri=False), 1)
    assert tek.ozet["kadro"] == 28 and "-" not in tek.personel["personel"].iloc[0]


def test_devamsizlikta_komsu_bakar():
    r = kos(replace(KISA, sure_gun=2.0, devamsizlik_orani=0.3), 2)
    c = r.cizelge
    assert (c["durum"] == "devamsiz").any()
    assert r.ozet["m2_vardiya"] > 0
    devamsiz = set(c[c["durum"] == "devamsiz"]["kaynak"])
    # devamsız kişinin tezgâhında iş başkası tarafından yapıldı
    kisi = sorted(devamsiz)[0]
    assert len(r.isler[r.isler["personel"] != kisi]) > 0


def test_takvim_vardiya_harfleri_ve_tarih():
    p = HaliParam(baslangic="2026-12-07 08:00", sure_gun=1.0)
    assert p.vardiya_harf(p.isinma_dk) == "A"
    assert p.vardiya_harf(p.isinma_dk + 480) == "B"
    assert p.vardiya_harf(p.isinma_dk + 960) == "C"
    r = kos(p, 1)
    v = r.vardiya_uretim.drop_duplicates("vardiya")
    assert list(v["harf"]) == ["A", "B", "C"]
    assert list(v["tarih"]) == ["2026-12-07"] * 3          # C (00-08) önceki günün gecesi sayılır
    with pytest.raises(ValueError):
        kos(replace(p, baslangic="2026-12-07 09:00"), 1)


def test_ileri_tarihli_durdurmalar():
    d = (Durdurma("T03", "2026-01-06 08:00", "2026-01-07 08:00", "kapali", "iş yok"),
         Durdurma("T05", "2026-01-05 16:00", "2026-01-06 00:00", "bakim"))
    p = HaliParam(sure_gun=3.0, durdurmalar=d)
    r = kos(p, 1)
    t = r.tezgah.set_index("tezgah")
    assert t.loc["T03", "kapali"] == pytest.approx(1 / 3, abs=0.02)
    assert t.loc["T05", "planli_durus"] == pytest.approx(1 / 9, abs=0.02)
    assert t.loc["T01", "kapali"] == 0 and t.loc["T01", "planli_durus"] == 0
    vu = r.vardiya_uretim
    assert vu[(vu["tezgah"] == "T03") & (vu["tarih"] == "2026-01-06")]["m2"].max() < 30
    assert vu[(vu["tezgah"] == "T05") & (vu["tarih"] == "2026-01-05") & (vu["harf"] == "B")]["m2"].iloc[0] < 30
    assert r.ozet["dokuma_planli"] > r.ozet["tezgah_verimi"]
    import numpy as np
    assert np.allclose(r.tezgah[list(TEZGAH_DURUMLARI)].sum(axis=1), 1)


def test_durdurma_dogrulama():
    with pytest.raises(ValueError):
        Durdurma("T01", "2026-01-06 08:00", "2026-01-06 07:00")
    with pytest.raises(ValueError):
        Durdurma("T01", "2026-01-06 08:00", "2026-01-07 08:00", "tatil")
    with pytest.raises(ValueError):
        kos(HaliParam(sure_gun=0.5, durdurmalar=(Durdurma("T99", "2026-01-06 08:00", "2026-01-07 08:00"),)), 1)


def test_hafta_sonu_destek_yok():
    p = HaliParam(baslangic="2026-01-09 08:00", sure_gun=3.0, destek_hafta_sonu=False, ariza_mtbf_saat=10.0,
                  renk_degisim_olasiligi=0.6, top_uzunlugu=sabit(5.0))     # cuma 08:00 - pazartesi 08:00
    r = kos(p, 1)
    c = r.cizelge
    tz = c[c["kaynak"].str.match(r"^T\d\d$")]
    ekip_isi = tz[tz["durum"].isin(["ariza", "cozgu_degisimi"])]
    gun = ekip_isi["bas"].map(lambda t: p.tarih(t).weekday())
    assert not gun.isin([5, 6]).any()                     # hafta sonu teknisyen / çözgü ekibi işi başlamaz
    renk_halfe = r.isler[(r.isler["tur"] == "renk_degisimi")]
    assert renk_halfe["baslama"].map(lambda t: p.tarih(t).weekday() >= 5).any()   # renk değişimini halfe yapar
    assert r.ozet["tz:destek_bekleme"] > 0


def test_json_kalite_ve_durdurma_gidis_donus(tmp_path):
    p = HaliParam(durdurmalar=(Durdurma("T02", "2026-01-06 08:00", "2026-01-07 08:00", "bakim", "yağlama"),))
    p = p.tezgah_guncelle("T04", kaliteler=((kalite("Q1", 51, "1+1/2V", devir=sabit(80)), 0.7),
                                            (kalite("Q2", 60), 0.3)), kopus_100k=(("K01", 30.0),))
    p.kaydet(tmp_path / "p.json")
    assert HaliParam.yukle(tmp_path / "p.json") == p


def test_vardiya_uretimi_atki_icerir():
    """KARMEN ile vardiya vardiya sınamada sapma atkı ve m²/atkı diye ayrılabilsin."""
    from src.hali.model import kos
    from src.hali.parametre import HaliParam
    r = kos(HaliParam(sure_gun=1.0), 1)
    vu = r.vardiya_uretim
    assert "atki" in vu.columns
    assert abs(vu["atki"].sum() - r.tezgah["atki"].sum()) < 1e-6 * max(1.0, r.tezgah["atki"].sum())


def test_kalite_plani_vardiyada_kaliteyi_degistirir():
    """Geçmişi yeniden oynatırken her vardiyada gerçekte dokunan kalite kullanılır."""
    from dataclasses import replace
    from src.hali.model import kos
    from src.hali.parametre import HaliParam, kalite
    p = HaliParam(sure_gun=1.0, baslangic="2026-11-02 08:00")
    sik, sey = kalite("SIK", 60), kalite("SEYREK", 30)
    p = p.tezgah_guncelle("T01", kaliteler=((sik, 0.5), (sey, 0.5)))
    p = replace(p, kalite_plani=(("T01", "2026-11-02 08:00", "SIK"), ("T01", "2026-11-02 16:00", "SEYREK")))
    vu = kos(p, 3).vardiya_uretim
    t1 = vu[vu["tezgah"] == "T01"].set_index("harf")
    en = next(t.en_m for t in p.tezgahlar if t.ad == "T01")
    assert abs(t1.loc["A", "m2"] / t1.loc["A", "atki"] - sik.m2_atki(en)) < 1e-9
    assert abs(t1.loc["B", "m2"] / t1.loc["B", "atki"] - sey.m2_atki(en)) < 1e-9
