-- ============================================================
-- BÖLÜM 3: TEMEL VERİLER
-- ============================================================
INSERT INTO ulkeler (ulke_id, ulke_adi, ulke_kodu) VALUES
 (1,'Türkiye','TR'),(2,'Birleşik Krallık','GB'),(3,'Amerika Birleşik Devletleri','US'),
 (4,'Hindistan','IN'),(5,'İrlanda','IE'),(6,'Kanada','CA'),(7,'Avustralya','AU'),(8,'Güney Afrika','ZA');

INSERT INTO diller (dil_id, dil_adi, dil_kodu) VALUES (1,'Türkçe','tr'),(2,'İngilizce','en');

INSERT INTO kategoriler (kategori_id, kategori_adi) VALUES
 (1,'Ekonomi'),(2,'Bilim ve Teknoloji'),(3,'Eğlence'),(4,'Sağlık'),(5,'Gündem'),
 (6,'Dünya'),(7,'Spor'),(8,'Eğitim'),(9,'Kültür ve Sanat'),(10,'Yaşam');

INSERT INTO kaynaklar (kaynak_id, kaynak_adi, web_adresi, ulke_id, dil_id) VALUES
 (1,'Reuters','https://www.reuters.com',2,2),
 (2,'The Guardian','https://www.theguardian.com',2,2),
 (3,'BBC News','https://www.bbc.co.uk/news',2,2),
 (4,'Daily Mail','https://www.dailymail.co.uk',2,2),
 (5,'The Independent','https://www.independent.co.uk',2,2),
 (6,'Los Angeles Times','https://www.latimes.com',3,2),
 (7,'Forbes','https://www.forbes.com',3,2),
 (8,'Bloomberg','https://www.bloomberg.com',3,2),
 (9,'TIME','https://time.com',3,2),
 (10,'USA TODAY','https://www.usatoday.com',3,2),
 (11,'CNET','https://www.cnet.com',3,2),
 (12,'CBS News','https://www.cbsnews.com',3,2),
 (13,'Times of India','https://timesofindia.indiatimes.com',4,2),
 (14,'NDTV','https://www.ndtv.com',4,2),
 (15,'Business Standard','https://www.business-standard.com',4,2),
 (16,'Irish Independent','https://www.independent.ie',5,2),
 (17,'CTV News','https://www.ctvnews.ca',6,2),
 (18,'The Globe and Mail','https://www.theglobeandmail.com',6,2),
 (19,'Sydney Morning Herald','https://www.smh.com.au',7,2),
 (20,'Independent Online','https://www.iol.co.za',8,2),
 (21,'TRT Haber','https://www.trthaber.com',1,1),
 (22,'Anadolu Ajansı','https://www.aa.com.tr',1,1);

INSERT INTO beslemeler (besleme_id, besleme_url, kaynak_id, kategori_id) VALUES
 (1,'https://www.trthaber.com/ekonomi_articles.rss',21,1),
 (2,'https://www.trthaber.com/bilim_teknoloji_articles.rss',21,2),
 (3,'https://www.trthaber.com/saglik_articles.rss',21,4),
 (4,'https://www.trthaber.com/gundem_articles.rss',21,5),
 (5,'https://www.trthaber.com/dunya_articles.rss',21,6),
 (6,'https://www.trthaber.com/spor_articles.rss',21,7),
 (7,'https://www.trthaber.com/egitim_articles.rss',21,8),
 (8,'https://www.trthaber.com/kultur_sanat_articles.rss',21,9),
 (9,'https://www.trthaber.com/yasam_articles.rss',21,10),
 (10,'https://www.aa.com.tr/tr/rss/default?cat=ekonomi',22,1),
 (11,'https://www.aa.com.tr/tr/rss/default?cat=bilim-teknoloji',22,2),
 (12,'https://www.aa.com.tr/tr/rss/default?cat=saglik',22,4),
 (13,'https://www.aa.com.tr/tr/rss/default?cat=dunya',22,6),
 (14,'https://www.aa.com.tr/tr/rss/default?cat=spor',22,7);

-- Uydurma örnek kullanıcılar (gerçek kişi değildir; example.com adresleri kullanılamaz adreslerdir).
INSERT INTO kullanicilar (kullanici_id, kullanici_adi, eposta, rol) VALUES
 (1,'ornek_yonetici','yonetici@example.com','yonetici'),
 (2,'ornek_editor','editor@example.com','editor'),
 (3,'okur_deniz','deniz@example.com','okuyucu'),
 (4,'okur_ada','ada@example.com','okuyucu'),
 (5,'okur_cinar','cinar@example.com','okuyucu'),
 (6,'okur_yeni','yeni@example.com','okuyucu');

-- Numaraları elle verdiğimiz için sayaçları son numaradan devam ettiriyoruz.
SELECT setval(pg_get_serial_sequence('ulkeler','ulke_id'),         (SELECT MAX(ulke_id) FROM ulkeler));
SELECT setval(pg_get_serial_sequence('diller','dil_id'),           (SELECT MAX(dil_id) FROM diller));
SELECT setval(pg_get_serial_sequence('kategoriler','kategori_id'), (SELECT MAX(kategori_id) FROM kategoriler));
SELECT setval(pg_get_serial_sequence('kaynaklar','kaynak_id'),     (SELECT MAX(kaynak_id) FROM kaynaklar));
SELECT setval(pg_get_serial_sequence('beslemeler','besleme_id'),   (SELECT MAX(besleme_id) FROM beslemeler));
SELECT setval(pg_get_serial_sequence('kullanicilar','kullanici_id'),(SELECT MAX(kullanici_id) FROM kullanicilar));
