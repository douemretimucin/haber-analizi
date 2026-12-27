-- ============================================================
-- BÖLÜM 3B: SONRADAN EKLENEN KAYNAKLAR VE RSS ADRESLERİ
-- Numara yerine adlarla eşleştirilir; tekrar çalıştırmak zararsızdır (ON CONFLICT DO NOTHING).
-- ============================================================
INSERT INTO ulkeler (ulke_adi, ulke_kodu) VALUES ('Fransa', 'FR') ON CONFLICT DO NOTHING;

INSERT INTO kaynaklar (kaynak_adi, web_adresi, ulke_id, dil_id)
SELECT y.ad, y.adres, u.ulke_id, d.dil_id
FROM (VALUES
    (1, 'Habertürk', 'https://www.haberturk.com', 'TR', 'tr'),
    (2, 'Webrazzi', 'https://webrazzi.com', 'TR', 'tr'),
    (3, 'Euronews Türkçe', 'https://tr.euronews.com', 'FR', 'tr'),
    (4, 'A Haber', 'https://www.ahaber.com.tr', 'TR', 'tr'),
    (5, 'BBC Türkçe', 'https://www.bbc.com/turkce', 'GB', 'tr'),
    (6, 'Bloomberg HT', 'https://www.bloomberght.com', 'TR', 'tr'),
    (7, 'CNN Türk', 'https://www.cnnturk.com', 'TR', 'tr'),
    (8, 'En Son Haber', 'https://www.ensonhaber.com', 'TR', 'tr'),
    (9, 'Evrensel', 'https://www.evrensel.net', 'TR', 'tr'),
    (10, 'Gazete Vatan', 'https://www.gazetevatan.com', 'TR', 'tr'),
    (11, 'Google Haberler', 'https://news.google.com/?hl=tr', 'TR', 'tr'),
    (12, 'Google News', 'https://news.google.com', 'US', 'en'),
    (13, 'Hacker News API', 'https://news.ycombinator.com', 'US', 'en'),
    (14, 'Milliyet', 'https://www.milliyet.com.tr', 'TR', 'tr'),
    (15, 'NPR News', 'https://www.npr.org', 'US', 'en'),
    (16, 'Sabah', 'https://www.sabah.com.tr', 'TR', 'tr'),
    (17, 'Sky News', 'https://news.sky.com', 'GB', 'en'),
    (18, 'Sol Haber', 'https://haber.sol.org.tr', 'TR', 'tr'),
    (19, 'Sputnik Türkiye', 'https://tr.sputniknews.com', 'TR', 'tr'),
    (20, 'TechCrunch', 'https://techcrunch.com', 'US', 'en'),
    (21, 'The Guardian Open Platform', 'https://open-platform.theguardian.com', 'GB', 'en'),
    (22, 'The New York Times', 'https://www.nytimes.com', 'US', 'en'),
    (23, 'The Verge', 'https://www.theverge.com', 'US', 'en')
) AS y(sira, ad, adres, ulke, dil)
INNER JOIN ulkeler u ON u.ulke_kodu = y.ulke
INNER JOIN diller  d ON d.dil_kodu  = y.dil
ORDER BY y.sira
ON CONFLICT DO NOTHING;

-- aktif = FALSE olanlar: iki AA adresi denendiğinde RSS içeriği döndürmedi,
-- The Guardian Open Platform ise API anahtarı gerektiriyor.
INSERT INTO beslemeler (besleme_url, aktif, kaynak_id, kategori_id)
SELECT y.adres, y.aktif, k.kaynak_id, c.kategori_id
FROM (VALUES
    (1, 'https://www.aa.com.tr/tr/rss/default?cat=egitim', 'Anadolu Ajansı', 'Eğitim', TRUE),
    (2, 'https://www.aa.com.tr/tr/rss/default?cat=kultur', 'Anadolu Ajansı', 'Kültür ve Sanat', TRUE),
    (3, 'https://www.haberturk.com/rss/ekonomi.xml', 'Habertürk', 'Ekonomi', TRUE),
    (4, 'https://www.haberturk.com/rss/magazin.xml', 'Habertürk', 'Eğlence', TRUE),
    (5, 'https://www.haberturk.com/rss/spor.xml', 'Habertürk', 'Spor', TRUE),
    (6, 'https://webrazzi.com/feed/', 'Webrazzi', 'Bilim ve Teknoloji', TRUE),
    (7, 'https://tr.euronews.com/rss', 'Euronews Türkçe', 'Dünya', TRUE),
    (8, 'https://www.sabah.com.tr/rss/ekonomi.xml', 'Sabah', 'Ekonomi', TRUE),
    (9, 'https://www.sabah.com.tr/rss/spor.xml', 'Sabah', 'Spor', TRUE),
    (10, 'https://www.sabah.com.tr/rss/gundem.xml', 'Sabah', 'Gündem', TRUE),
    (11, 'https://www.sabah.com.tr/rss/anasayfa.xml', 'Sabah', 'Gündem', TRUE),
    (12, 'https://news.google.com/rss/search?q=ekonomi&hl=tr&gl=TR&ceid=TR:tr', 'Google Haberler', 'Ekonomi', TRUE),
    (13, 'https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en', 'Google News', 'Dünya', TRUE),
    (14, 'https://www.bloomberght.com/rss', 'Bloomberg HT', 'Ekonomi', TRUE),
    (15, 'https://www.aa.com.tr/tr/teyithatti/rss/news?cat=ekonomi', 'Anadolu Ajansı', 'Ekonomi', FALSE),
    (16, 'https://www.aa.com.tr/tr/teyithatti/rss/news?cat=0', 'Anadolu Ajansı', 'Gündem', FALSE),
    (17, 'http://haber.sol.org.tr/rss.xml', 'Sol Haber', 'Gündem', TRUE),
    (18, 'http://www.milliyet.com.tr/rss/rssNew/dunyaRss.xml', 'Milliyet', 'Dünya', TRUE),
    (19, 'http://www.milliyet.com.tr/rss/rssNew/gundemRss.xml', 'Milliyet', 'Gündem', TRUE),
    (20, 'http://www.milliyet.com.tr/rss/rssNew/SonDakikaRss.xml', 'Milliyet', 'Gündem', TRUE),
    (21, 'http://www.haberturk.com/rss', 'Habertürk', 'Gündem', TRUE),
    (22, 'https://www.gazetevatan.com/rss/gundem.xml', 'Gazete Vatan', 'Gündem', TRUE),
    (23, 'http://www.evrensel.net/rss/haber.xml', 'Evrensel', 'Gündem', TRUE),
    (24, 'http://www.ensonhaber.com/rss/ensonhaber.xml', 'En Son Haber', 'Gündem', TRUE),
    (25, 'https://www.cnnturk.com/feed/rss/dunya/news', 'CNN Türk', 'Dünya', TRUE),
    (26, 'https://www.cnnturk.com/feed/rss/turkiye/news', 'CNN Türk', 'Gündem', TRUE),
    (27, 'https://www.cnnturk.com/feed/rss/all/news', 'CNN Türk', 'Gündem', TRUE),
    (28, 'http://feeds.bbci.co.uk/turkce/rss.xml', 'BBC Türkçe', 'Gündem', TRUE),
    (29, 'https://www.ahaber.com.tr/rss/anasayfa.xml', 'A Haber', 'Gündem', TRUE),
    (30, 'https://rss.nytimes.com/services/xml/rss/nyt/World.xml', 'The New York Times', 'Dünya', TRUE),
    (31, 'https://content.guardianapis.com/search', 'The Guardian Open Platform', 'Dünya', FALSE),
    (32, 'https://tr.sputniknews.com/export/rss2/archive/index.xml', 'Sputnik Türkiye', 'Dünya', TRUE),
    (33, 'https://feeds.skynews.com/feeds/rss/world.xml', 'Sky News', 'Dünya', TRUE),
    (34, 'https://feeds.npr.org/1001/rss.xml', 'NPR News', 'Dünya', TRUE),
    (35, 'https://feeds.bbci.co.uk/news/world/rss.xml', 'BBC News', 'Dünya', TRUE),
    (36, 'https://www.theguardian.com/world/rss', 'The Guardian', 'Dünya', TRUE)
) AS y(sira, adres, kaynak, kategori, aktif)
INNER JOIN kaynaklar   k ON k.kaynak_adi   = y.kaynak
INNER JOIN kategoriler c ON c.kategori_adi = y.kategori
ORDER BY y.sira
ON CONFLICT DO NOTHING;
