"""Başlık ve özetten anahtar kelime çıkarma."""
import re
from collections import Counter

# Tek başına anlam taşımayan, sayılmaması gereken kelimeler.
DURAK = set("""
the and for with from that this are was were has have had not but you your his her its our their they them
who what when where why how which will would could should can may might says say said see get gets got new
more most than then over under after before into out off about against amid among between during through
all any some one two three first last just now still also too very own back down here there been being does
did don doesn isn won didn let make makes made take takes report reports news update updates video photos
photo watch live top day days week month year years today per via his him she he we us it is in on at to of
by as an or if no so up be do my me vs ll re ve amp say according near set way may like big next
bir ve ile için bu da de mi mı mu mü ne ya ki en çok daha gibi kadar sonra önce göre olan olarak oldu
olduğu olacak edildi etti eden ederek yeni ise ancak ama hem her şu o biz siz ben sen onlar var yok değil
son ilk iki üç bin yüzde tüm bazı diğer üzere üzerinde arasında tarafından karşı dedi söyledi açıkladı
yaptı yapılan yapıldı verdi aldı geldi başladı devam ediyor nedir nasıl neden kim hangi işte oldu olduğunu
ettiği ettiğini bulunan yer aldı gün saat yıl ay haber haberi haberleri kez biri içinde dolayısıyla
""".split())
# Türkçe haberlerde konu anlatmayan sık kelimeler
DURAK_TR = set("""kendi şimdi hangi neden nasıl yine artık bile böyle şöyle öyle hiç hep çok daha kadar beri rağmen
karşın ayrıca ayrı bugün dün yarın yıllık aylık günlük bütün tamamı yaklaşık toplam yapan yapmak yapılması olması
olmak olmadığı olduğunu edilen edilmesi etmek alan alınan alındı veren verilen gelen giden çıkan kalan
bulunuyor sayesinde birlikte itibaren boyunca nedeniyle amacıyla kapsamında ilişkin yönelik üzerine altında
önünde içindeki arasındaki tarihinde saatlerinde sırasında yılında yılın ayında günü yılı isim ismi büyük küçük
milyon milyar binden fazla az geçen gelecek devam""".split())
# Haber başlıklarındaki çekimli fiiller: açıklandı, açıldı, başladı, yükseldi, artıyor, yapılacak...
FIIL_TR = re.compile(r"^.{2,}(?:[ae]nd[ıi]|[ıiuü][ln]d[ıiuü]|[ıiuü]rd[ıiuü]|[ae]rd[ıi]|[lmny][ae]d[ıi]|[ae]ld[ıi]|[ıiuü]ştü|"
                     r"[ae]tt[ıi]|[ıi]tt[ıi]|[ıi]kt[ıi]|[ıiuü]yor(?:lar)?|[ae]ca[kğ]|[ae]ce[kğ]|m[ıiuü]şt[ıiuü]r?|"
                     r"[dt][ıiuü]l[ae]r|m[ae]kt[ae](?:d[ıi]r)?|[ae]c[ae]k(?:l[ae]r)?)$")
KELIME = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")


def kucult(metin):
    """Türkçe'ye uygun küçük harf: metinde Türkçe harf varsa I -> ı olur."""
    if re.search(r"[çğışöüÇĞİŞÖÜ]", metin):
        metin = metin.replace("I", "ı")
    return metin.replace("İ", "i").lower()


# ---- Türkçe'ye duyarsız arama ----
# "istanbul", "İstanbul" ve "ISTANBUL" aynı sonucu versin; "saglik" yazan "sağlık"ı bulsun.
_HARF = ("ÇĞIİÖŞÜÂÎÛçğıöşüâîû", "cgiiosuaiucgiosuaiu")


def katla(metin):
    """Türkçe harfleri sadeleştirip küçültür: 'Şampiyon' -> 'sampiyon'"""
    return metin.translate(str.maketrans(*_HARF)).lower()


def katla_sql(ifade):
    """katla() işleminin SQL karşılığı."""
    return f"LOWER(TRANSLATE({ifade}, '{_HARF[0]}', '{_HARF[1]}'))"


def like_kacis(metin):
    """Kullanıcının yazdığı % ve _ işaretleri joker sayılmasın, düz karakter olarak aransın."""
    return re.sub(r"([\\%_])", r"\\\1", metin)


def anahtar_kelimeler(baslik, ozet="", en_fazla=8):
    """{'kelime': geçiş_sayısı} döndürür. Önce başlıktaki kelimeler alınır."""
    # Ek ayıran kesme işaretinden sonrasını atar: Apple's -> Apple, Türkiye'de -> Türkiye
    ayir = lambda m: KELIME.findall(kucult(re.sub(r"['’]\w*", "", m or "")))
    turkce = re.search(r"[çğışöüÇĞİŞÖÜ]", f"{baslik} {ozet or ''}") is not None
    uygun = lambda k: (3 <= len(k) <= 60 and k not in DURAK
                       and not (turkce and (k in DURAK_TR or FIIL_TR.match(k))))
    baslikta = [k for k in ayir(baslik) if uygun(k)]
    sayim = Counter(baslikta + [k for k in ayir(ozet) if uygun(k)])
    once = list(dict.fromkeys(baslikta))
    ozette = [k for k, n in sayim.most_common() if k not in once and n > 1]
    return {k: sayim[k] for k in (once + ozette)[:en_fazla]}
