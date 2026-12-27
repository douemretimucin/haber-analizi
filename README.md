# Haber Analizi

Haber kaynaklarını, kategorileri ve anahtar kelimeleri 3NF'ye uygun **12 ilişkili tabloda** saklayan; RSS ile otomatik haber çeken; 3.000+ haber üzerinde SQL analizleri, dinamik filtreleme ve grafikler sunan web uygulaması.

**Ders:** Veritabanı Yönetim Sistemleri, dönem projesi  
**Öğretim elemanı:** Dr. Öğr. Üyesi Burcu Bektaş Güneş  
**Grup üyeleri:** Doğuemre Timuçin ([GitHub](https://github.com/douemretimucin/haber-analizi)), Muhammet Emre Arıcı ([GitHub](https://github.com/Fetvac1/haber-analizi))

![Ana sayfa](Screenshots/ana_sayfa.png)

## Özellikler
- Ana sayfa: kategori sekmeli gazete görünümü, son haberler ve en çok geçen kelimeler
- Dashboard: 6 gösterge, 8 görselleştirme, 7 filtre; grafiğe tıklayınca ilgili haberler açılır
- Haber ekleme, düzenleme, silme, arama; 7 tablo için yönetim ekranı
- SQL paneli: 30 hazır sorgu (18'i ileri düzey), kodu, parametreleri ve canlı sonucu
- Kaydedilenler: profil seçip haberleri sonra okumak için ayırma
- Yönetici girişi, karanlık ve aydınlık görünüm
- Raporlar: 6 farklı gruplama, grafik, CSV indirme, yazdırma
- RSS'ten otomatik haber çekme, temizleme, tekrar kontrolü ve çekim günlüğü

## Teknolojiler
| Katman | Teknoloji |
|---|---|
| Veritabanı | PostgreSQL 19 |
| Sunucu | Python 3.10+, Flask, psycopg 3 |
| Arayüz | HTML, CSS, JavaScript, Bootstrap 5 |
| Grafik | Chart.js 4 |
| Veri çekme | Requests, feedparser |

## Kurulum
Önce [PostgreSQL](https://www.postgresql.org/download/) ve [Python 3.10+](https://www.python.org/downloads/) kurulu olmalı. 

**Projeyi indirme:** GitHub sayfasında yeşil **Code** düğmesi > **Download ZIP**. ZIP'i açın ve terminali çıkan klasörün içinde açın.

**Mac**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python Scripts/kurulum.py
python SourceCode/app.py
```

**Windows (Komut İstemi)**
```bat
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python Scripts\kurulum.py
python SourceCode\app.py
```

`kurulum.py`, PostgreSQL şifrenizi sorar; `haber_analizi` veritabanını, tabloları ve verileri oluşturur. Ardından tarayıcıda **http://127.0.0.1:5050** adresini açın. İlk açılışta terminal bir yönetici şifresi sorar; bir şey yazmadan Enter'a basarsanız **12345** olur. Kapatmak için terminalde `Ctrl + C`.

> **Yönetim sayfasına giriş:** Sitede **Yönetim** menüsüne tıklayın, şifre olarak **`12345`** yazın. Bu yalnızca deneme şifresidir; `.env` dosyasındaki `YONETICI_SIFRESI` satırından değiştirilir. Diğer sayfalar şifresizdir.

Sonraki açılışlarda yalnızca `venv`'i etkinleştirip `python SourceCode/app.py` yazmak yeterlidir.

## Diğer komutlar
| Komut | Ne yapar? |
|---|---|
| `python Scripts/veri_cek.py` | RSS'ten yeni haberleri bir kez çeker |
| `python Scripts/veri_cek.py --tekrar 60` | Her 60 dakikada bir çeker |
| `python Scripts/guncelle.py` | Eski sürümle kurulmuş veritabanını silmeden günceller |
| `python Scripts/testler.py` | 20 test senaryosunu çalıştırır |
| `python Scripts/tumkodlar_uret.py` | `TumKodlar.sql` dosyasını yeniden üretir |

## Klasörler
| Dosya / klasör | İçerik |
|---|---|
| `Project_Report.pdf` | Proje raporu |
| `ER_Diagram.pdf` | Veritabanı ilişki diyagramı |
| `TumKodlar.sql` | Tablolar, veriler, INSERT/UPDATE/DELETE, View ve tüm sorgular |
| `Database.backup` | Veritabanı yedeği (pgAdmin: boş veritabanı > Restore) |
| `SourceCode/` | Web uygulaması |
| `Data/` | Paylaşımı serbest haber verisi ve test sonuçları |
| `Scripts/` | Kurulum, veri temizleme, veri çekme ve test kodları |

## Veri kaynakları
| Kaynak | Kullanım | Lisans / koşul |
|---|---|---|
| [UCI News Aggregator](https://archive.ics.uci.edu/dataset/359/news+aggregator) (Gasparetti, F.) | 3.000 haberlik arşiv: başlık, adres, yayıncı, kategori, yaklaşık tarih (10 Mart - 28 Ağustos 2014) | CC BY 4.0 |
| [TRT Haber RSS](https://www.trthaber.com/sitene_ekle.html) | Güncel Türkçe haberler (9 adres) | İçerik hakları TRT'ye aittir |
| [Anadolu Ajansı RSS](https://www.aa.com.tr) | Güncel Türkçe haberler (7 adres) | İçerik hakları AA'ya aittir |
| Diğer 22 kaynağın RSS adresleri ([liste](SourceCode/sql/ek_kaynaklar.sql)) | Güncel Türkçe ve İngilizce haberler (31 açık adres) | İçerik hakları yayıncılarına aittir |

UCI dosyası, [bu GitHub deposundaki](https://github.com/rntatsuya/UCI_News_Aggregator_Data_Set_Retriever) kopyasından alınmıştır. Seçilen 20 yayıncının temizlenmiş 27.721 haberinden 3.000'i rastgele örneklenmiştir (`Scripts/veri_temizle.py`).

RSS ile çekilen haber özetleri telif nedeniyle **bu depoya konmaz**; yalnızca kurulumu yapan kişinin kendi veritabanında durur. Kullanıcılar ve kaydettikleri haberler uydurma örnek veridir.

## Ekran görüntüleri
![Dashboard](Screenshots/dashboard.png)

| SQL paneli | Raporlar |
|---|---|
| ![SQL paneli](Screenshots/sql.png) | ![Raporlar](Screenshots/raporlar.png) |

## Güvenlik
Veritabanı şifresi `.env` dosyasında durur ve `.gitignore` sayesinde GitHub'a yüklenmez. Bütün kullanıcı girdileri parametreli SQL ile işlenir. Haber ekleme, silme ve veri çekme sayfaları yönetici şifresiyle korunur; şifre ilk açılışta sorulur ve `.env` dosyasında saklanır. Uygulama yalnızca kendi bilgisayarınızdan açılacak şekilde ayarlıdır.

## Yapay zekâ kullanımı
Kodların ve belgelerin ilk sürümü Claude (Anthropic) ile hazırlanmıştır. Ayrıntılar raporun 11. bölümündedir.
