"""TumKodlar.sql dosyasını üretir. Kullanım: python Scripts/tumkodlar_uret.py

Web sitesinin kullandığı SQL kodları tek yerden alındığı için dosya ile site hep aynıdır.
Bir sorguyu değiştirirseniz bu script'i tekrar çalıştırın.
"""
import csv
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "SourceCode"))
import psycopg  # noqa: E402
from db import baglan  # noqa: E402
from islemler import KOMUTLAR, ekle_sql, guncelle_sql, sil_sql  # noqa: E402
from metin import anahtar_kelimeler  # noqa: E402
from sorgular import SORGULAR  # noqa: E402

# Yönetim ekranı komutlarının örnekleri: (tür, tablo, açıklama, değerler)
YONETIM = [
    ("INSERT", "ulkeler", "Yönetim ekranından ülke ekler.", dict(ulke_adi="Almanya", ulke_kodu="DE")),
    ("INSERT", "kategoriler", "Yönetim ekranından kategori ekler.", dict(kategori_adi="Otomobil")),
    ("INSERT", "kaynaklar", "Yönetim ekranından haber kaynağı ekler.",
     dict(kaynak_adi="Örnek Gazete", web_adresi="https://gazete.example.com", ulke_id=1, dil_id=1, aktif=True)),
    ("INSERT", "kullanicilar", "Yönetim ekranından kullanıcı ekler.",
     dict(kullanici_adi="okur_ornek", eposta="ornek@example.com", rol="okuyucu")),
    ("UPDATE", "kategoriler", "Kategorinin adını değiştirir.", dict(id=10, kategori_adi="Yaşam ve Aile")),
    ("UPDATE", "kaynaklar", "Kaynağı pasif yapar; pasif kaynaktan otomatik haber çekilmez.",
     dict(id=22, kaynak_adi="Anadolu Ajansı", web_adresi="https://www.aa.com.tr", ulke_id=1, dil_id=1, aktif=False)),
    ("UPDATE", "kullanicilar", "Kullanıcının rolünü değiştirir.",
     dict(id=3, kullanici_adi="okur_deniz", eposta="deniz@example.com", rol="editor")),
    ("DELETE", "beslemeler", "RSS adresini siler; çekim günlüğü CASCADE ile silinir.", dict(id=7)),
    ("DELETE", "kategoriler", "Az önce eklenen kategoriyi siler. Bağlı haber olsaydı RESTRICT kuralı engellerdi.", dict(id=11)),
    ("DELETE", "kullanicilar", "Kullanıcıyı ve kaydettiği haber listesini siler.", dict(id=5)),
]
URET = {"INSERT": ekle_sql, "UPDATE": guncelle_sql, "DELETE": sil_sql}


def dml_listesi():
    """(tür, açıklama, sql, örnek değerler) - INSERT, UPDATE, DELETE sırasıyla"""
    hepsi = [(s.split()[0], a, s, d) for a, s, d in KOMUTLAR.values()]
    hepsi += [(t, a, URET[t](tablo), d) for t, tablo, a, d in YONETIM]
    return [x for tur in URET for x in hepsi if x[0] == tur]


def bolum(baslik):
    return f"\n-- {'=' * 60}\n-- {baslik}\n-- {'=' * 60}\n"


def main():
    with baglan() as conn:
        im = psycopg.ClientCursor(conn)
        yaz = lambda sql, p: im.mogrify(sql, p)
        d = lambda v: im.mogrify("%s", (v,))
        b = []
        oku = lambda ad: (KOK / "SourceCode" / "sql" / ad).read_text(encoding="utf-8")
        b.append(oku("sema.sql"))
        b.append("\n" + oku("temel_veri.sql"))
        b.append("\n" + oku("ek_kaynaklar.sql"))

        # Haberler: Data/haberler_uci.csv dosyasındaki 3.000 kayıt
        kay = {r["kaynak_adi"]: r["kaynak_id"] for r in conn.execute("SELECT * FROM kaynaklar")}
        kat = {r["kategori_adi"]: r["kategori_id"] for r in conn.execute("SELECT * FROM kategoriler")}
        with open(KOK / "Data" / "haberler_uci.csv", encoding="utf-8", newline="") as f:
            R = list(csv.DictReader(f))
        kelime, bag = {}, []
        for i, r in enumerate(R, 1):
            for k, n in anahtar_kelimeler(r["baslik"]).items():
                bag.append(f"({i},{kelime.setdefault(k, len(kelime) + 1)},{n})")
        parca = lambda L, n: ",\n".join(",".join(L[i:i + n]) for i in range(0, len(L), n))
        b.append(bolum("BÖLÜM 4: HABER VERİLERİ (UCI News Aggregator, CC BY 4.0)"))
        b.append("INSERT INTO haberler (haber_id, baslik, haber_url, yayin_tarihi, kaynak_id, kategori_id) VALUES\n"
                 + ",\n".join(f"({i},{d(r['baslik'])},{d(r['haber_url'])},'{r['yayin_tarihi']}',{kay[r['kaynak']]},{kat[r['kategori']]})"
                              for i, r in enumerate(R, 1)) + ";\n")
        b.append("INSERT INTO anahtar_kelimeler (kelime_id, kelime) VALUES\n" + parca([f"({n},{d(k)})" for k, n in kelime.items()], 15) + ";\n")
        b.append("INSERT INTO haber_anahtar_kelime (haber_id, kelime_id, gecis_sayisi) VALUES\n" + parca(bag, 20) + ";\n")
        b.append("""-- Örnek kullanıcıların kaydettiği haberler (uydurma kullanım verisi)
INSERT INTO kaydedilen_haberler (kullanici_id, haber_id)
SELECT 1 + (haber_id / 30) % 5, haber_id FROM haberler WHERE haber_id % 30 = 0;

SELECT setval(pg_get_serial_sequence('haberler','haber_id'), (SELECT MAX(haber_id) FROM haberler));
SELECT setval(pg_get_serial_sequence('anahtar_kelimeler','kelime_id'), (SELECT MAX(kelime_id) FROM anahtar_kelimeler));
""")

        b.append(bolum("BÖLÜM 5: INSERT, UPDATE, DELETE KOMUTLARI"))
        b.append("""-- Web sitesindeki yönetim ekranlarının kullandığı komutlardır; buradaki değerler örnektir.
-- En sondaki ROLLBACK hepsini geri alır, yani bu bölüm veriyi kalıcı olarak değiştirmez.
BEGIN;
""")
        sayac = {}
        for tur, aciklama, s, p in dml_listesi():
            sayac[tur] = sayac.get(tur, 0) + 1
            b.append(f"\n-- {tur} {sayac[tur]}: {aciklama}\n{yaz(s, p)};\n")
        b.append("\nROLLBACK;\n")

        b.append(bolum("BÖLÜM 6: SELECT VE ANALİZ SORGULARI (SQL panelindeki sorgular)"))
        for q in SORGULAR:
            tur = "İLERİ DÜZEY ANALİZ" if q["ileri"] else "SORGU"
            b.append(f"\n-- {tur} {q['no']}: {q['ad']}\n-- Amaç  : {q['amac']}\n-- Teknik: {q['teknik']}\n"
                     f"{yaz(q['sql'], {x[0]: x[3] for x in q['parametreler']})};\n")
    govde = "".join(b)

    def bas(satirlar):
        return f"""-- ============================================================
-- HABER ANALİZİ - TÜM SQL KODLARI   (PostgreSQL)
-- Bu dosya Scripts/tumkodlar_uret.py ile üretilmiştir.
--
-- NASIL ÇALIŞTIRILIR?
--  1) pgAdmin'de "postgres" veritabanına bağlanıp aşağıdaki iki komutu TEK TEK çalıştırın
--     (baştaki -- işaretlerini kaldırarak; adı farklı tuttuk ki sitenin veritabanı bozulmasın):
--
--     CREATE DATABASE haber_analizi_tumkodlar ENCODING 'UTF8'
--         LOCALE_PROVIDER icu ICU_LOCALE 'und' TEMPLATE template0;
--     ALTER DATABASE haber_analizi_tumkodlar SET timezone TO 'Europe/Istanbul';
--
--  2) Yeni veritabanına bağlanın, Query Tool'da bu dosyayı açıp çalıştırın.
--
-- İÇİNDEKİLER (satır numaraları)
{satirlar}
-- ============================================================

"""
    basliklar = [x for x in govde.splitlines() if x.startswith("-- BÖLÜM")]
    kayma = len(bas("\n".join("--" for _ in basliklar)).splitlines())
    sat = govde.splitlines()
    ic = "\n".join(f"--  satır {sat.index(x) + 1 + kayma:>5} : {x[3:]}" for x in basliklar)
    (KOK / "TumKodlar.sql").write_text(bas(ic) + govde, encoding="utf-8")
    print("TumKodlar.sql yazıldı:", sayac, "SELECT:", len(SORGULAR))


if __name__ == "__main__":
    main()
