"""SQL panelindeki tüm SELECT ve analiz sorguları.

Panel yalnızca bu listedeki sorguları çalıştırır; dışarıdan SQL yazılamaz.
Her sorgu: no, ad, amac, teknik, sql, parametreler, ileri (True = ileri düzey analiz)
Parametre: (ad, etiket, tür, varsayılan)
Not: %% işareti Python tarafında tek % anlamına gelir.
"""

BAS = ("bas", "Başlangıç tarihi", "date", "2014-03-01")
BIT = ("bit", "Bitiş tarihi", "date", "2014-08-31")

SORGULAR = [
 dict(ad="En çok haber yayımlayan kaynaklar", ileri=True,
  amac="Belirlenen dönemde en üretken ilk N kaynağı bulur.",
  teknik="INNER JOIN, WHERE, GROUP BY, COUNT, ORDER BY",
  parametreler=[BAS, BIT, ("adet", "Kaç kaynak?", "int", 10)],
  sql="""SELECT k.kaynak_adi, u.ulke_adi, COUNT(*) AS haber_sayisi
FROM haberler h
INNER JOIN kaynaklar k ON k.kaynak_id = h.kaynak_id
INNER JOIN ulkeler   u ON u.ulke_id   = k.ulke_id
WHERE h.yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
GROUP BY k.kaynak_id, k.kaynak_adi, u.ulke_adi
ORDER BY haber_sayisi DESC, k.kaynak_adi
LIMIT %(adet)s"""),

 dict(ad="Kategorilerin toplam içindeki payı", ileri=True,
  amac="Her kategorinin haber sayısını ve yüzdelik payını gösterir.",
  teknik="INNER JOIN, GROUP BY, SUM, pencere fonksiyonu, yüzde",
  parametreler=[BAS, BIT],
  sql="""SELECT c.kategori_adi, COUNT(*) AS haber_sayisi,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS yuzde
FROM haberler h
INNER JOIN kategoriler c ON c.kategori_id = h.kategori_id
WHERE h.yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
GROUP BY c.kategori_id, c.kategori_adi
ORDER BY haber_sayisi DESC"""),

 dict(ad="Başlıkta kelime arama", ileri=False,
  amac="Başlığında aranan ifade geçen haberleri listeler (en çok 100). TRANSLATE, Türkçe harfleri "
       "sadeleştirir; böylece istanbul yazan İstanbul'u da bulur.",
  teknik="LIKE, INNER JOIN, 3 tablo JOIN, WHERE, ORDER BY",
  parametreler=[("ifade", "Aranan ifade", "text", "google")],
  sql="""SELECT h.haber_id, h.baslik, k.kaynak_adi, c.kategori_adi, h.yayin_tarihi
FROM haberler h
INNER JOIN kaynaklar   k ON k.kaynak_id   = h.kaynak_id
INNER JOIN kategoriler c ON c.kategori_id = h.kategori_id
WHERE LOWER(TRANSLATE(h.baslik, 'ÇĞIİÖŞÜçğıöşü', 'cgiiosucgiosu'))
      LIKE '%%' || LOWER(TRANSLATE(%(ifade)s, 'ÇĞIİÖŞÜçğıöşü', 'cgiiosucgiosu')) || '%%'
ORDER BY h.yayin_tarihi DESC
LIMIT 100"""),

 dict(ad="Tarih aralığındaki haberler", ileri=False,
  amac="İki tarih arasında, seçilen kategoride yayımlanan haberleri getirir.",
  teknik="BETWEEN, WHERE, INNER JOIN, ORDER BY",
  parametreler=[("bas", "Başlangıç tarihi", "date", "2014-05-01"),
                ("bit", "Bitiş tarihi", "date", "2014-05-07"),
                ("kategori", "Kategori", "kategori", "Sağlık")],
  sql="""SELECT h.haber_id, h.baslik, k.kaynak_adi, h.yayin_tarihi
FROM haberler h
INNER JOIN kaynaklar   k ON k.kaynak_id   = h.kaynak_id
INNER JOIN kategoriler c ON c.kategori_id = h.kategori_id
WHERE h.yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
  AND c.kategori_adi = %(kategori)s
ORDER BY h.yayin_tarihi"""),

 dict(ad="Avrupa kaynaklarının kategori dağılımı", ileri=False,
  amac="Birleşik Krallık ve İrlanda kaynaklarının hangi konulara ağırlık verdiğini gösterir.",
  teknik="IN, WHERE, 4 tablo JOIN, GROUP BY",
  parametreler=[BAS, BIT],
  sql="""SELECT u.ulke_adi, c.kategori_adi, COUNT(*) AS haber_sayisi
FROM haberler h
INNER JOIN kaynaklar   k ON k.kaynak_id   = h.kaynak_id
INNER JOIN ulkeler     u ON u.ulke_id     = k.ulke_id
INNER JOIN kategoriler c ON c.kategori_id = h.kategori_id
WHERE u.ulke_kodu IN ('GB', 'IE')
  AND h.yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
GROUP BY u.ulke_adi, c.kategori_adi
ORDER BY u.ulke_adi, haber_sayisi DESC"""),

 dict(ad="Haber gelen ülke ve diller", ileri=False,
  amac="Veritabanında gerçekten haberi bulunan ülke-dil çiftlerini tekrarsız listeler.",
  teknik="DISTINCT, INNER JOIN, 4 tablo JOIN",
  parametreler=[],
  sql="""SELECT DISTINCT u.ulke_adi, u.ulke_kodu, d.dil_adi
FROM haberler h
INNER JOIN kaynaklar k ON k.kaynak_id = h.kaynak_id
INNER JOIN ulkeler   u ON u.ulke_id   = k.ulke_id
INNER JOIN diller    d ON d.dil_id    = k.dil_id
ORDER BY u.ulke_adi"""),

 dict(ad="Bir kelimenin geçtiği kaynak ve kategoriler", ileri=False,
  amac="Yazılan harflerle başlayan anahtar kelimeleri hangi kaynakların hangi kategoride kullandığını bulur.",
  teknik="DISTINCT, 5 tablo JOIN, WHERE, LIKE",
  parametreler=[("kelime", "Anahtar kelime", "text", "ebola")],
  sql="""SELECT DISTINCT a.kelime, k.kaynak_adi, c.kategori_adi
FROM anahtar_kelimeler a
INNER JOIN haber_anahtar_kelime hk ON hk.kelime_id  = a.kelime_id
INNER JOIN haberler             h  ON h.haber_id    = hk.haber_id
INNER JOIN kaynaklar            k  ON k.kaynak_id   = h.kaynak_id
INNER JOIN kategoriler          c  ON c.kategori_id = h.kategori_id
WHERE LOWER(TRANSLATE(a.kelime, 'ÇĞIİÖŞÜçğıöşü', 'cgiiosucgiosu'))
      LIKE LOWER(TRANSLATE(%(kelime)s, 'ÇĞIİÖŞÜçğıöşü', 'cgiiosucgiosu')) || '%%'
ORDER BY k.kaynak_adi, c.kategori_adi"""),

 dict(ad="Haberlerin yayımlandığı günler", ileri=False,
  amac="Seçilen kaynağın hangi günlerde haber yayımladığını tekrarsız listeler.",
  teknik="DISTINCT, INNER JOIN, WHERE, ORDER BY",
  parametreler=[("kaynak", "Kaynak", "kaynak", "BBC News")],
  sql="""SELECT DISTINCT h.yayin_tarihi::date AS gun
FROM haberler h
INNER JOIN kaynaklar k ON k.kaynak_id = h.kaynak_id
WHERE k.kaynak_adi = %(kaynak)s
ORDER BY gun DESC"""),

 dict(ad="Özeti eksik haberler", ileri=True,
  amac="İçerik kaydı bulunmayan (eksik) haberleri kaynak bazında sayar.",
  teknik="LEFT JOIN, IS NULL, GROUP BY, eksik kayıt tespiti",
  parametreler=[BAS, BIT],
  sql="""SELECT k.kaynak_adi, COUNT(*) AS toplam_haber,
       COUNT(*) FILTER (WHERE i.haber_id IS NULL) AS ozeti_eksik,
       ROUND(100.0 * COUNT(*) FILTER (WHERE i.haber_id IS NULL) / COUNT(*), 1) AS eksik_yuzde
FROM haberler h
INNER JOIN kaynaklar k       ON k.kaynak_id = h.kaynak_id
LEFT JOIN haber_icerikleri i ON i.haber_id  = h.haber_id
WHERE h.yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
GROUP BY k.kaynak_id, k.kaynak_adi
ORDER BY ozeti_eksik DESC, k.kaynak_adi"""),

 dict(ad="Hiç haber kaydetmeyen kullanıcılar", ileri=True,
  amac="Sistemde hesabı olup hiç işlem yapmamış kullanıcıları bulur.",
  teknik="LEFT JOIN, IS NULL",
  parametreler=[],
  sql="""SELECT ku.kullanici_id, ku.kullanici_adi, ku.rol
FROM kullanicilar ku
LEFT JOIN kaydedilen_haberler kh ON kh.kullanici_id = ku.kullanici_id
WHERE kh.haber_id IS NULL
ORDER BY ku.kullanici_adi"""),

 dict(ad="RSS adreslerinin çekim karnesi", ileri=False,
  amac="Her RSS adresinin kaç kez çekildiğini, son durumunu ve kazandırdığı haberi gösterir.",
  teknik="LEFT JOIN, 3 tablo JOIN, CASE WHEN, SUM, MAX, GROUP BY",
  parametreler=[],
  sql="""SELECT k.kaynak_adi, c.kategori_adi, COUNT(v.cekme_id) AS cekim_sayisi,
       COALESCE(SUM(v.eklenen_sayi), 0) AS eklenen_haber,
       MAX(v.bitis) AS son_cekim,
       CASE WHEN COUNT(v.cekme_id) = 0 THEN 'Hiç çekilmedi'
            WHEN COUNT(*) FILTER (WHERE v.durum = 'hatali') = 0 THEN 'Sorunsuz'
            WHEN COUNT(*) FILTER (WHERE v.durum = 'basarili') = 0 THEN 'Hep hatalı'
            ELSE 'Bazen hatalı' END AS degerlendirme
FROM beslemeler b
INNER JOIN kaynaklar   k ON k.kaynak_id   = b.kaynak_id
INNER JOIN kategoriler c ON c.kategori_id = b.kategori_id
LEFT JOIN veri_cekme_kayitlari v ON v.besleme_id = b.besleme_id
GROUP BY b.besleme_id, k.kaynak_adi, c.kategori_adi
ORDER BY eklenen_haber DESC, k.kaynak_adi"""),

 dict(ad="Eşik değerin üzerindeki anahtar kelimeler", ileri=True,
  amac="En az N farklı haberde geçen kelimeleri bulur.",
  teknik="INNER JOIN, GROUP BY, HAVING, SUM",
  parametreler=[("en_az", "En az kaç haberde?", "int", 25)],
  sql="""SELECT a.kelime, COUNT(*) AS haber_sayisi, SUM(hk.gecis_sayisi) AS toplam_gecis
FROM anahtar_kelimeler a
INNER JOIN haber_anahtar_kelime hk ON hk.kelime_id = a.kelime_id
GROUP BY a.kelime_id, a.kelime
HAVING COUNT(*) >= %(en_az)s
ORDER BY haber_sayisi DESC, a.kelime"""),

 dict(ad="Çok yönlü kaynaklar", ileri=True,
  amac="Hem en az N kategoride yazan hem de en az M haberi olan kaynakları bulur.",
  teknik="INNER JOIN, GROUP BY, HAVING, COUNT DISTINCT, çoklu ölçüt",
  parametreler=[("kategori_sayisi", "En az kategori", "int", 4), ("haber_sayisi", "En az haber", "int", 130)],
  sql="""SELECT k.kaynak_adi, COUNT(DISTINCT h.kategori_id) AS kategori_sayisi, COUNT(*) AS haber_sayisi
FROM kaynaklar k
INNER JOIN haberler h ON h.kaynak_id = k.kaynak_id
GROUP BY k.kaynak_id, k.kaynak_adi
HAVING COUNT(DISTINCT h.kategori_id) >= %(kategori_sayisi)s
   AND COUNT(*) >= %(haber_sayisi)s
ORDER BY haber_sayisi DESC"""),

 dict(ad="Ortalamanın üzerinde haber üreten kaynaklar", ileri=False,
  amac="Haber sayısı, kaynakların ortalamasından yüksek olanları bulur.",
  teknik="Subquery, HAVING, AVG, GROUP BY",
  parametreler=[BAS, BIT],
  sql="""SELECT k.kaynak_adi, COUNT(*) AS haber_sayisi
FROM haberler h
INNER JOIN kaynaklar k ON k.kaynak_id = h.kaynak_id
WHERE h.yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
GROUP BY k.kaynak_id, k.kaynak_adi
HAVING COUNT(*) > (SELECT AVG(sayi)
                   FROM (SELECT COUNT(*) AS sayi FROM haberler
                         WHERE yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
                         GROUP BY kaynak_id) AS t)
ORDER BY haber_sayisi DESC"""),

 dict(ad="Her kaynağın en son haberi", ileri=False,
  amac="Her kaynak için yayımlanan son haberi getirir.",
  teknik="Correlated Subquery, MAX, INNER JOIN",
  parametreler=[],
  sql="""SELECT k.kaynak_adi, h.baslik, h.yayin_tarihi
FROM haberler h
INNER JOIN kaynaklar k ON k.kaynak_id = h.kaynak_id
WHERE h.yayin_tarihi = (SELECT MAX(h2.yayin_tarihi)
                        FROM haberler h2
                        WHERE h2.kaynak_id = h.kaynak_id)
ORDER BY h.yayin_tarihi DESC"""),

 dict(ad="Kategori ortalamasından uzun başlıklar", ileri=True,
  amac="Seçilen kategoride başlığı, kendi kategorisinin ortalama başlık uzunluğunun en az 1,4 katı olan haberleri bulur.",
  teknik="Correlated Subquery, AVG, WHERE",
  parametreler=[("kategori", "Kategori", "kategori", "Ekonomi")],
  sql="""SELECT c.kategori_adi, LENGTH(h.baslik) AS uzunluk, h.baslik
FROM haberler h
INNER JOIN kategoriler c ON c.kategori_id = h.kategori_id
WHERE c.kategori_adi = %(kategori)s
  AND LENGTH(h.baslik) > 1.4 * (SELECT AVG(LENGTH(h2.baslik))
                                FROM haberler h2
                                WHERE h2.kategori_id = h.kategori_id)
ORDER BY uzunluk DESC
LIMIT 50"""),

 dict(ad="Günün saat dilimlerine göre haberler", ileri=False,
  amac="Haberlerin sabah, öğle, akşam ve gece dağılımını gösterir (Türkiye saatiyle).",
  teknik="CASE WHEN, GROUP BY, COUNT",
  parametreler=[BAS, BIT],
  sql="""SELECT CASE WHEN EXTRACT(HOUR FROM yayin_tarihi) BETWEEN 6 AND 11  THEN '1. Sabah (06-11)'
            WHEN EXTRACT(HOUR FROM yayin_tarihi) BETWEEN 12 AND 17 THEN '2. Öğle (12-17)'
            WHEN EXTRACT(HOUR FROM yayin_tarihi) BETWEEN 18 AND 23 THEN '3. Akşam (18-23)'
            ELSE '4. Gece (00-05)' END AS zaman_dilimi,
       COUNT(*) AS haber_sayisi
FROM haberler
WHERE yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
GROUP BY zaman_dilimi
ORDER BY zaman_dilimi"""),

 dict(ad="Kaynakları üretim seviyesine ayırma", ileri=False,
  amac="Kaynakları haber sayısına göre yüksek, orta, düşük diye sınıflandırır; View kullanır.",
  teknik="CASE WHEN, View, ORDER BY",
  parametreler=[("yuksek", "Yüksek sınırı", "int", 200), ("orta", "Orta sınırı", "int", 120)],
  sql="""SELECT kaynak_adi, ulke_adi, haber_sayisi,
       CASE WHEN haber_sayisi >= %(yuksek)s THEN 'Yüksek'
            WHEN haber_sayisi >= %(orta)s THEN 'Orta'
            WHEN haber_sayisi >= 1   THEN 'Düşük'
            ELSE 'Haber yok' END AS uretim_seviyesi
FROM vw_kaynak_ozet
ORDER BY haber_sayisi DESC, kaynak_adi"""),

 dict(ad="Kategori bazında özet istatistikler", ileri=True,
  amac="Kategorilerde bir kaynağın ürettiği en düşük, en yüksek ve ortalama haber sayısını verir.",
  teknik="Subquery (FROM içinde), MIN, MAX, AVG, SUM, COUNT, GROUP BY",
  parametreler=[BAS, BIT],
  sql="""SELECT t.kategori_adi, COUNT(*) AS kaynak_sayisi, SUM(t.sayi) AS toplam_haber,
       MIN(t.sayi) AS en_dusuk, MAX(t.sayi) AS en_yuksek, ROUND(AVG(t.sayi), 1) AS ortalama
FROM (SELECT c.kategori_adi, h.kaynak_id, COUNT(*) AS sayi
      FROM haberler h
      INNER JOIN kategoriler c ON c.kategori_id = h.kategori_id
      WHERE h.yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
      GROUP BY c.kategori_adi, h.kaynak_id) AS t
GROUP BY t.kategori_adi
ORDER BY toplam_haber DESC"""),

 dict(ad="En çok kaydedilen haberlerin kelimeleri", ileri=False,
  amac="Kullanıcıların kaydettiği haberlerde en sık geçen kelimeleri bulur.",
  teknik="Subquery (IN), INNER JOIN, GROUP BY, HAVING",
  parametreler=[("en_az", "En az kaç haberde?", "int", 2)],
  sql="""SELECT a.kelime, COUNT(*) AS haber_sayisi
FROM haber_anahtar_kelime hk
INNER JOIN anahtar_kelimeler a ON a.kelime_id = hk.kelime_id
WHERE hk.haber_id IN (SELECT haber_id FROM kaydedilen_haberler)
GROUP BY a.kelime_id, a.kelime
HAVING COUNT(*) >= %(en_az)s
ORDER BY haber_sayisi DESC, a.kelime
LIMIT 30"""),

 dict(ad="Aylık değişim oranı", ileri=True,
  amac="Seçilen kategoride haber sayısının bir önceki aya göre yüzde kaç değiştiğini hesaplar. "
       "(Arşivin ilk ve son ayı eksik gün içerir: 10 Mart - 28 Ağustos 2014.)",
  teknik="View, CTE, LAG pencere fonksiyonu, CASE WHEN",
  parametreler=[("kategori", "Kategori", "kategori", "Ekonomi")],
  sql="""WITH aylik AS (
    SELECT ay, haber_sayisi,
           LAG(haber_sayisi) OVER (ORDER BY ay) AS onceki,
           LAG(ay)           OVER (ORDER BY ay) AS onceki_ay
    FROM vw_aylik_kategori
    WHERE kategori_adi = %(kategori)s
)
SELECT TO_CHAR(ay, 'YYYY-MM') AS ay, haber_sayisi,
       CASE WHEN onceki_ay = (ay - INTERVAL '1 month')::date THEN onceki END AS onceki_ay_sayisi,
       CASE WHEN onceki_ay = (ay - INTERVAL '1 month')::date
            THEN ROUND(100.0 * (haber_sayisi - onceki) / onceki, 1) END AS degisim_yuzde
FROM aylik
ORDER BY aylik.ay"""),

 dict(ad="Her kategoride en üretken ilk 3 kaynak", ileri=True,
  amac="Kategorilerin her birinde ilk üçe giren kaynakları sıralar.",
  teknik="CTE, ROW_NUMBER pencere fonksiyonu, 3 tablo JOIN",
  parametreler=[BAS, BIT],
  sql="""WITH siralama AS (
    SELECT c.kategori_adi, k.kaynak_adi, COUNT(*) AS haber_sayisi,
           ROW_NUMBER() OVER (PARTITION BY c.kategori_id
                              ORDER BY COUNT(*) DESC, k.kaynak_adi) AS sira
    FROM haberler h
    INNER JOIN kaynaklar   k ON k.kaynak_id   = h.kaynak_id
    INNER JOIN kategoriler c ON c.kategori_id = h.kategori_id
    WHERE h.yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
    GROUP BY c.kategori_id, c.kategori_adi, k.kaynak_adi
)
SELECT kategori_adi, sira, kaynak_adi, haber_sayisi
FROM siralama
WHERE sira <= 3
ORDER BY kategori_adi, sira"""),

 dict(ad="İki dönemin karşılaştırılması: yükselen kelimeler", ileri=True,
  amac="Birinci döneme göre ikinci dönemde en çok artan kelimeleri bulur.",
  teknik="CTE, koşullu COUNT (FILTER), WHERE, dönem karşılaştırma",
  parametreler=[("d1_bas", "1. dönem başı", "date", "2014-04-01"), ("d1_bit", "1. dönem sonu", "date", "2014-05-31"),
                ("d2_bas", "2. dönem başı", "date", "2014-06-01"), ("d2_bit", "2. dönem sonu", "date", "2014-07-31")],
  sql="""WITH sayim AS (
    SELECT a.kelime,
           COUNT(*) FILTER (WHERE h.yayin_tarihi::date BETWEEN %(d1_bas)s AND %(d1_bit)s) AS donem_1,
           COUNT(*) FILTER (WHERE h.yayin_tarihi::date BETWEEN %(d2_bas)s AND %(d2_bit)s) AS donem_2
    FROM haberler h
    INNER JOIN haber_anahtar_kelime hk ON hk.haber_id = h.haber_id
    INNER JOIN anahtar_kelimeler    a  ON a.kelime_id = hk.kelime_id
    GROUP BY a.kelime_id, a.kelime
)
SELECT kelime, donem_1, donem_2, donem_2 - donem_1 AS artis
FROM sayim
WHERE donem_2 > donem_1
ORDER BY artis DESC, kelime
LIMIT 20"""),

 dict(ad="En sık birlikte görülen kelime çiftleri", ileri=True,
  amac="Aynı haberde birlikte geçen kelimeleri bulur; olayları ortaya çıkarır.",
  teknik="Self JOIN, 4 tablo JOIN, GROUP BY, HAVING",
  parametreler=[("en_az", "En az kaç haberde?", "int", 8)],
  sql="""SELECT a1.kelime AS kelime_1, a2.kelime AS kelime_2, COUNT(*) AS birlikte
FROM haber_anahtar_kelime hk1
INNER JOIN haber_anahtar_kelime hk2 ON hk2.haber_id = hk1.haber_id AND hk1.kelime_id < hk2.kelime_id
INNER JOIN anahtar_kelimeler a1 ON a1.kelime_id = hk1.kelime_id
INNER JOIN anahtar_kelimeler a2 ON a2.kelime_id = hk2.kelime_id
GROUP BY a1.kelime, a2.kelime
HAVING COUNT(*) >= %(en_az)s
ORDER BY birlikte DESC, kelime_1"""),

 dict(ad="Bir kategoriye özgü kelimeler", ileri=True,
  amac="Birinci kategoride geçen ama ikinci kategoride HİÇ geçmeyen kelimeleri bulur.",
  teknik="Correlated Subquery (NOT EXISTS), 4 tablo JOIN, GROUP BY",
  parametreler=[("var", "Geçtiği kategori", "kategori", "Ekonomi"),
                ("yok", "Geçmediği kategori", "kategori", "Eğlence")],
  sql="""SELECT a.kelime, COUNT(*) AS haber_sayisi
FROM anahtar_kelimeler a
INNER JOIN haber_anahtar_kelime hk ON hk.kelime_id  = a.kelime_id
INNER JOIN haberler             h  ON h.haber_id    = hk.haber_id
INNER JOIN kategoriler          c  ON c.kategori_id = h.kategori_id
WHERE c.kategori_adi = %(var)s
  AND NOT EXISTS (SELECT 1
                  FROM haber_anahtar_kelime hk2
                  INNER JOIN haberler    h2 ON h2.haber_id    = hk2.haber_id
                  INNER JOIN kategoriler c2 ON c2.kategori_id = h2.kategori_id
                  WHERE hk2.kelime_id = a.kelime_id AND c2.kategori_adi = %(yok)s)
GROUP BY a.kelime_id, a.kelime
ORDER BY haber_sayisi DESC, a.kelime
LIMIT 25"""),

 dict(ad="Ülkelere göre performans karşılaştırması", ileri=True,
  amac="Ülkeleri kaynak sayısı, haber sayısı ve kaynak başına haber ile karşılaştırır.",
  teknik="LEFT JOIN, 3 tablo JOIN, COUNT DISTINCT, NULLIF, GROUP BY",
  parametreler=[BAS, BIT],
  sql="""SELECT u.ulke_adi, COUNT(DISTINCT k.kaynak_id) AS kaynak_sayisi, COUNT(h.haber_id) AS haber_sayisi,
       ROUND(COUNT(h.haber_id)::numeric / NULLIF(COUNT(DISTINCT k.kaynak_id), 0), 1) AS kaynak_basina_haber
FROM ulkeler u
LEFT JOIN kaynaklar k ON k.ulke_id   = u.ulke_id
LEFT JOIN haberler  h ON h.kaynak_id = k.kaynak_id
                     AND h.yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
GROUP BY u.ulke_id, u.ulke_adi
ORDER BY haber_sayisi DESC"""),

 dict(ad="Tekrar şüphesi olan haberler", ileri=True,
  amac="Başlığının ilk N karakteri aynı olan haberleri (aynı ajans metninin tekrarları olabilir) bulur.",
  teknik="GROUP BY, HAVING, LEFT(), STRING_AGG, tekrar tespiti",
  parametreler=[("uzunluk", "Karşılaştırılacak karakter", "int", 30)],
  sql="""SELECT LEFT(LOWER(h.baslik), %(uzunluk)s) AS baslik_basi, COUNT(*) AS tekrar,
       STRING_AGG(DISTINCT k.kaynak_adi, ', ' ORDER BY k.kaynak_adi) AS kaynaklar
FROM haberler h
INNER JOIN kaynaklar k ON k.kaynak_id = h.kaynak_id
GROUP BY LEFT(LOWER(h.baslik), %(uzunluk)s)
HAVING COUNT(*) > 1
ORDER BY tekrar DESC, baslik_basi"""),

 dict(ad="Olağan dışı yoğun günler", ileri=True,
  amac="Haber sayısı, dönem ortalamasını en az 1,5 standart sapma aşan günleri bulur.",
  teknik="CTE, CROSS JOIN, AVG, STDDEV, Subquery",
  parametreler=[BAS, BIT],
  sql="""WITH gunluk AS (
    SELECT yayin_tarihi::date AS gun, COUNT(*) AS sayi
    FROM haberler
    WHERE yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
    GROUP BY yayin_tarihi::date
)
SELECT g.gun, g.sayi AS haber_sayisi, ROUND(o.ortalama, 1) AS ortalama,
       ROUND((g.sayi - o.ortalama) / NULLIF(o.sapma, 0), 2) AS sapma_kati
FROM gunluk g
CROSS JOIN (SELECT AVG(sayi) AS ortalama, STDDEV(sayi) AS sapma FROM gunluk) AS o
WHERE g.sayi > o.ortalama + 1.5 * o.sapma
ORDER BY g.sayi DESC, g.gun"""),

 dict(ad="Çok ölçütlü kaynak puanı", ileri=True,
  amac="Kaynakları üretim (%%50), kategori çeşitliliği (%%20) ve kelime zenginliğine (%%30) göre 100 üzerinden puanlar.",
  teknik="CTE, 3 tablo JOIN, MAX pencere fonksiyonu, RANK, çok ölçütlü sıralama",
  parametreler=[BAS, BIT],
  sql="""WITH olcut AS (
    SELECT k.kaynak_adi, COUNT(DISTINCT h.haber_id) AS haber,
           COUNT(DISTINCT h.kategori_id) AS kategori, COUNT(DISTINCT hk.kelime_id) AS kelime
    FROM kaynaklar k
    INNER JOIN haberler h ON h.kaynak_id = k.kaynak_id
    LEFT JOIN haber_anahtar_kelime hk ON hk.haber_id = h.haber_id
    WHERE h.yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
    GROUP BY k.kaynak_id, k.kaynak_adi
), puanli AS (
    SELECT *, ROUND(50.0 * haber    / MAX(haber)    OVER ()
                  + 20.0 * kategori / MAX(kategori) OVER ()
                  + 30.0 * kelime   / GREATEST(MAX(kelime) OVER (), 1), 1) AS puan
    FROM olcut
)
SELECT RANK() OVER (ORDER BY puan DESC) AS sira, kaynak_adi, haber, kategori, kelime, puan
FROM puanli
ORDER BY sira, kaynak_adi"""),

 dict(ad="Kaynakların uzmanlaştığı kategori", ileri=True,
  amac="Her kaynağın haberlerinde en büyük paya sahip kategoriyi ve bu payı gösterir.",
  teknik="Subquery, DISTINCT ON, pencere fonksiyonu, yüzde, View",
  parametreler=[BAS, BIT],
  sql="""SELECT kaynak_adi, kategori_adi AS uzmanlik, sayi AS haber_sayisi, pay_yuzde
FROM (SELECT DISTINCT ON (kaynak_adi) kaynak_adi, kategori_adi, COUNT(*) AS sayi,
             ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY kaynak_adi), 1) AS pay_yuzde
      FROM vw_haber_detay
      WHERE yayin_tarihi::date BETWEEN %(bas)s AND %(bit)s
      GROUP BY kaynak_adi, kategori_adi
      ORDER BY kaynak_adi, sayi DESC, kategori_adi) AS t
ORDER BY pay_yuzde DESC, kaynak_adi"""),
]
for _no, _s in enumerate(SORGULAR, 1):
    _s["no"] = _no
    _s["amac"] = _s["amac"].replace("%%", "%")
