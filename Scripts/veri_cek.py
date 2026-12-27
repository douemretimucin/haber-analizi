"""Aktif RSS adreslerinden yeni haberleri çeker.

Bir kez çekmek için        :  python Scripts/veri_cek.py
Her 60 dakikada bir çekmek :  python Scripts/veri_cek.py --tekrar 60   (durdurmak için Ctrl + C)
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "SourceCode"))
from db import baglan  # noqa: E402
from rss import hepsini_cek  # noqa: E402


def bir_tur():
    with baglan() as conn:
        sonuclar = hepsini_cek(conn)
    for s in sonuclar:
        durum = f"HATA: {s['hata']}" if s["hata"] else f"{s['bulunan']} bulundu, {s['eklenen']} yeni eklendi"
        print(f"  {s['url']}\n     -> {durum}")
    print(f"Toplam yeni haber: {sum(s['eklenen'] for s in sonuclar)}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="RSS'ten haber çeker")
    p.add_argument("--tekrar", type=int, metavar="DAKIKA", help="kaç dakikada bir tekrar etsin")
    a = p.parse_args()
    if a.tekrar is not None and a.tekrar < 5:
        p.error("Sitelere yük olmamak için en az 5 dakika verin.")
    while True:
        bir_tur()
        if not a.tekrar:
            break
        print(f"{a.tekrar} dakika bekleniyor...")
        time.sleep(a.tekrar * 60)
