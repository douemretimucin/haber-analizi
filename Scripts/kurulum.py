"""Projeyi sıfırdan kurar: .env dosyası, veritabanı, 12 tablo, 4 view, 3.000 haber.

Kullanım:  python Scripts/kurulum.py
"""
import csv
import getpass
import random
import sys
from datetime import timedelta, datetime
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "SourceCode"))
import psycopg  # noqa: E402
from psycopg import sql  # noqa: E402


def env_hazirla():
    env = KOK / ".env"
    if env.exists():
        return
    print("PostgreSQL kurarken belirlediğiniz şifreyi yazın (yazarken ekranda görünmez).")
    sifre = getpass.getpass("Şifre: ")
    # Tek tırnak içinde yazılır ki # veya boşluk içeren şifreler de çalışsın.
    kacisli = sifre.replace("\\", "\\\\").replace("'", "\\'")
    env.write_text("DB_HOST=localhost\nDB_PORT=5432\nDB_NAME=haber_analizi\nDB_USER=postgres\n"
                   f"DB_PASSWORD='{kacisli}'\n", encoding="utf-8")


def veritabani_hazirla(ad, baglan):
    """Veritabanını oluşturur. İçinde tablo varsa silmeden önce sorar."""
    with baglan("postgres", autocommit=True) as conn:
        var = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (ad,)).fetchone()
        if var:
            with baglan(ad) as c:
                adet = c.execute("SELECT count(*) AS n FROM information_schema.tables "
                                 "WHERE table_schema = 'public'").fetchone()["n"]
            if adet:
                print(f"\nDİKKAT: '{ad}' veritabanı boş değil ({adet} tablo/view var).")
                if input("Hepsi SİLİNİP baştan kurulsun mu? Silmek için evet yazın: ").strip().lower() != "evet":
                    sys.exit("Hiçbir şey değiştirilmedi.")
            conn.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(ad)))
        # ICU: Türkçe harfler Mac'te de Windows'ta da aynı biçimde sıralansın.
        conn.execute(sql.SQL("CREATE DATABASE {} ENCODING 'UTF8' LOCALE_PROVIDER icu ICU_LOCALE 'und' "
                             "TEMPLATE template0").format(sql.Identifier(ad)))
        conn.execute(sql.SQL("ALTER DATABASE {} SET timezone TO 'Europe/Istanbul'").format(sql.Identifier(ad)))
        print(f"'{ad}' veritabanı oluşturuldu.")


def main():
    env_hazirla()
    from db import ayarlar, baglan
    from metin import anahtar_kelimeler
    ad = ayarlar()["dbname"]
    try:
        veritabani_hazirla(ad, baglan)
    except psycopg.OperationalError as e:
        # .env silinir ki bir sonraki denemede şifre yeniden sorulsun.
        (KOK / ".env").unlink(missing_ok=True)
        sys.exit(f"\nVeritabanına bağlanılamadı. Şifre yanlış olabilir ya da PostgreSQL çalışmıyordur.\n"
                 f"Tekrar deneyin: python Scripts/kurulum.py\n\nAyrıntı: {e}")

    with baglan() as conn:
        for dosya in ("sema.sql", "temel_veri.sql", "ek_kaynaklar.sql"):
            conn.execute((KOK / "SourceCode" / "sql" / dosya).read_text(encoding="utf-8"))
        print("12 tablo ve 4 view oluşturuldu.")

        kaynak = {r["kaynak_adi"]: r["kaynak_id"] for r in conn.execute("SELECT * FROM kaynaklar")}
        kategori = {r["kategori_adi"]: r["kategori_id"] for r in conn.execute("SELECT * FROM kategoriler")}
        with open(KOK / "Data" / "haberler_uci.csv", encoding="utf-8", newline="") as f:
            satirlar = list(csv.DictReader(f))
        kelime_no, baglar = {}, []
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO haberler (baslik, haber_url, yayin_tarihi, kaynak_id, kategori_id) "
                "VALUES (%s, %s, %s, %s, %s)",
                [(s["baslik"], s["haber_url"], s["yayin_tarihi"], kaynak[s["kaynak"]],
                  kategori[s["kategori"]]) for s in satirlar])
            no = {r["haber_url"]: r["haber_id"]
                  for r in cur.execute("SELECT haber_id, haber_url FROM haberler")}
            for s in satirlar:
                for k, adet in anahtar_kelimeler(s["baslik"]).items():
                    kelime_no.setdefault(k, len(kelime_no) + 1)
                    baglar.append((no[s["haber_url"]], kelime_no[k], adet))
            cur.executemany("INSERT INTO anahtar_kelimeler (kelime_id, kelime) VALUES (%s, %s)",
                            [(i, k) for k, i in kelime_no.items()])
            cur.execute("SELECT setval(pg_get_serial_sequence('anahtar_kelimeler','kelime_id'), %s)",
                        (len(kelime_no),))
            cur.executemany("INSERT INTO haber_anahtar_kelime (haber_id, kelime_id, gecis_sayisi) "
                            "VALUES (%s, %s, %s)", baglar)
            # Örnek kullanıcıların kaydettiği haberler (uydurma kullanım verisi).
            # 6 numaralı kullanıcı bilerek boş bırakılır: "hiç haber kaydetmeyenler" sorgusu için.
            r, simdi, idler = random.Random(7), datetime.now().astimezone(), sorted(no.values())
            cur.executemany(
                "INSERT INTO kaydedilen_haberler (kullanici_id, haber_id, kaydetme_tarihi) VALUES (%s, %s, %s)",
                [(k, h, simdi - timedelta(days=r.randint(0, 45), minutes=r.randint(0, 1400)))
                 for k, n in ((1, 12), (2, 25), (3, 40), (4, 18), (5, 7)) for h in r.sample(idler, n)])
        print(f"{len(satirlar)} haber, {len(kelime_no)} anahtar kelime, {len(baglar)} haber-kelime bağı yüklendi.")

    print("\nGüncel Türkçe haberler RSS'ten çekiliyor (internet gerekir)...")
    from rss import hepsini_cek
    with baglan() as conn:
        sonuc = hepsini_cek(conn)
    print(f"{sum(s['eklenen'] for s in sonuc)} yeni haber eklendi, "
          f"{sum(bool(s['hata']) for s in sonuc)}/{len(sonuc)} adreste hata oldu.")
    print("\nKURULUM TAMAM. Siteyi açmak için:  python SourceCode/app.py")


if __name__ == "__main__":
    main()
