"""Veritabanı bağlantısı. Şifre kodda değil, .env dosyasında durur."""
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

KOK = Path(__file__).resolve().parent.parent
load_dotenv(KOK / ".env")


def env_ekle(ad, deger):
    """.env dosyasına yeni bir ayar ekler (tek tırnak içinde, # veya boşluk bozmasın diye)."""
    yol = KOK / ".env"
    eski = yol.read_text(encoding="utf-8") if yol.exists() else ""
    kacisli = deger.replace("\\", "\\\\").replace("'", "\\'")
    yol.write_text(f"{eski.rstrip()}\n{ad}='{kacisli}'\n".lstrip(), encoding="utf-8")
    os.environ[ad] = deger


def ayarlar(veritabani=None):
    return dict(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        dbname=veritabani or os.getenv("DB_NAME", "haber_analizi"),
    )


def baglan(veritabani=None, **ek):
    """with baglan() as conn: ...  Hata olmazsa kaydeder (commit), olursa geri alır (rollback)."""
    return psycopg.connect(**ayarlar(veritabani), row_factory=dict_row, connect_timeout=5,
                           options="-c timezone=Europe/Istanbul", **ek)
