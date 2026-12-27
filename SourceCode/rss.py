"""RSS adreslerinden haber çeker, temizler ve veritabanına yazar."""
import html
import re
from datetime import datetime, timedelta, timezone

import feedparser
import requests

from islemler import calistir, haber_ekle

BASLIKLAR = {"User-Agent": "HaberAnalizi-OgrenciProjesi/1.0 (RSS okuyucu)"}


def duz_metin(metin):
    """HTML etiketlerini siler: '<img ...>Merhaba' -> 'Merhaba'"""
    metin = html.unescape(re.sub(r"<[^>]+>", " ", metin or ""))
    return re.sub(r"\s+", " ", metin).strip()


def gorsel_bul(g):
    """Haberin kapak görselini sırayla dener: media:content, media:thumbnail, enclosure, metindeki <img>."""
    adaylar = [m.get("url") for m in g.get("media_content", []) if "video" not in (m.get("type") or m.get("medium") or "")]
    adaylar += [m.get("url") for m in g.get("media_thumbnail", [])]
    adaylar += [e.get("href") for e in g.get("enclosures", []) if "image" in (e.get("type") or "image")]
    metin = g.get("summary", "") + "".join(c.get("value", "") for c in g.get("content", []))
    adaylar += re.findall(r"""<img[^>]+src=["']([^"']+)["']""", metin, re.IGNORECASE)
    for a in adaylar:
        a = html.unescape(a or "").strip()
        if re.match(r"^https?://\S+$", a) and len(a) <= 600:
            return a
    return None


def coz(icerik):
    """RSS içeriğini temiz haber listesine çevirir. Eksik veya hatalı olanlar atlanır."""
    # Anadolu Ajansı görseli <image>adres</image> diye yazar; feedparser bunu tanımaz.
    # Tanıdığı biçime (enclosure) çeviriyoruz.
    icerik = re.sub(rb"<image>\s*(https?://[^<>\s\"]+)\s*</image>", rb'<enclosure url="\1" type="image/jpeg"/>', icerik)
    akis = feedparser.parse(icerik)
    if not akis.entries:
        raise ValueError("Adres geçerli bir RSS içeriği döndürmedi.")
    simdi, haberler = datetime.now(timezone.utc), []
    for g in akis.entries:
        baslik, url = duz_metin(g.get("title"))[:400], (g.get("link") or "").strip()
        tarih = g.get("published_parsed")
        if len(baslik) < 5 or not re.match(r"^https?://\S+$", url) or len(url) > 600 or not tarih:
            continue
        tarih = datetime(*tarih[:6], tzinfo=timezone.utc)
        if tarih > simdi + timedelta(hours=24) or tarih.year < 2000:
            continue
        tarih = min(tarih, simdi)  # bazı siteler saat dilimini yanlış yazıyor: ileri saat, şu ana çekilir
        ozet = duz_metin(g.get("summary"))
        if ozet.startswith(baslik[:40]) and len(ozet) < len(baslik) + 40:
            ozet = ""  # özet diye başlığı tekrar yazan siteler (ör. Google Haberler)
        haberler.append(dict(baslik=baslik, haber_url=url, yayin_tarihi=tarih,
                             ozet=ozet if len(ozet) >= 10 else "", gorsel_url=gorsel_bul(g)))
    return len(akis.entries), haberler


def besleme_cek(conn, besleme):
    """Tek RSS adresini çeker, sonucu günlüğe yazar ve özetini döndürür."""
    baslangic, bulunan, eklenen, hata = datetime.now(timezone.utc), 0, 0, None
    try:
        yanit = requests.get(besleme["besleme_url"], headers=BASLIKLAR, timeout=20)
        yanit.raise_for_status()
        bulunan, haberler = coz(yanit.content)
        with conn.transaction():  # yarıda hata olursa bu beslemenin tamamı geri alınır
            for h in haberler:
                if haber_ekle(conn, kaynak_id=besleme["kaynak_id"],
                              kategori_id=besleme["kategori_id"], **h):
                    eklenen += 1
                elif h["gorsel_url"]:  # haber zaten var: görseli eksikse tamamla
                    calistir(conn, "gorsel_tamamla", haber_url=h["haber_url"], gorsel_url=h["gorsel_url"])
    except Exception as e:  # bir adres bozuksa diğerleri çalışmaya devam etsin
        eklenen, hata = 0, f"{type(e).__name__}: {e}"[:300]
    calistir(conn, "cekme_kaydet", baslangic=baslangic, bulunan_sayi=bulunan, eklenen_sayi=eklenen,
             durum="hatali" if hata else "basarili", hata_mesaji=hata, besleme_id=besleme["besleme_id"])
    conn.commit()
    return dict(url=besleme["besleme_url"], bulunan=bulunan, eklenen=eklenen, hata=hata)


def hepsini_cek(conn):
    beslemeler = conn.execute("""
        SELECT b.besleme_id, b.besleme_url, b.kaynak_id, b.kategori_id
        FROM beslemeler b JOIN kaynaklar k ON k.kaynak_id = b.kaynak_id
        WHERE b.aktif AND k.aktif ORDER BY b.besleme_id""").fetchall()
    return [besleme_cek(conn, b) for b in beslemeler]
