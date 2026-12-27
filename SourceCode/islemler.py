"""Veri DEĞİŞTİREN tüm SQL komutları (INSERT / UPDATE / DELETE) burada durur.

Web sitesi de otomatik veri çekme de bu komutları kullanır. %(ad)s yazan yerler
parametredir: kullanıcının yazdığı değer SQL metnine yapıştırılmaz, ayrı gönderilir.
Bu sayede SQL injection saldırısı yapılamaz.
"""
from metin import anahtar_kelimeler

# ---- 1) Haberlerle ilgili komutlar --------------------------------------------------
# ad: (açıklama, SQL, TumKodlar.sql için örnek değerler)
KOMUTLAR = {
    "haber_ekle": ("Yeni haber ekler. Aynı URL varsa hiçbir şey yapmaz (tekrar engeli).",
        """INSERT INTO haberler (baslik, haber_url, yayin_tarihi, kaynak_id, kategori_id)
VALUES (%(baslik)s, %(haber_url)s, %(yayin_tarihi)s, %(kaynak_id)s, %(kategori_id)s)
ON CONFLICT (haber_url) DO NOTHING
RETURNING haber_id""",
        dict(baslik="Örnek haber başlığı", haber_url="https://example.com/ornek-haber",
             yayin_tarihi="2026-12-01 10:00:00+03", kaynak_id=21, kategori_id=1)),
    "icerik_kaydet": ("Haberin özetini ekler; özet zaten varsa günceller (bire bir ilişki).",
        """INSERT INTO haber_icerikleri (haber_id, ozet, gorsel_url)
VALUES (%(haber_id)s, %(ozet)s, %(gorsel_url)s)
ON CONFLICT (haber_id) DO UPDATE SET ozet = EXCLUDED.ozet, gorsel_url = EXCLUDED.gorsel_url""",
        dict(haber_id=1, ozet="Bu haberin kısa ve örnek bir özetidir.", gorsel_url=None)),
    "kelime_ekle": ("Anahtar kelimeyi ekler; kelime zaten varsa tekrar eklemez.",
        "INSERT INTO anahtar_kelimeler (kelime) VALUES (%(kelime)s) ON CONFLICT (kelime) DO NOTHING",
        dict(kelime="örnekkelime")),
    "haber_kelime_ekle": ("Haberi kelimeye bağlar (çoka çok). SELECT ile kelimenin numarasını bulur.",
        """INSERT INTO haber_anahtar_kelime (haber_id, kelime_id, gecis_sayisi)
SELECT %(haber_id)s, kelime_id, %(gecis_sayisi)s FROM anahtar_kelimeler WHERE kelime = %(kelime)s
ON CONFLICT (haber_id, kelime_id) DO UPDATE SET gecis_sayisi = EXCLUDED.gecis_sayisi""",
        dict(haber_id=1, kelime="örnekkelime", gecis_sayisi=2)),
    "haber_kaydet": ("Kullanıcı bir haberi kendi listesine kaydeder.",
        """INSERT INTO kaydedilen_haberler (kullanici_id, haber_id)
VALUES (%(kullanici_id)s, %(haber_id)s) ON CONFLICT DO NOTHING""",
        dict(kullanici_id=6, haber_id=1)),
    "cekme_kaydet": ("Otomatik çekimin sonucunu günlüğe yazar.",
        """INSERT INTO veri_cekme_kayitlari
    (baslangic, bitis, bulunan_sayi, eklenen_sayi, durum, hata_mesaji, besleme_id)
VALUES (%(baslangic)s, clock_timestamp(), %(bulunan_sayi)s, %(eklenen_sayi)s, %(durum)s, %(hata_mesaji)s, %(besleme_id)s)""",
        dict(baslangic="2026-12-01 10:00:00+03", bulunan_sayi=30, eklenen_sayi=12,
             durum="basarili", hata_mesaji=None, besleme_id=1)),
    "haber_guncelle": ("Haberin bilgilerini değiştirir.",
        """UPDATE haberler SET baslik = %(baslik)s, haber_url = %(haber_url)s,
    yayin_tarihi = %(yayin_tarihi)s, kaynak_id = %(kaynak_id)s, kategori_id = %(kategori_id)s
WHERE haber_id = %(haber_id)s""",
        dict(haber_id=1, baslik="Güncellenmiş örnek başlık", haber_url="https://example.com/guncel",
             yayin_tarihi="2026-12-01 11:00:00+03", kaynak_id=21, kategori_id=5)),
    "gorsel_tamamla": ("Daha önce görselsiz kaydedilmiş haberin görselini ekler (alt sorgu ile).",
        """UPDATE haber_icerikleri SET gorsel_url = %(gorsel_url)s
WHERE gorsel_url IS NULL
  AND haber_id = (SELECT haber_id FROM haberler WHERE haber_url = %(haber_url)s)""",
        dict(haber_url="https://example.com/guncel", gorsel_url="https://example.com/gorsel.jpg")),
    "ileri_tarih_duzelt": ("Yayın tarihi, sisteme eklendiği andan ileride olan haberlerin tarihini düzeltir.",
        "UPDATE haberler SET yayin_tarihi = eklenme_tarihi WHERE yayin_tarihi > eklenme_tarihi", {}),
    "besleme_durum": ("RSS adresini açar veya kapatır (TRUE ise FALSE, FALSE ise TRUE yapar).",
        "UPDATE beslemeler SET aktif = NOT aktif WHERE besleme_id = %(besleme_id)s",
        dict(besleme_id=1)),
    "haber_sil": ("Haberi siler. Özeti, kelime bağları ve kayıtları CASCADE ile birlikte silinir.",
        "DELETE FROM haberler WHERE haber_id = %(haber_id)s", dict(haber_id=2)),
    "icerik_sil": ("Haberin özetini siler, haberin kendisi kalır.",
        "DELETE FROM haber_icerikleri WHERE haber_id = %(haber_id)s", dict(haber_id=1)),
    "haber_kelimeleri_sil": ("Haberin kelime bağlarını siler (başlık değişince yeniden hesaplamak için).",
        "DELETE FROM haber_anahtar_kelime WHERE haber_id = %(haber_id)s", dict(haber_id=1)),
    "kayit_sil": ("Kullanıcının kaydettiği haberi listesinden çıkarır.",
        "DELETE FROM kaydedilen_haberler WHERE kullanici_id = %(kullanici_id)s AND haber_id = %(haber_id)s",
        dict(kullanici_id=6, haber_id=1)),
    "bos_kelimeleri_sil": ("Verilen kelimelerden artık hiçbir haberde geçmeyenleri temizler.",
        """DELETE FROM anahtar_kelimeler a
WHERE a.kelime_id = ANY(%(kelimeler)s)
  AND NOT EXISTS (SELECT 1 FROM haber_anahtar_kelime hk WHERE hk.kelime_id = a.kelime_id)""",
        dict(kelimeler=[1, 2, 3])),
}

# ---- 2) Yönetim ekranındaki tablolar ------------------------------------------------
# Tablo ve sütun adları yalnızca bu listeden gelir, kullanıcıdan gelmez.
# sütun: (ekranda görünen ad, tür, varsa bağlı tablo sorgusu ya da seçenekler)
TABLOLAR = {
    "kaynaklar": dict(baslik="Haber kaynakları", tekil="Kaynak", pk="kaynak_id", sutunlar={
        "kaynak_adi": ("Kaynak adı", "text", None), "web_adresi": ("Web adresi", "url", None),
        "ulke_id": ("Ülke", "fk", ("ulkeler", "ulke_adi")), "dil_id": ("Dil", "fk", ("diller", "dil_adi")),
        "aktif": ("Aktif", "bool", None)}),
    "kategoriler": dict(baslik="Kategoriler", tekil="Kategori", pk="kategori_id", sutunlar={
        "kategori_adi": ("Kategori adı", "text", None)}),
    "beslemeler": dict(baslik="RSS adresleri", tekil="RSS adresi", pk="besleme_id", sutunlar={
        "besleme_url": ("RSS adresi", "url", None),
        "kaynak_id": ("Kaynak", "fk", ("kaynaklar", "kaynak_adi")),
        "kategori_id": ("Kategori", "fk", ("kategoriler", "kategori_adi")),
        "aktif": ("Aktif", "bool", None)}),
    "anahtar_kelimeler": dict(baslik="Anahtar kelimeler", tekil="Kelime", pk="kelime_id", sutunlar={
        "kelime": ("Kelime", "text", None)}),
    "kullanicilar": dict(baslik="Kullanıcılar", tekil="Kullanıcı", pk="kullanici_id", sutunlar={
        "kullanici_adi": ("Kullanıcı adı", "text", None), "eposta": ("E-posta", "email", None),
        "rol": ("Rol", "secim", ("okuyucu", "editor", "yonetici"))}),
    "ulkeler": dict(baslik="Ülkeler", tekil="Ülke", pk="ulke_id", sutunlar={
        "ulke_adi": ("Ülke adı", "text", None), "ulke_kodu": ("Kod (2 büyük harf)", "text", None)}),
    "diller": dict(baslik="Diller", tekil="Dil", pk="dil_id", sutunlar={
        "dil_adi": ("Dil adı", "text", None), "dil_kodu": ("Kod (2 küçük harf)", "text", None)}),
}


def ekle_sql(tablo):
    s = list(TABLOLAR[tablo]["sutunlar"])
    return f"INSERT INTO {tablo} ({', '.join(s)}) VALUES ({', '.join(f'%({x})s' for x in s)})"


def guncelle_sql(tablo):
    t = TABLOLAR[tablo]
    return (f"UPDATE {tablo} SET {', '.join(f'{x} = %({x})s' for x in t['sutunlar'])} "
            f"WHERE {t['pk']} = %(id)s")


def sil_sql(tablo):
    return f"DELETE FROM {tablo} WHERE {TABLOLAR[tablo]['pk']} = %(id)s"


def calistir(conn, ad, **degerler):
    return conn.execute(KOMUTLAR[ad][1], degerler)


# ---- 3) Birden fazla komutu bir arada yapan işler -----------------------------------
def kelime_nolari(conn, haber_id):
    return [r["kelime_id"] for r in conn.execute(
        "SELECT kelime_id FROM haber_anahtar_kelime WHERE haber_id = %s", (haber_id,))]


def haber_sil(conn, haber_id):
    """Haberi ve yalnızca o haberde geçen kelimeleri siler. Haber yoksa False döner."""
    kelimeler = kelime_nolari(conn, haber_id)
    silindi = calistir(conn, "haber_sil", haber_id=haber_id).rowcount > 0
    calistir(conn, "bos_kelimeleri_sil", kelimeler=kelimeler)
    return silindi


def kelimeleri_yaz(conn, haber_id, baslik, ozet):
    for kelime, adet in anahtar_kelimeler(baslik, ozet).items():
        calistir(conn, "kelime_ekle", kelime=kelime)
        calistir(conn, "haber_kelime_ekle", haber_id=haber_id, kelime=kelime, gecis_sayisi=adet)


def haber_ekle(conn, baslik, haber_url, yayin_tarihi, kaynak_id, kategori_id, ozet="", gorsel_url=None):
    """Haberi, özetini ve kelimelerini ekler. Haber zaten varsa None döner."""
    satir = calistir(conn, "haber_ekle", baslik=baslik, haber_url=haber_url, yayin_tarihi=yayin_tarihi,
                     kaynak_id=kaynak_id, kategori_id=kategori_id).fetchone()
    if satir is None:
        return None
    if ozet:
        calistir(conn, "icerik_kaydet", haber_id=satir["haber_id"], ozet=ozet, gorsel_url=gorsel_url)
    kelimeleri_yaz(conn, satir["haber_id"], baslik, ozet)
    return satir["haber_id"]


def haber_guncelle(conn, haber_id, baslik, haber_url, yayin_tarihi, kaynak_id, kategori_id,
                   ozet="", gorsel_url=None):
    calistir(conn, "haber_guncelle", haber_id=haber_id, baslik=baslik, haber_url=haber_url,
             yayin_tarihi=yayin_tarihi, kaynak_id=kaynak_id, kategori_id=kategori_id)
    if ozet:
        calistir(conn, "icerik_kaydet", haber_id=haber_id, ozet=ozet, gorsel_url=gorsel_url)
    else:
        calistir(conn, "icerik_sil", haber_id=haber_id)
    eski = kelime_nolari(conn, haber_id)
    calistir(conn, "haber_kelimeleri_sil", haber_id=haber_id)
    kelimeleri_yaz(conn, haber_id, baslik, ozet)
    calistir(conn, "bos_kelimeleri_sil", kelimeler=eski)
