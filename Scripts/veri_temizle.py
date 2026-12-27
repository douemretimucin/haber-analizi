"""UCI News Aggregator ham dosyasından (newsCorpora.csv) temiz örneklem üretir.

Kullanım:  python Scripts/veri_temizle.py newsCorpora.csv
Çıktı   :  Data/haberler_uci.csv  ve  Data/temizleme_ozeti.json

Bu script'i çalıştırmanız gerekmez; temizlenmiş dosya zaten Data/ klasöründedir.
Verinin nasıl hazırlandığını göstermek ve tekrar üretebilmek için buradadır.
"""
import csv
import html
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "Data"
ORNEK_SAYISI = 3000
TOHUM = 2026  # aynı tohum = her çalıştırmada aynı örneklem

# Seçtiğimiz yayıncılar: (veri setindeki ad -> bizdeki ad)
KAYNAKLAR = {
    "Reuters": "Reuters", "The Guardian": "The Guardian", "BBC News": "BBC News",
    "Daily Mail": "Daily Mail", "The Independent": "The Independent",
    "Los Angeles Times": "Los Angeles Times", "Forbes": "Forbes", "Bloomberg": "Bloomberg",
    "TIME": "TIME", "USA TODAY": "USA TODAY", "CNET": "CNET", "CBS News": "CBS News",
    "Times of India": "Times of India", "NDTV": "NDTV", "Business Standard": "Business Standard",
    "Irish Independent": "Irish Independent", "CTV News": "CTV News",
    "The Globe and Mail": "The Globe and Mail", "Sydney Morning Herald": "Sydney Morning Herald",
    "Independent Online": "Independent Online",
}
KATEGORILER = {"b": "Ekonomi", "t": "Bilim ve Teknoloji", "e": "Eğlence", "m": "Sağlık"}


def temizle(metin):
    """HTML kodlarını, ters bölüleri ve fazla boşlukları temizler."""
    metin = html.unescape(metin.replace("\\", ""))
    return re.sub(r"\s+", " ", metin).strip()


def main(ham_dosya):
    sayac = dict(okunan=0, kaynak_disi=0, bozuk_satir=0, bozuk_url=0, kisa_baslik=0, tekrar=0)
    gorulen_url, gorulen_baslik, temiz = set(), set(), []
    with open(ham_dosya, encoding="utf-8", errors="replace") as f:
        for satir in f:
            sayac["okunan"] += 1
            p = satir.rstrip("\n").split("\t")
            if len(p) != 8 or p[4] not in KATEGORILER or not p[7].isdigit():
                sayac["bozuk_satir"] += 1
                continue
            yayinci = temizle(p[3])
            if yayinci not in KAYNAKLAR:
                sayac["kaynak_disi"] += 1
                continue
            baslik, url = temizle(p[1]), p[2].replace("\\", "").strip()
            if not re.match(r"^https?://\S+$", url) or len(url) > 600:
                sayac["bozuk_url"] += 1
                continue
            if len(baslik) < 15 or "\ufffd" in baslik:
                sayac["kisa_baslik"] += 1
                continue
            anahtar = (yayinci, baslik.lower())
            if url in gorulen_url or anahtar in gorulen_baslik:
                sayac["tekrar"] += 1
                continue
            gorulen_url.add(url)
            gorulen_baslik.add(anahtar)
            tarih = datetime.fromtimestamp(int(p[7]) / 1000, tz=timezone.utc)
            temiz.append((KAYNAKLAR[yayinci], KATEGORILER[p[4]], baslik, url,
                          tarih.isoformat(timespec="seconds")))
    sayac["temiz_havuz"] = len(temiz)
    # Basit rastgele örneklem: kaynak ve kategorilerin gerçek oranları korunur.
    secilen = sorted(random.Random(TOHUM).sample(temiz, ORNEK_SAYISI), key=lambda r: r[4])
    sayac["secilen"] = len(secilen)
    with open(DATA / "haberler_uci.csv", "w", newline="", encoding="utf-8") as f:
        y = csv.writer(f)
        y.writerow(["kaynak", "kategori", "baslik", "haber_url", "yayin_tarihi"])
        y.writerows(secilen)
    (DATA / "temizleme_ozeti.json").write_text(json.dumps(sayac, indent=2), encoding="utf-8")
    print(json.dumps(sayac, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
