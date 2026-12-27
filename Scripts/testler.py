"""Projenin test senaryoları. Kullanım: python Scripts/testler.py

Testler gerçek web uygulamasını ve gerçek veritabanını kullanır; ekledikleri kayıtları
sonunda siler. Sonuçlar Data/test_sonuclari.json dosyasına yazılır.
"""
import json
import sys
import threading
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "SourceCode"))
from app import app  # noqa: E402
from db import baglan  # noqa: E402
from rss import besleme_cek  # noqa: E402
from sorgular import SORGULAR  # noqa: E402

ON = "https://test.example.com/"  # test kayıtları bu adresle başlar
istemci, sonuclar = app.test_client(), []
with istemci.session_transaction() as _s:
    _s["yonetici"] = True  # yönetim testleri giriş yapılmış oturumla çalışır


def sor(sql, *p):
    with baglan() as c:
        return c.execute(sql, p).fetchone()


def gonder(yol, **form):
    istemci.get("/haber/yeni")
    with istemci.session_transaction() as s:
        form["csrf"] = s["csrf"]
    y = istemci.post(yol, data=form, follow_redirects=True)
    return y.status_code, y.get_data(as_text=True)


def haber(**degisen):
    return dict(dict(baslik="Zürafalar için deneme haberi", haber_url=ON + "1", yayin_tarihi="2026-12-01T10:00",
                     kaynak_id=21, kategori_id=1, ozet="Zürafalar hakkında deneme amaçlı kısa bir özet.",
                     gorsel_url=""), **degisen)


def test(amac, islem, beklenen):
    def sar(fonk):
        try:
            gercek, tamam = fonk()
        except Exception as e:
            gercek, tamam = f"{type(e).__name__}: {e}", False
        sonuclar.append(dict(no=len(sonuclar) + 1, amac=amac, islem=islem, beklenen=beklenen,
                             gerceklesen=gercek, durum="Başarılı" if tamam else "Başarısız"))
        print(f"{'✓' if tamam else '✗'} {len(sonuclar):2}. {amac}: {gercek}")
    return sar


def temizle():
    with baglan() as c:
        c.execute("DELETE FROM haberler WHERE haber_url LIKE %s", (ON + "%",))
        c.execute("DELETE FROM beslemeler WHERE besleme_url LIKE 'http://127.0.0.1:%%'")
        c.execute("DELETE FROM kategoriler WHERE kategori_adi LIKE 'Deneme kategorisi%%'")


def hatali_haber(mesaj, **degisen):
    once = sor("SELECT COUNT(*) n FROM haberler")["n"]
    kod, metin = gonder("/haber/yeni", **haber(**degisen))
    fark = sor("SELECT COUNT(*) n FROM haberler")["n"] - once
    var = mesaj in metin
    return f"'{mesaj}' {'gösterildi' if var else 'GÖSTERİLMEDİ'}, eklenen kayıt: {fark}", var and fark == 0


temizle()


@test("Haber ekleme (CREATE)", "Yeni haber formu geçerli bilgilerle gönderilir.", "Haber, özeti ve anahtar kelimeleri kaydedilir.")
def _():
    gonder("/haber/yeni", **haber())
    r = sor("""SELECT COUNT(DISTINCT h.haber_id) h, COUNT(DISTINCT i.haber_id) i, COUNT(hk.kelime_id) k FROM haberler h
        LEFT JOIN haber_icerikleri i USING (haber_id) LEFT JOIN haber_anahtar_kelime hk USING (haber_id) WHERE h.haber_url = %s""", ON + "1")
    return f"{r['h']} haber, {r['i']} özet, {r['k']} kelime bağı eklendi", (r["h"], r["i"]) == (1, 1) and r["k"] > 0


@test("Tekrarlanan haberin engellenmesi", "Aynı adresle ikinci kez haber eklenir.", "Uyarı gösterilir, kayıt eklenmez.")
def _():
    return hatali_haber("Bu kayıt zaten var")


@test("Zorunlu alan kontrolü", "Başlık boş bırakılarak form gönderilir.", "Uyarı gösterilir, kayıt eklenmez.")
def _():
    return hatali_haber("Başlık zorunludur.", baslik="", haber_url=ON + "2")


@test("Geçersiz (gelecek) tarih", "Yayın tarihi 10 gün sonrası girilir.", "Uyarı gösterilir, kayıt eklenmez.")
def _():
    ileri = (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%dT%H:%M")
    return hatali_haber("Yayın tarihi 2000 yılından önce veya gelecekte olamaz.", yayin_tarihi=ileri, haber_url=ON + "3")


@test("Hatalı adres girişi", "Haber adresine 'merhaba' yazılır.", "Uyarı gösterilir, kayıt eklenmez.")
def _():
    return hatali_haber("Haber adresi http:// veya https:// ile başlamalı.", haber_url="merhaba")


@test("Haber güncelleme (UPDATE)", "Eklenen haberin başlığı ve kategorisi değiştirilir.", "Yeni başlık kaydedilir, kelimeler yenilenir.")
def _():
    no = sor("SELECT haber_id FROM haberler WHERE haber_url = %s", ON + "1")["haber_id"]
    gonder(f"/haber/{no}/duzenle", **haber(baslik="Flamingolar göle döndü", ozet="", kategori_id=2))
    r = sor("""SELECT h.baslik, h.kategori_id, STRING_AGG(a.kelime, ', ' ORDER BY a.kelime) k FROM haberler h
        JOIN haber_anahtar_kelime USING (haber_id) JOIN anahtar_kelimeler a USING (kelime_id) WHERE h.haber_id = %s GROUP BY 1, 2""", no)
    return f"Başlık: {r['baslik']}; kelimeler: {r['k']}", r["kategori_id"] == 2 and "flamingolar" in r["k"] and "zürafalar" not in r["k"]


@test("Haber silme ve bağlı kayıtlar (DELETE)", "Haber bir profile kaydedilir, sonra silinir.", "Haberle birlikte tüm bağlı kayıtları da silinir.")
def _():
    no = sor("SELECT haber_id FROM haberler WHERE haber_url = %s", ON + "1")["haber_id"]
    gonder("/profil", kullanici_id=6)
    gonder(f"/haber/{no}/kaydet", islem="kaydet")
    gorundu = "Flamingolar göle döndü" in istemci.get("/kaydedilenler").get_data(as_text=True)
    once = sor("SELECT COUNT(*) n FROM kaydedilen_haberler WHERE haber_id = %s", no)["n"]
    gonder(f"/haber/{no}/sil")
    r = sor("""SELECT (SELECT COUNT(*) FROM haberler WHERE haber_id = %s) + (SELECT COUNT(*) FROM haber_anahtar_kelime WHERE haber_id = %s)
        + (SELECT COUNT(*) FROM kaydedilen_haberler WHERE haber_id = %s) n""", no, no, no)["n"]
    return (f"Silmeden önce {once} kayıtlı liste vardı (Kaydedilenler sayfasında {'göründü' if gorundu else 'GÖRÜNMEDİ'}), silince geriye {r} bağlı kayıt kaldı",
            once == 1 and r == 0 and gorundu)


@test("İlişkili kaydın korunması", "Haberleri olan 'Ekonomi' kategorisi silinmek istenir.", "Silme engellenir, uyarı gösterilir.")
def _():
    _k, metin = gonder("/yonetim/kategoriler/1/sil")
    duruyor = sor("SELECT COUNT(*) n FROM kategoriler WHERE kategori_id = 1")["n"] == 1
    return f"Kategori {'duruyor' if duruyor else 'SİLİNDİ'}, uyarı {'gösterildi' if 'Bu kayda bağlı' in metin else 'YOK'}", duruyor and "Bu kayda bağlı" in metin


@test("Yönetim ekranı ekle-güncelle-sil", "Yeni kategori eklenir, adı değiştirilir ve silinir.", "Üç işlem de başarıyla tamamlanır.")
def _():
    gonder("/yonetim/kategoriler/yeni", kategori_adi="Deneme kategorisi")
    no = sor("SELECT kategori_id FROM kategoriler WHERE kategori_adi = 'Deneme kategorisi'")["kategori_id"]
    gonder(f"/yonetim/kategoriler/{no}/duzenle", kategori_adi="Deneme kategorisi 2")
    ad = sor("SELECT kategori_adi FROM kategoriler WHERE kategori_id = %s", no)["kategori_adi"]
    gonder(f"/yonetim/kategoriler/{no}/sil")
    kalan = sor("SELECT COUNT(*) n FROM kategoriler WHERE kategori_id = %s", no)["n"]
    return f"Eklendi, adı '{ad}' oldu, silindi (kalan: {kalan})", ad.endswith("2") and kalan == 0


@test("Dinamik filtreleme", "Dashboard; Sağlık kategorisi ve Mayıs 2014 ile filtrelenir.", "Sonuç, doğrudan SQL ile sayılan değere eşittir.")
def _():
    d = istemci.get("/api/dashboard?kategori=4&bas=2014-05-01&bit=2014-05-31").get_json()["kpi"]["haber"]
    b = sor("SELECT COUNT(*) n FROM haberler WHERE kategori_id = 4 AND yayin_tarihi::date BETWEEN '2014-05-01' AND '2014-05-31'")["n"]
    return f"Dashboard: {d}, SQL: {b}", d == b > 0


@test("Boş sonuç", "Haber listesinde bulunmayan bir ifade aranır.", "Hata oluşmaz, 'haber yok' bilgisi gösterilir.")
def _():
    y = istemci.get("/haberler?ara=qqzzxxyy")
    return f"HTTP {y.status_code}, bilgi mesajı gösterildi", y.status_code == 200 and "haber yok" in y.get_data(as_text=True)


@test("SQL paneli: bütün sorgular", f"Paneldeki {len(SORGULAR)} sorgu varsayılan değerlerle çalıştırılır.", "Hepsi hatasız çalışır ve kayıt sayısı döner.")
def _():
    kotu = [q["no"] for q in SORGULAR if istemci.get(f"/api/sorgu/{q['no']}",
            query_string={p[0]: p[3] for p in q["parametreler"]}).status_code != 200]
    return f"{len(SORGULAR) - len(kotu)}/{len(SORGULAR)} sorgu çalıştı", not kotu


@test("Hatalı parametre", "1. sorguda başlangıç tarihi bitişten sonra girilir.", "Sorgu çalışmaz, uyarı gösterilir.")
def _():
    y = istemci.get("/api/sorgu/1?bas=2014-08-01&bit=2014-03-01&adet=5")
    return f"HTTP {y.status_code}: {y.get_json()['hata']}", y.status_code == 400


@test("SQL injection denemesi", "Aramaya  '; DROP TABLE haberler; --  yazılır.", "Metin olarak aranır, tablo zarar görmez.")
def _():
    once = sor("SELECT COUNT(*) n FROM haberler")["n"]
    y = istemci.get("/api/sorgu/3", query_string={"ifade": "'; DROP TABLE haberler; --"})
    return f"{y.get_json()['kayit_sayisi']} sonuç, tabloda {once} haber duruyor", y.status_code == 200 and sor("SELECT COUNT(*) n FROM haberler")["n"] == once


@test("Raporlama ve CSV indirme", "Kaynak bazında rapor CSV olarak indirilir.", "Rapordaki toplam, tablodaki haber sayısına eşittir.")
def _():
    metin = istemci.get("/raporlar?grup=kaynak&bicim=csv").get_data(as_text=True)
    toplam = sum(int(s.split(";")[1]) for s in metin.strip().splitlines()[1:])
    n = sor("SELECT COUNT(*) n FROM haberler")["n"]
    return f"CSV toplamı {toplam}, tablodaki haber {n}", toplam == n


@test("Otomatik çekim: temizleme ve tekrar kontrolü", "7 haberli yerel test RSS'i (2 geçerli, 1 saati ileri yazılmış, 1 tekrar, 1 tarihsiz, 1 gelecek tarihli, 1 başlıksız) iki kez çekilir.",
      "İlk çekimde 3, ikincide 0 haber eklenir; ileri saat şu ana çekilir; ikisi de günlüğe yazılır.")
def _():
    simdi = datetime.now(timezone.utc)
    t = lambda gun: f"<pubDate>{format_datetime(simdi + timedelta(days=gun))}</pubDate>"
    o = lambda u, b, ek: f"<item><title>{b}</title><link>{ON}{u}</link>{ek}</item>"
    xml = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Test</title>'
           + o("r1", "Leylekler &amp; göç yolu", t(-1) + '<description><![CDATA[<img src="https://test.example.com/a.jpg"/>Leyleklerin göç yolu değişti.]]></description>')
           + o("r2", "Şampiyonluk maçı oynandı", t(-1) + "<description>Karşılaşma berabere bitti.</description><image>https://test.example.com/b.jpg</image>")
           + o("r1", "Leylekler &amp; göç yolu", t(-1)) + o("r3", "Tarihi olmayan haber", "")
           + o("r4", "Gelecekten gelen haber", t(9)) + o("r5", "", t(-1)) + o("r6", "Saati ileri yazılmış haber", t(0.1)) + "</channel></rss>").encode()

    class Sunucu(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(xml)

        def log_message(self, *a):
            pass
    s = HTTPServer(("127.0.0.1", 0), Sunucu)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    with baglan() as c:
        b = c.execute("INSERT INTO beslemeler (besleme_url, kaynak_id, kategori_id, aktif) VALUES (%s, 21, 5, FALSE) RETURNING *",
                      (f"http://127.0.0.1:{s.server_port}/rss",)).fetchone()
        ilk = besleme_cek(c, b)
        # Görseli silip yeniden çekince görselin tamamlanması gerekir.
        c.execute("UPDATE haber_icerikleri SET gorsel_url = NULL WHERE haber_id = (SELECT haber_id FROM haberler WHERE haber_url = %s)", (ON + "r2",))
        iki = besleme_cek(c, b)
        i2 = c.execute("SELECT i.gorsel_url FROM haber_icerikleri i JOIN haberler USING (haber_id) WHERE haber_url = %s", (ON + "r2",)).fetchone()
        g = c.execute("SELECT COUNT(*) n FROM veri_cekme_kayitlari WHERE besleme_id = %s", (b["besleme_id"],)).fetchone()["n"]
        i = c.execute("SELECT i.* FROM haber_icerikleri i JOIN haberler USING (haber_id) WHERE haber_url = %s", (ON + "r1",)).fetchone()
        ileri = c.execute("SELECT COUNT(*) n FROM haberler WHERE haber_url = %s AND yayin_tarihi > clock_timestamp()", (ON + "r6",)).fetchone()["n"]
    s.shutdown()
    tamam = (ilk["eklenen"], iki["eklenen"], g, ileri) == (3, 0, 2, 0) and i["ozet"] == "Leyleklerin göç yolu değişti." and i["gorsel_url"].endswith("a.jpg") and i2["gorsel_url"] == "https://test.example.com/b.jpg"
    return f"İlk çekim {ilk['eklenen']}, ikinci {iki['eklenen']} haber; günlük: {g} kayıt; özetten HTML temizlendi, eksik görsel tamamlandı, ileri saat düzeltildi" + (f" HATA: {ilk['hata']}" if ilk["hata"] else ""), tamam


@test("Ulaşılamayan RSS adresi", "Kapalı bir adresten haber çekilir.", "Program çökmez, hata günlüğe 'hatali' olarak yazılır.")
def _():
    with baglan() as c:
        b = c.execute("INSERT INTO beslemeler (besleme_url, kaynak_id, kategori_id, aktif) VALUES ('http://127.0.0.1:9/yok', 21, 5, FALSE) RETURNING *").fetchone()
        besleme_cek(c, b)
        r = c.execute("SELECT durum, hata_mesaji FROM veri_cekme_kayitlari WHERE besleme_id = %s", (b["besleme_id"],)).fetchone()
    return f"Günlükte durum: {r['durum']} ({r['hata_mesaji'].split(':')[0]})", r["durum"] == "hatali"


@test("Yönetim sayfalarının korunması", "Giriş yapmadan yönetim açılır, haber silinmek istenir ve yanlış şifre girilir.",
      "Girişe yönlendirilir, silme ve yanlış şifre reddedilir.")
def _():
    misafir = app.test_client()
    y = misafir.get("/yonetim/kaynaklar")
    misafir.get("/giris")
    with misafir.session_transaction() as s:
        jeton = s["csrf"]
    sil = misafir.post("/haber/1/sil", data={"csrf": jeton}).status_code
    yanlis = misafir.post("/giris", data={"csrf": jeton, "sifre": "kesinlikle-yanlis-sifre"}).status_code
    duruyor = sor("SELECT COUNT(*) n FROM haberler WHERE haber_id = 1")["n"]
    return (f"Yönetim: HTTP {y.status_code} ({y.location.split('?')[0]}), silme: HTTP {sil}, yanlış şifre: HTTP {yanlis}",
            y.status_code == 302 and "/giris" in y.location and (sil, yanlis, duruyor) == (403, 401, 1))


@test("Türkçe harfe duyarsız arama", "'İstanbul Şampiyonu Işık' başlıklı haber eklenir; 'istanbul sampiyonu ISIK' aranır.", "Haber bulunur.")
def _():
    gonder("/haber/yeni", **haber(baslik="İstanbul Şampiyonu Işık", haber_url=ON + "t1", ozet=""))
    bulundu = "İstanbul Şampiyonu Işık" in istemci.get("/haberler", query_string={"ara": "istanbul sampiyonu ISIK"}).get_data(as_text=True)
    n = istemci.get("/api/dashboard", query_string={"kelime": "sampiyonu isik"}).get_json()["kpi"]["haber"]
    return f"Listede {'bulundu' if bulundu else 'BULUNAMADI'}, kelime filtresi: {n} haber", bulundu and n >= 1


@test("Filtre seçeneklerinin uyumu", "Dashboard'da ülke olarak Türkiye seçilir.", "İngiliz kaynağı Reuters 0 haberle kapanır; kaynakların toplamı sonuca eşittir.")
def _():
    j = istemci.get("/api/dashboard?ulke=1").get_json()
    k = {x["ad"]: x["n"] for x in j["secenek"]["kaynak"]}
    return f"Reuters: {k['Reuters']}, kaynakların toplamı: {sum(k.values())}, sonuç: {j['kpi']['haber']}", k["Reuters"] == 0 and sum(k.values()) == j["kpi"]["haber"]


temizle()
with baglan() as c:  # testlerin eklediği, hiçbir haberde geçmeyen kelimeleri sil
    c.execute("""DELETE FROM anahtar_kelimeler a WHERE kelime = ANY(%s) AND NOT EXISTS
        (SELECT 1 FROM haber_anahtar_kelime hk WHERE hk.kelime_id = a.kelime_id)""",
              ("leylekler göç yolu şampiyonluk maçı oynandı değişti leyleklerin saati ileri yazılmış istanbul şampiyonu ışık".split(),))
(KOK / "Data" / "test_sonuclari.json").write_text(json.dumps(sonuclar, ensure_ascii=False, indent=1), encoding="utf-8")
basarili = sum(s["durum"] == "Başarılı" for s in sonuclar)
print(f"\n{basarili}/{len(sonuclar)} test başarılı.")
sys.exit(basarili != len(sonuclar))
