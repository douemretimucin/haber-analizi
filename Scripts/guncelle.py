"""Var olan veritabanını SİLMEDEN yeni sürüme getirir. Birden fazla çalıştırmak zararsızdır.

Kullanım:  python Scripts/guncelle.py
1) Yeni haber kaynaklarını ve RSS adreslerini ekler (sql/ek_kaynaklar.sql).
2) Data/ozel/ klasöründe haber dosyası (.json) varsa bir kez içe aktarır.
3) İleri tarihli haberlerin tarihini düzeltir.
4) Türkçe haberlerin anahtar kelimelerini güncel kurallarla yeniden çıkarır.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "SourceCode"))
from db import baglan  # noqa: E402
from islemler import calistir, haber_ekle, kelimeleri_yaz  # noqa: E402


def say(conn, tablo):
    return conn.execute(f"SELECT COUNT(*) AS n FROM {tablo}").fetchone()["n"]


def ice_aktar(conn, dosya):
    """Dosyadaki haberleri ekler. Adresi zaten kayıtlı olan haber atlanır."""
    kaynak = {r["kaynak_adi"]: r["kaynak_id"] for r in conn.execute("SELECT kaynak_id, kaynak_adi FROM kaynaklar")}
    kategori = {r["kategori_adi"]: r["kategori_id"] for r in conn.execute("SELECT * FROM kategoriler")}
    simdi, eklenen = datetime.now(timezone.utc), 0
    for h in json.loads(dosya.read_text(encoding="utf-8")):
        if h["kaynak"] not in kaynak or h["kategori"] not in kategori:
            continue
        no = haber_ekle(conn, h["baslik"], h["haber_url"], min(datetime.fromisoformat(h["yayin_tarihi"]), simdi),
                        kaynak[h["kaynak"]], kategori[h["kategori"]], h["ozet"] or "", h["gorsel_url"])
        eklenen += no is not None
        if no is None and h["gorsel_url"]:
            calistir(conn, "gorsel_tamamla", haber_url=h["haber_url"], gorsel_url=h["gorsel_url"])
    return eklenen


def eski_kaydi_duzelt(conn):
    """Emre'nin veritabanında Türkçe Google adresi İngilizce kaynağa bağlıydı. Yalnızca o durumda çalışır."""
    p = {"adres": "https://news.google.com/rss/search?q=ekonomi&hl=tr&gl=TR&ceid=TR:tr"}
    degisen = conn.execute("""UPDATE beslemeler SET kaynak_id = (SELECT kaynak_id FROM kaynaklar WHERE kaynak_adi = 'Google Haberler')
        WHERE besleme_url = %(adres)s AND kaynak_id = (SELECT kaynak_id FROM kaynaklar WHERE kaynak_adi = 'Google News')""", p).rowcount
    if degisen:
        conn.execute("""UPDATE haberler SET kaynak_id = (SELECT kaynak_id FROM kaynaklar WHERE kaynak_adi = 'Google Haberler')
            WHERE kaynak_id = (SELECT kaynak_id FROM kaynaklar WHERE kaynak_adi = 'Google News')
              AND kategori_id = (SELECT kategori_id FROM kategoriler WHERE kategori_adi = 'Ekonomi')""")
        conn.execute("UPDATE beslemeler SET aktif = FALSE WHERE besleme_url LIKE 'https://www.aa.com.tr/tr/teyithatti/%'")


def main():
    dosyalar = sorted((KOK / "Data" / "ozel").glob("*.json"))
    with baglan() as conn:  # yarıda hata olursa hiçbir değişiklik kalmaz
        once = say(conn, "kaynaklar"), say(conn, "beslemeler")
        conn.execute((KOK / "SourceCode" / "sql" / "ek_kaynaklar.sql").read_text(encoding="utf-8"))
        eski_kaydi_duzelt(conn)
        print(f"{say(conn, 'kaynaklar') - once[0]} yeni kaynak, {say(conn, 'beslemeler') - once[1]} yeni RSS adresi eklendi.")
        for d in dosyalar:
            print(f"{d.name}: {ice_aktar(conn, d)} haber eklendi (zaten kayıtlı olanlar atlandı).")
        print(f"{calistir(conn, 'ileri_tarih_duzelt').rowcount} haberin ileri tarihi düzeltildi.")
        haberler = conn.execute("""SELECT h.haber_id, h.baslik, COALESCE(i.ozet, '') AS ozet FROM haberler h
            JOIN kaynaklar k ON k.kaynak_id = h.kaynak_id JOIN diller d ON d.dil_id = k.dil_id
            LEFT JOIN haber_icerikleri i ON i.haber_id = h.haber_id WHERE d.dil_kodu = 'tr'""").fetchall()
        eski = [r["kelime_id"] for r in conn.execute(
            "SELECT DISTINCT kelime_id FROM haber_anahtar_kelime WHERE haber_id = ANY(%s)",
            ([h["haber_id"] for h in haberler],))]
        for h in haberler:
            calistir(conn, "haber_kelimeleri_sil", haber_id=h["haber_id"])
            kelimeleri_yaz(conn, h["haber_id"], h["baslik"], h["ozet"])
        silinen = calistir(conn, "bos_kelimeleri_sil", kelimeler=eski).rowcount
    print(f"{len(haberler)} Türkçe haberin kelimeleri yenilendi, {silinen} gereksiz kelime silindi.")
    for d in dosyalar:  # işlem kaydedildikten sonra: aynı dosya bir daha okunmasın
        d.rename(d.with_suffix(".yuklendi"))
    print("GÜNCELLEME TAMAM. Hiçbir haber silinmedi.")


if __name__ == "__main__":
    main()
