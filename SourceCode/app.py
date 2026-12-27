"""Haber Analizi web uygulaması.   Çalıştırma: python SourceCode/app.py"""
import csv
import hmac
import io
import os
import secrets
import time
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import psycopg
from flask import (Flask, Response, abort, flash, jsonify, redirect, render_template,
                   request, session, url_for)

import islemler
from db import baglan, env_ekle
from islemler import TABLOLAR, calistir
from metin import katla, katla_sql, kucult, like_kacis
from rss import hepsini_cek
from sorgular import BAS, BIT, SORGULAR

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET") or secrets.token_hex(32)
app.json.ensure_ascii = False
ISTANBUL = ZoneInfo("Europe/Istanbul")
SAYFA_BOYU = 25


# ================= Yardımcılar =================
# Yalnızca yöneticinin girebildiği sayfalar (fonksiyon adları)
YONETICI_SAYFALARI = {"haber_form", "haber_sil", "yonetim", "yonetim_form", "yonetim_sil",
                      "veri_cekme", "veri_cekme_calistir", "besleme_durum"}
AYLAR = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
GUNLER = "Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar".split()
denemeler = {"sayi": 0, "kilit": 0.0}  # art arda yanlış şifre denemelerini sınırlar


@app.before_request
def yonetici_kontrol():
    if request.endpoint in YONETICI_SAYFALARI and not session.get("yonetici"):
        if request.method == "POST":
            abort(403, "Bu işlem için yönetici girişi gerekir.")
        return redirect(url_for("giris", sonra=request.full_path.rstrip("?")))


@app.before_request
def csrf_kontrol():
    """Başka bir sitenin bizim adımıza form göndermesini engeller."""
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
        abort(400, "Form süresi dolmuş. Sayfayı yenileyip tekrar deneyin.")


@app.context_processor
def ortak():
    return dict(csrf=session.get("csrf"), TABLOLAR=TABLOLAR, yonetici=session.get("yonetici"),
                bugun=bugun_yaz())


def bugun_yaz():
    b = datetime.now(ISTANBUL)
    return f"{b.day} {AYLAR[b.month - 1]} {b.year}, {GUNLER[b.weekday()]}"


@app.template_filter("tarih")
def tarih_yaz(d, bicim="%d.%m.%Y %H:%M"):
    return d.strftime(bicim) if d else "—"


@app.template_filter("sayi")
def sayi_yaz(n):
    return f"{n:,}".replace(",", ".")


# Veritabanı kısıtı -> kullanıcının anlayacağı mesaj
KISIT = {
    "ck_haber_baslik": "Başlık en az 5 karakter olmalı.",
    "ck_haber_url": "Haber adresi http:// veya https:// ile başlamalı.",
    "ck_haber_tarih": "Yayın tarihi 2000 yılından önce veya gelecekte olamaz.",
    "ck_ozet": "Özet en az 10 karakter olmalı.",
    "ck_gorsel": "Görsel adresi http:// veya https:// ile başlamalı.",
    "ck_kaynak_web": "Web adresi http:// veya https:// ile başlamalı.",
    "ck_besleme_url": "RSS adresi http:// veya https:// ile başlamalı.",
    "ck_kategori_adi": "Kategori adı en az 2 karakter olmalı.",
    "ck_kelime": "Kelime en az 2 karakter olmalı.",
    "ck_eposta": "E-posta adresi geçersiz.",
    "ck_rol": "Geçersiz rol.",
    "ck_ulke_kodu": "Ülke kodu 2 büyük harf olmalı (örnek: TR).",
    "ck_dil_kodu": "Dil kodu 2 küçük harf olmalı (örnek: tr).",
    "ck_gecis": "Geçiş sayısı 0'dan büyük olmalı.",
}


def hata_mesaji(e):
    if isinstance(e, psycopg.errors.UniqueViolation):
        return "Bu kayıt zaten var. Aynı kayıt iki kez eklenemez."
    if isinstance(e, (psycopg.errors.ForeignKeyViolation, psycopg.errors.RestrictViolation)):
        return "Bu kayda bağlı başka kayıtlar var (veya seçilen kayıt yok). İşlem yapılmadı."
    if isinstance(e, psycopg.errors.CheckViolation):
        return KISIT.get(e.diag.constraint_name, "Girilen değer kurallara uymuyor.")
    if isinstance(e, psycopg.errors.NotNullViolation):
        return "Zorunlu alanlar boş bırakılamaz."
    if isinstance(e, psycopg.errors.StringDataRightTruncation):
        return "Girilen metin çok uzun."
    if isinstance(e, psycopg.DataError):
        return "Girilen değer geçersiz (tarih veya sayı biçimini kontrol edin)."
    return "Beklenmeyen bir veritabanı hatası oluştu."


@app.errorhandler(psycopg.OperationalError)
def baglanti_hatasi(e):
    app.logger.error(e)
    return render_template("hata.html", baslik="Veritabanına ulaşılamadı",
                           mesaj="PostgreSQL çalışıyor mu? .env dosyasındaki şifre doğru mu? "
                                 "Kurulum için: python Scripts/kurulum.py"), 503


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
def istek_hatasi(e):
    mesaj = "Aradığınız sayfa veya kayıt bulunamadı." if e.code == 404 else e.description
    if request.path.startswith("/api/"):
        return jsonify(hata=mesaj), e.code
    return render_template("hata.html", baslik=f"Hata {e.code}", mesaj=mesaj), e.code


def tarih_oku(metin, ad):
    try:
        t = date.fromisoformat(metin)
    except ValueError:
        abort(400, f"{ad} geçersiz: {metin}")
    if not 2000 <= t.year <= 2100:
        abort(400, f"{ad} 2000 ile 2100 yılları arasında olmalı.")
    return t


def tam_sayi(metin, ad):
    try:
        n = int(metin)
        if not -2**31 <= n < 2**31:
            raise ValueError
        return n
    except ValueError:
        abort(400, f"{ad} sayı olmalı.")


SECMELI = {"kategori": "h.kategori_id", "kaynak": "h.kaynak_id", "ulke": "k.ulke_id", "dil": "k.dil_id"}


def filtre_kur(a, haric=None):
    """Adres çubuğundaki filtrelerden parametreli WHERE koşulu üretir. haric: atlanacak filtre."""
    kosul, deger = [], {}
    # Saat dilimi yüzünden gün kaymasın diye tarih, Türkiye saatiyle güne çevrilip karşılaştırılır.
    if a.get("bas"):
        kosul.append("h.yayin_tarihi::date >= %(bas)s"); deger["bas"] = tarih_oku(a["bas"], "Başlangıç tarihi")
    if a.get("bit"):
        kosul.append("h.yayin_tarihi::date <= %(bit)s"); deger["bit"] = tarih_oku(a["bit"], "Bitiş tarihi")
    if deger.get("bas") and deger.get("bit") and deger["bas"] > deger["bit"]:
        abort(400, "Başlangıç tarihi bitiş tarihinden sonra olamaz.")
    for ad, sutun in SECMELI.items():
        if a.get(ad) and ad != haric:
            kosul.append(f"{sutun} = %({ad})s"); deger[ad] = tam_sayi(a[ad], ad.capitalize())
    # Birden fazla kelime yazılırsa hepsi aranır: "yapay zeka" -> yapay VE zeka
    for i, k in enumerate(katla(a.get("kelime", "")).split()[:6]):
        kosul.append(f"""EXISTS (SELECT 1 FROM haber_anahtar_kelime x
            JOIN anahtar_kelimeler y ON y.kelime_id = x.kelime_id
            WHERE x.haber_id = h.haber_id AND {katla_sql('y.kelime')} LIKE %(kelime{i})s)""")
        deger[f"kelime{i}"] = like_kacis(k) + "%"
    for i, k in enumerate(katla(a.get("ara", "")).split()[:6]):
        kosul.append(f"""({katla_sql('h.baslik')} LIKE %(ara{i})s OR EXISTS (SELECT 1 FROM haber_icerikleri i
            WHERE i.haber_id = h.haber_id AND {katla_sql('i.ozet')} LIKE %(ara{i})s))""")
        deger[f"ara{i}"] = f"%{like_kacis(k)}%"
    return (" AND ".join(kosul) or "TRUE"), deger


TEMEL = """FROM haberler h
JOIN kaynaklar k   ON k.kaynak_id   = h.kaynak_id
JOIN ulkeler u     ON u.ulke_id     = k.ulke_id
JOIN kategoriler c ON c.kategori_id = h.kategori_id
WHERE """


def secenekler(conn):
    al = lambda t, pk, ad: conn.execute(f"SELECT {pk} AS id, {ad} AS ad FROM {t} ORDER BY {ad}").fetchall()
    return dict(kategoriler=al("kategoriler", "kategori_id", "kategori_adi"),
                kaynaklar=al("kaynaklar", "kaynak_id", "kaynak_adi"),
                ulkeler=al("ulkeler", "ulke_id", "ulke_adi"), diller=al("diller", "dil_id", "dil_adi"))


def filtre_secenek(conn, a):
    """Filtre kutularının seçenekleri. n: diğer filtrelere göre o seçenekte kaç haber var?

    n = 0 olanlar ekranda seçilemez; böylece "Türkiye + Reuters" gibi boş sonuç verecek
    birleşimler baştan engellenir.
    """
    sonuc = {}
    for ad, (tablo, pk, isim) in {"kategori": ("kategoriler", "kategori_id", "kategori_adi"),
                                  "kaynak": ("kaynaklar", "kaynak_id", "kaynak_adi"),
                                  "ulke": ("ulkeler", "ulke_id", "ulke_adi"),
                                  "dil": ("diller", "dil_id", "dil_adi")}.items():
        w, p = filtre_kur(a, haric=ad)
        sonuc[ad] = conn.execute(f"""SELECT t.{pk} AS id, t.{isim} AS ad, COALESCE(s.n, 0) AS n FROM {tablo} t
            LEFT JOIN (SELECT {SECMELI[ad]} AS id, COUNT(*) AS n {TEMEL}{w} GROUP BY 1) s ON s.id = t.{pk}
            ORDER BY t.{isim}""", p).fetchall()
    return sonuc


def veri_donemleri(conn):
    """Haber bulunan yıllar ve bu yıllardaki ilk-son tarih (filtrelerin altında gösterilir)."""
    return conn.execute("""SELECT MIN(yayin_tarihi)::date AS ilk, MAX(yayin_tarihi)::date AS son, COUNT(*) AS n
        FROM haberler GROUP BY EXTRACT(YEAR FROM yayin_tarihi) ORDER BY 1""").fetchall()


# ================= Yönetici girişi =================
def yerel_adres(adres, yedek):
    """İşlemden sonra yalnızca kendi sitemizdeki bir sayfaya dönülür."""
    return adres if adres.startswith("/") and not adres.startswith(("//", "/\\")) else yedek


@app.route("/giris", methods=["GET", "POST"])
def giris():
    sonra = yerel_adres(request.values.get("sonra", ""), url_for("yonetim_ana"))
    if session.get("yonetici"):
        return redirect(sonra)
    kod = 200
    if request.method == "POST":
        kod, sifre = 401, os.getenv("YONETICI_SIFRESI", "")
        kalan = int(denemeler["kilit"] - time.monotonic()) + 1
        if denemeler["kilit"] > time.monotonic():
            flash(f"Çok fazla yanlış deneme yapıldı. {kalan} saniye sonra tekrar deneyin.", "danger")
        elif not sifre:
            flash("Yönetici şifresi belirlenmemiş. Siteyi terminalden başlatınca sorulur.", "danger")
        elif hmac.compare_digest(request.form.get("sifre", "").encode(), sifre.encode()):
            denemeler.update(sayi=0, kilit=0.0)
            session["yonetici"] = True
            return redirect(sonra)
        else:
            denemeler["sayi"] += 1
            if denemeler["sayi"] >= 5:
                denemeler.update(sayi=0, kilit=time.monotonic() + 60)
            flash("Şifre yanlış.", "danger")
    return render_template("giris.html", sonra=sonra), kod


@app.post("/cikis")
def cikis():
    session.pop("yonetici", None)
    flash("Yönetimden çıkıldı.", "success")
    return redirect(url_for("ana_sayfa"))


@app.get("/yonetim")
def yonetim_ana():
    if not session.get("yonetici"):
        return redirect(url_for("giris", sonra="/yonetim"))
    with baglan() as conn:
        # Tablo adları TABLOLAR listesinden gelir, kullanıcıdan gelmez.
        sayilar = {t: conn.execute(f"SELECT COUNT(*) AS n FROM {t}").fetchone()["n"] for t in TABLOLAR}
        son = conn.execute("SELECT MAX(bitis) AS t FROM veri_cekme_kayitlari").fetchone()["t"]
    return render_template("yonetim_ana.html", sayilar=sayilar, son=son)


# ================= Ana sayfa (gazete görünümü) =================
@app.get("/")
def ana_sayfa():
    kategori = request.args.get("kategori")
    p = {"kategori": tam_sayi(kategori, "Kategori") if kategori else None}
    with baglan() as conn:
        # Yalnızca haberi olan kategoriler sekme olarak gösterilir.
        sekmeler = conn.execute("""SELECT c.kategori_id, c.kategori_adi FROM kategoriler c
            WHERE EXISTS (SELECT 1 FROM haberler h WHERE h.kategori_id = c.kategori_id)
            ORDER BY c.kategori_id""").fetchall()
        secili = next((s for s in sekmeler if s["kategori_id"] == p["kategori"]), None)
        if kategori and not secili:
            abort(404)
        satirlar = conn.execute("""SELECT * FROM vw_haber_detay
            WHERE %(kategori)s::int IS NULL OR kategori_id = %(kategori)s
            ORDER BY yayin_tarihi DESC, haber_id DESC LIMIT 24""", p).fetchall()
        # En yeni haberden geriye doğru 7 günün en sık kelimeleri
        kelimeler = conn.execute("""WITH secilen AS (
                SELECT haber_id, yayin_tarihi FROM haberler
                WHERE %(kategori)s::int IS NULL OR kategori_id = %(kategori)s)
            SELECT a.kelime, COUNT(*) AS n FROM secilen s
            JOIN haber_anahtar_kelime hk ON hk.haber_id = s.haber_id
            JOIN anahtar_kelimeler a ON a.kelime_id = hk.kelime_id
            WHERE s.yayin_tarihi > (SELECT MAX(yayin_tarihi) FROM secilen) - INTERVAL '7 days'
            GROUP BY a.kelime ORDER BY n DESC, a.kelime LIMIT 5""", p).fetchall()
    # Görseli olan haberler üst bölüme alınır. İlk haber manşettir; sonraki her haber o an en kısa
    # olan sütuna konur, böylece görselli ve görselsiz haberler karışınca sütunlar dengeli kalır.
    satirlar.sort(key=lambda h: not h["gorsel_url"])
    ust, diger = satirlar[:12], sorted(satirlar[12:], key=lambda h: h["yayin_tarihi"], reverse=True)
    boy = lambda h: (330 if h["gorsel_url"] else 110) + len(h["baslik"]) // 30 * 25  # yaklaşık piksel
    sutunlar, yukseklik = ([], ust[:1], []), [300, sum(boy(h) + 200 for h in ust[:1]), 0]
    for h in ust[1:]:
        i = yukseklik.index(min(yukseklik))
        sutunlar[i].append(h)
        yukseklik[i] += boy(h)
    sol, orta, sag = sutunlar
    return render_template("ana_sayfa.html", sekmeler=sekmeler, secili=secili, kelimeler=kelimeler,
                           manset=orta[:1], sol=sol, orta=orta[1:], sag=sag, diger=diger)


# ================= Dashboard =================
@app.get("/dashboard")
def dashboard():
    with baglan() as conn:
        # Adreste geçersiz filtre varsa sayfa yine açılır, uyarıyı grafikleri yükleyen istek gösterir.
        return render_template("dashboard.html", s=filtre_secenek(conn, {}), donemler=veri_donemleri(conn))


@app.get("/api/dashboard")
def dashboard_veri():
    w, p = filtre_kur(request.args)
    with baglan() as conn:
        q = lambda sql: conn.execute(sql, p).fetchall()
        kpi = q(f"""SELECT COUNT(*) AS haber, COUNT(DISTINCT h.kaynak_id) AS kaynak,
            COUNT(DISTINCT h.kategori_id) AS kategori, COUNT(DISTINCT k.ulke_id) AS ulke,
            MIN(h.yayin_tarihi)::date AS ilk, MAX(h.yayin_tarihi)::date AS son {TEMEL}{w}""")[0]
        kpi["kelime"] = q(f"""SELECT COUNT(DISTINCT hk.kelime_id) AS n FROM haber_anahtar_kelime hk
            WHERE hk.haber_id IN (SELECT h.haber_id {TEMEL}{w})""")[0]["n"]
        gunluk = bool(kpi["ilk"]) and (kpi["son"] - kpi["ilk"]).days <= 62
        birim, adim, bicim = ("day", "1 day", "DD.MM.YYYY") if gunluk else ("month", "1 month", "YYYY-MM")
        # Dönemler arasında haber olmayan boşluk varsa çizgi kopar (yanıltıcı düz çizgi çizilmez).
        zaman = q(f"""WITH t AS (SELECT date_trunc('{birim}', h.yayin_tarihi) AS d, COUNT(*) AS n {TEMEL}{w} GROUP BY 1)
            SELECT TO_CHAR(d, '{bicim}') AS etiket, n, d::date::text AS bas,
                   (d + INTERVAL '{adim}' - INTERVAL '1 day')::date::text AS bit,
                   COALESCE(LAG(d) OVER (ORDER BY d) < d - INTERVAL '{adim}', FALSE) AS bosluk
            FROM t ORDER BY d""")
        kategori = q(f"SELECT c.kategori_id AS id, c.kategori_adi AS ad, COUNT(*) AS n {TEMEL}{w} GROUP BY 1, 2 ORDER BY n DESC")
        kaynak = q(f"SELECT k.kaynak_id AS id, k.kaynak_adi AS ad, COUNT(*) AS n {TEMEL}{w} GROUP BY 1, 2 ORDER BY n DESC, ad LIMIT 10")
        kelime = q(f"""SELECT a.kelime AS ad, COUNT(*) AS n FROM haber_anahtar_kelime hk
            JOIN anahtar_kelimeler a ON a.kelime_id = hk.kelime_id
            WHERE hk.haber_id IN (SELECT h.haber_id {TEMEL}{w}) GROUP BY a.kelime ORDER BY n DESC, ad LIMIT 15""")
        ulke = q(f"SELECT u.ulke_id AS id, u.ulke_adi AS ad, COUNT(*) AS n {TEMEL}{w} GROUP BY 1, 2 ORDER BY n DESC, ad")
        isi = q(f"""SELECT EXTRACT(ISODOW FROM h.yayin_tarihi)::int AS gun, EXTRACT(HOUR FROM h.yayin_tarihi)::int AS saat,
            COUNT(*) AS n {TEMEL}{w} GROUP BY 1, 2""")
        uzunluk = q(f"SELECT LENGTH(h.baslik) / 10 * 10 AS bas, COUNT(*) AS n {TEMEL}{w} GROUP BY 1 ORDER BY 1")
        ulke_kat = q(f"""SELECT u.ulke_adi AS ulke, c.kategori_id AS id, c.kategori_adi AS kategori, COUNT(*) AS n
            {TEMEL}{w} GROUP BY 1, 2, 3""")
        secenek = filtre_secenek(conn, request.args)
    for k in ("ilk", "son"):
        kpi[k] = kpi[k].strftime("%d.%m.%Y") if kpi[k] else None
    return jsonify(kpi=kpi, lider=kaynak[0]["ad"] if kaynak else None, zaman=zaman, gunluk=gunluk,
                   kategori=kategori, kaynak=kaynak, kelime=kelime, ulke=ulke, isi=isi,
                   uzunluk=uzunluk, ulke_kategori=ulke_kat, secenek=secenek)


# ================= Haberler (CRUD) =================
SIRALAMA = {"yeni": "h.yayin_tarihi DESC, h.haber_id DESC", "eski": "h.yayin_tarihi, h.haber_id",
            "baslik": "h.baslik, h.haber_id", "kaynak": "k.kaynak_adi, h.yayin_tarihi DESC"}


@app.get("/haberler")
def haberler():
    w, p = filtre_kur(request.args)
    sirala = request.args.get("sirala", "yeni")
    sirala = sirala if sirala in SIRALAMA else "yeni"
    with baglan() as conn:
        toplam = conn.execute(f"SELECT COUNT(*) AS n {TEMEL}{w}", p).fetchone()["n"]
        sayfa_sayisi = max(1, -(-toplam // SAYFA_BOYU))
        sayfa = min(max(1, tam_sayi(request.args.get("sayfa") or "1", "Sayfa")), sayfa_sayisi)
        satirlar = conn.execute(
            f"""SELECT h.haber_id, h.baslik, h.haber_url, h.yayin_tarihi, k.kaynak_adi, c.kategori_adi,
                (SELECT i.gorsel_url FROM haber_icerikleri i WHERE i.haber_id = h.haber_id) AS gorsel_url
            {TEMEL}{w} ORDER BY {SIRALAMA[sirala]} LIMIT {SAYFA_BOYU} OFFSET {(sayfa - 1) * SAYFA_BOYU}""", p).fetchall()
        filtre = {k: v for k, v in request.args.items() if v and k != "sayfa"}
        return render_template("haberler.html", satirlar=satirlar, toplam=toplam, sayfa=sayfa, filtre=filtre,
                               sayfa_sayisi=sayfa_sayisi, s=filtre_secenek(conn, request.args), sirala=sirala,
                               donemler=veri_donemleri(conn))


def haber_bul(conn, haber_id):
    h = conn.execute("SELECT * FROM vw_haber_detay WHERE haber_id = %s", (haber_id,)).fetchone()
    return h or abort(404)


def haber_formu():
    """Formu okur, zorunlu alanları ve biçimleri kontrol eder."""
    f = {k: request.form.get(k, "").strip() for k in
         ("baslik", "haber_url", "yayin_tarihi", "kaynak_id", "kategori_id", "ozet", "gorsel_url")}
    hatalar = [f"{ad} zorunludur." for k, ad in (("baslik", "Başlık"), ("haber_url", "Haber adresi"),
               ("yayin_tarihi", "Yayın tarihi"), ("kaynak_id", "Kaynak"), ("kategori_id", "Kategori")) if not f[k]]
    veri = dict(f, gorsel_url=f["gorsel_url"] or None)
    if f["gorsel_url"] and not f["ozet"]:
        hatalar.append("Görsel eklemek için özet de yazılmalı.")
    if f["yayin_tarihi"]:
        try:
            veri["yayin_tarihi"] = datetime.fromisoformat(f["yayin_tarihi"]).replace(tzinfo=ISTANBUL)
        except ValueError:
            hatalar.append("Yayın tarihi geçersiz.")
    for k, ad in (("kaynak_id", "Kaynak"), ("kategori_id", "Kategori")):
        if f[k] and not f[k].isdecimal():
            hatalar.append(f"{ad} seçimi geçersiz.")
    return f, veri, hatalar


@app.route("/haber/yeni", methods=["GET", "POST"])
@app.route("/haber/<int:haber_id>/duzenle", methods=["GET", "POST"])
def haber_form(haber_id=None):
    f, kod = {}, 200
    with baglan() as conn:
        if haber_id:
            f = haber_bul(conn, haber_id)
            f["yayin_tarihi"] = f["yayin_tarihi"].strftime("%Y-%m-%dT%H:%M")
        s = secenekler(conn)
        if request.method == "POST":
            f, veri, hatalar = haber_formu()
            if not hatalar:
                try:
                    with conn.transaction():
                        if haber_id:
                            islemler.haber_guncelle(conn, haber_id, **veri)
                            flash("Haber güncellendi.", "success")
                        else:
                            haber_id = islemler.haber_ekle(conn, **veri)
                            if haber_id is None:
                                raise psycopg.errors.UniqueViolation
                            flash("Haber eklendi. Anahtar kelimeleri otomatik çıkarıldı.", "success")
                    return redirect(url_for("haber_detay", haber_id=haber_id))
                except (psycopg.IntegrityError, psycopg.DataError) as e:
                    hatalar = [hata_mesaji(e)]
            for h in hatalar:
                flash(h, "danger")
            kod = 422
    return render_template("haber_form.html", f=f, s=s, haber_id=haber_id), kod


@app.get("/haber/<int:haber_id>")
def haber_detay(haber_id):
    with baglan() as conn:
        h = haber_bul(conn, haber_id)
        kelimeler = conn.execute("""SELECT a.kelime, hk.gecis_sayisi FROM haber_anahtar_kelime hk
            JOIN anahtar_kelimeler a ON a.kelime_id = hk.kelime_id
            WHERE hk.haber_id = %s ORDER BY hk.gecis_sayisi DESC, a.kelime""", (haber_id,)).fetchall()
        # Benzer haber: en çok ortak anahtar kelimesi olanlar
        benzer = conn.execute("""SELECT h.haber_id, h.baslik, k.kaynak_adi, COUNT(*) AS ortak
            FROM haber_anahtar_kelime x JOIN haber_anahtar_kelime y ON y.kelime_id = x.kelime_id AND y.haber_id <> x.haber_id
            JOIN haberler h ON h.haber_id = y.haber_id JOIN kaynaklar k ON k.kaynak_id = h.kaynak_id
            WHERE x.haber_id = %s GROUP BY h.haber_id, k.kaynak_adi HAVING COUNT(*) >= 2
            ORDER BY ortak DESC, h.haber_id LIMIT 5""", (haber_id,)).fetchall()
        profil = profil_bul(conn)
        kayitli = bool(profil and conn.execute(
            "SELECT 1 FROM kaydedilen_haberler WHERE kullanici_id = %s AND haber_id = %s",
            (profil["kullanici_id"], haber_id)).fetchone())
    return render_template("haber_detay.html", h=h, kelimeler=kelimeler, benzer=benzer, profil=profil, kayitli=kayitli)


@app.post("/haber/<int:haber_id>/sil")
def haber_sil(haber_id):
    with baglan() as conn:
        if not islemler.haber_sil(conn, haber_id):
            abort(404)
    flash("Haber ve ona bağlı özet, kelime bağı ve kayıtlar silindi.", "success")
    return redirect(url_for("haberler"))


# ================= Kaydedilenler =================
def profil_bul(conn):
    """Okuyucunun seçtiği profil (şifresiz örnek kullanıcı). Seçilmediyse None."""
    return conn.execute("SELECT kullanici_id, kullanici_adi FROM kullanicilar WHERE kullanici_id = %s",
                        (session.get("profil"),)).fetchone()


@app.get("/kaydedilenler")
def kaydedilenler():
    with baglan() as conn:
        profil = profil_bul(conn)
        profiller = conn.execute("""SELECT ku.kullanici_id, ku.kullanici_adi, COUNT(kh.haber_id) AS n
            FROM kullanicilar ku LEFT JOIN kaydedilen_haberler kh ON kh.kullanici_id = ku.kullanici_id
            GROUP BY ku.kullanici_id ORDER BY ku.kullanici_adi""").fetchall()
        satirlar = conn.execute("""SELECT d.haber_id, d.baslik, d.kaynak_adi, d.kategori_id, d.kategori_adi,
                d.yayin_tarihi, kh.kaydetme_tarihi
            FROM kaydedilen_haberler kh JOIN vw_haber_detay d ON d.haber_id = kh.haber_id
            WHERE kh.kullanici_id = %s ORDER BY kh.kaydetme_tarihi DESC""",
                                (profil["kullanici_id"],)).fetchall() if profil else []
    return render_template("kaydedilenler.html", profil=profil, profiller=profiller, satirlar=satirlar,
                           sonra=yerel_adres(request.args.get("sonra", ""), url_for("kaydedilenler")))


@app.post("/profil")
def profil_sec():
    k = tam_sayi(request.form.get("kullanici_id", ""), "Profil")
    with baglan() as conn:
        if not conn.execute("SELECT 1 FROM kullanicilar WHERE kullanici_id = %s", (k,)).fetchone():
            abort(400, "Böyle bir profil yok.")
    session["profil"] = k
    return redirect(yerel_adres(request.form.get("sonra", ""), url_for("kaydedilenler")))


@app.post("/haber/<int:haber_id>/kaydet")
def haber_kaydet(haber_id):
    donus = yerel_adres(request.form.get("sonra", ""), url_for("haber_detay", haber_id=haber_id))
    try:
        with baglan() as conn:
            profil = profil_bul(conn)
            if not profil:
                return redirect(url_for("kaydedilenler", sonra=donus))
            if request.form.get("islem") == "cikar":
                calistir(conn, "kayit_sil", kullanici_id=profil["kullanici_id"], haber_id=haber_id)
                flash("Haber kaydedilenlerden çıkarıldı.", "success")
            else:
                n = calistir(conn, "haber_kaydet", kullanici_id=profil["kullanici_id"], haber_id=haber_id).rowcount
                flash(*(("Haber kaydedildi.", "success") if n else ("Bu haber zaten kayıtlı.", "warning")))
    except psycopg.IntegrityError as e:
        flash(hata_mesaji(e), "danger")
    return redirect(donus)


# ================= Yönetim (diğer tabloların CRUD'u) =================
def tablo_bul(tablo):
    return TABLOLAR.get(tablo) or abort(404)


def fk_secenek(conn, t):
    return {s: conn.execute(f"SELECT {TABLOLAR[b[0]]['pk']} AS id, {b[1]} AS ad FROM {b[0]} ORDER BY {b[1]}").fetchall()
            for s, (_, tur, b) in t["sutunlar"].items() if tur == "fk"}


@app.get("/yonetim/<tablo>")
def yonetim(tablo):
    t = tablo_bul(tablo)
    ara, ilk = request.args.get("ara", "").strip(), next(iter(t["sutunlar"]))
    alan, join = ["t.*"], ""
    for s, (_, tur, b) in t["sutunlar"].items():
        if tur == "fk":
            join += f" JOIN {b[0]} {b[0]} ON {b[0]}.{TABLOLAR[b[0]]['pk']} = t.{s}"
            alan.append(f"{b[0]}.{b[1]} AS {s}_ad")
    with baglan() as conn:
        w = f" WHERE LOWER(t.{ilk}) LIKE '%%' || LOWER(%(ara)s) || '%%'"
        toplam = conn.execute(f"SELECT COUNT(*) AS n FROM {tablo} t{w}", {"ara": ara}).fetchone()["n"]
        satirlar = conn.execute(f"SELECT {', '.join(alan)} FROM {tablo} t{join}{w} ORDER BY t.{ilk} LIMIT 200",
                                {"ara": ara}).fetchall()
    return render_template("yonetim.html", tablo=tablo, t=t, satirlar=satirlar, toplam=toplam, ara=ara)


@app.route("/yonetim/<tablo>/yeni", methods=["GET", "POST"])
@app.route("/yonetim/<tablo>/<int:kayit>/duzenle", methods=["GET", "POST"])
def yonetim_form(tablo, kayit=None):
    t, f, kod = tablo_bul(tablo), {"aktif": True}, 200
    with baglan() as conn:
        if kayit:
            f = conn.execute(f"SELECT * FROM {tablo} WHERE {t['pk']} = %s", (kayit,)).fetchone() or abort(404)
        if request.method == "POST":
            f, hatalar = {}, []
            for s, (ad, tur, _) in t["sutunlar"].items():
                deger = request.form.get(s, "").strip()
                if tur == "bool":
                    f[s] = deger == "1"
                    continue
                if not deger:
                    hatalar.append(f"{ad} zorunludur.")
                elif tur == "fk" and not deger.isdecimal():
                    hatalar.append(f"{ad} seçimi geçersiz.")
                f[s] = kucult(deger) if s == "kelime" else deger
            if not hatalar:
                try:
                    with conn.transaction():
                        conn.execute(islemler.guncelle_sql(tablo) if kayit else islemler.ekle_sql(tablo),
                                     dict(f, id=kayit))
                    flash(f"{t['tekil']} {'güncellendi' if kayit else 'eklendi'}.", "success")
                    return redirect(url_for("yonetim", tablo=tablo))
                except (psycopg.IntegrityError, psycopg.DataError) as e:
                    hatalar = [hata_mesaji(e)]
            for h in hatalar:
                flash(h, "danger")
            kod = 422
        return render_template("yonetim_form.html", tablo=tablo, t=t, f=f, kayit=kayit, fk=fk_secenek(conn, t)), kod


@app.post("/yonetim/<tablo>/<int:kayit>/sil")
def yonetim_sil(tablo, kayit):
    t = tablo_bul(tablo)
    try:
        with baglan() as conn:
            n = conn.execute(islemler.sil_sql(tablo), {"id": kayit}).rowcount
        flash(*((f"{t['tekil']} silindi.", "success") if n else ("Kayıt bulunamadı.", "warning")))
    except psycopg.IntegrityError as e:
        flash(hata_mesaji(e), "danger")
    return redirect(url_for("yonetim", tablo=tablo))


# ================= Otomatik veri çekme =================
@app.get("/veri-cekme")
def veri_cekme():
    with baglan() as conn:
        beslemeler = conn.execute("""SELECT b.*, k.kaynak_adi, c.kategori_adi FROM beslemeler b
            JOIN kaynaklar k ON k.kaynak_id = b.kaynak_id JOIN kategoriler c ON c.kategori_id = b.kategori_id
            ORDER BY k.kaynak_adi, c.kategori_adi""").fetchall()
        gunluk = conn.execute("""SELECT v.*, k.kaynak_adi, c.kategori_adi FROM veri_cekme_kayitlari v
            JOIN beslemeler b ON b.besleme_id = v.besleme_id JOIN kaynaklar k ON k.kaynak_id = b.kaynak_id
            JOIN kategoriler c ON c.kategori_id = b.kategori_id ORDER BY v.cekme_id DESC LIMIT 50""").fetchall()
    return render_template("veri_cekme.html", beslemeler=beslemeler, gunluk=gunluk)


@app.post("/veri-cekme/calistir")
def veri_cekme_calistir():
    with baglan() as conn:
        sonuc = hepsini_cek(conn)
    yeni, hatali = sum(s["eklenen"] for s in sonuc), sum(bool(s["hata"]) for s in sonuc)
    flash(f"{len(sonuc)} adres denendi: {yeni} yeni haber eklendi, {hatali} adreste hata oldu.",
          "warning" if hatali or not sonuc else "success")
    return redirect(url_for("veri_cekme"))


@app.post("/veri-cekme/<int:besleme_id>/durum")
def besleme_durum(besleme_id):
    with baglan() as conn:
        if not calistir(conn, "besleme_durum", besleme_id=besleme_id).rowcount:
            abort(404)
    flash("RSS adresinin durumu değiştirildi.", "success")
    return redirect(url_for("veri_cekme"))


# ================= SQL sorgulama paneli =================
def hucre(v):
    if isinstance(v, datetime):
        return v.strftime("%d.%m.%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d.%m.%Y")
    return float(v) if isinstance(v, Decimal) else v


@app.get("/sql")
def sql_paneli():
    with baglan() as conn:
        s, donemler = secenekler(conn), veri_donemleri(conn)
    # Sitede tarih kutuları ilk ve son haber tarihiyle açılır (rapordaki örnekler 2014 arşivini kullanır).
    tum = {BAS: str(donemler[0]["ilk"]), BIT: str(donemler[-1]["son"])} if donemler else {}
    sorgular = [dict(q, parametreler=[(*p[:3], tum.get(p, p[3])) for p in q["parametreler"]]) for q in SORGULAR]
    return render_template("sql.html", sorgular=sorgular, s=s, donemler=donemler)


@app.get("/api/sorgu/<int:no>")
def sorgu_calistir(no):
    if not 1 <= no <= len(SORGULAR):
        abort(404)
    q, p = SORGULAR[no - 1], {}
    for ad, etiket, tur, _ in q["parametreler"]:
        v = request.args.get(ad, "").strip()
        if not v:
            abort(400, f"{etiket} boş bırakılamaz.")
        if tur == "int":
            p[ad] = tam_sayi(v, etiket)
            if not 1 <= p[ad] <= 1000:
                abort(400, f"{etiket} 1 ile 1000 arasında olmalı.")
        else:
            # % ve _ düz karakter sayılsın diye LIKE'a giden metinler kaçışlanır.
            p[ad] = tarih_oku(v, etiket) if tur == "date" else like_kacis(v) if tur == "text" else v
    for b, s in (("bas", "bit"), ("d1_bas", "d1_bit"), ("d2_bas", "d2_bit")):
        if b in p and p[b] > p[s]:
            abort(400, "Başlangıç tarihi bitiş tarihinden sonra olamaz.")
    with baglan() as conn:
        conn.read_only = True  # panel hiçbir koşulda veri değiştiremez
        conn.execute("SET LOCAL statement_timeout = '15s'")
        imlec = psycopg.ClientCursor(conn)
        calisan = imlec.mogrify(q["sql"], p)
        c = conn.execute(q["sql"], p)
        sutunlar = [d.name for d in c.description]
        satirlar = [[hucre(r[x]) for x in sutunlar] for r in c.fetchall()]
    return jsonify(sutunlar=sutunlar, satirlar=satirlar, kayit_sayisi=len(satirlar), calisan_sql=calisan)


# ================= Raporlama =================
GRUPLAR = {
    "kategori": ("Kategori", "c.kategori_adi"), "kaynak": ("Kaynak", "k.kaynak_adi"),
    "ulke": ("Ülke", "u.ulke_adi"), "yil": ("Yıl", "TO_CHAR(h.yayin_tarihi, 'YYYY')"),
    "ay": ("Ay", "TO_CHAR(h.yayin_tarihi, 'YYYY-MM')"), "gun": ("Gün", "TO_CHAR(h.yayin_tarihi, 'YYYY-MM-DD')"),
}


@app.get("/raporlar")
def raporlar():
    grup = request.args.get("grup", "kategori")
    grup = grup if grup in GRUPLAR else "kategori"
    w, p = filtre_kur(request.args)
    en_az = max(1, tam_sayi(request.args.get("en_az") or "1", "En az haber"))
    ifade = GRUPLAR[grup][1]
    with baglan() as conn:
        satirlar = conn.execute(f"""SELECT {ifade} AS grup, COUNT(*) AS haber,
                COUNT(DISTINCT h.kaynak_id) AS kaynak, COUNT(DISTINCT h.kategori_id) AS kategori,
                MIN(h.yayin_tarihi)::date AS ilk, MAX(h.yayin_tarihi)::date AS son,
                ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS yuzde
            {TEMEL}{w} GROUP BY 1 HAVING COUNT(*) >= %(en_az)s
            ORDER BY {'1' if grup in ('yil', 'ay', 'gun') else 'haber DESC, 1'}""", dict(p, en_az=en_az)).fetchall()
        if request.args.get("bicim") == "csv":
            tampon = io.StringIO()
            y = csv.writer(tampon, delimiter=";")
            y.writerow([GRUPLAR[grup][0], "Haber sayısı", "Yüzde", "Kaynak sayısı", "Kategori sayısı", "İlk haber", "Son haber"])
            y.writerows([r["grup"], r["haber"], str(r["yuzde"]).replace(".", ","), r["kaynak"], r["kategori"],
                         hucre(r["ilk"]), hucre(r["son"])] for r in satirlar)
            return Response("\ufeff" + tampon.getvalue(), mimetype="text/csv; charset=utf-8",
                            headers={"Content-Disposition": f"attachment; filename=rapor_{grup}.csv"})
        filtre = {k: v for k, v in request.args.items() if v and k != "bicim"}
        # Grafik: zaman gruplarında son 31 satır, diğerlerinde en büyük 20 satır
        zaman = grup in ("yil", "ay", "gun")
        parca = satirlar[-31:] if zaman else satirlar[:20]
        grafik = dict(etiket=[x["grup"] for x in parca], n=[x["haber"] for x in parca], zaman=zaman)
        return render_template("raporlar.html", satirlar=satirlar, grafik=grafik, grup=grup, GRUPLAR=GRUPLAR, en_az=en_az,
                               s=filtre_secenek(conn, request.args), filtre=filtre, donemler=veri_donemleri(conn),
                               simdi=datetime.now(ISTANBUL))


DENEME_SIFRESI = "12345"  # README'de yazan örnek şifre; site yalnızca bu bilgisayardan açılır


def ilk_ayar():
    """Eksikse yönetici şifresini sorar ve oturum anahtarı üretir; ikisi de .env dosyasında durur."""
    if not os.getenv("YONETICI_SIFRESI"):
        print("\nYönetim sayfaları için bir şifre belirleyin (yalnızca bir kez sorulur).")
        print(f"Bir şey yazmadan Enter'a basarsanız deneme şifresi {DENEME_SIFRESI} olur.")
        env_ekle("YONETICI_SIFRESI", input("Yönetici şifresi: ").strip() or DENEME_SIFRESI)
    if not os.getenv("FLASK_SECRET"):
        env_ekle("FLASK_SECRET", secrets.token_hex(32))
    app.secret_key = os.environ["FLASK_SECRET"]


if __name__ == "__main__":
    ilk_ayar()
    # 5000 numaralı kapıyı Mac'te AirPlay kullandığı için 5050 seçildi.
    print("\n  Site hazır:  http://127.0.0.1:5050     (kapatmak için Ctrl + C)\n")
    app.run(host="127.0.0.1", port=5050, debug=False)
