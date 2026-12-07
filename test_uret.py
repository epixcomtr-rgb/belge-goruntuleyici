# -*- coding: utf-8 -*-
"""Test dosyaları üretir: PDF, şifreli PDF, UDF, çeşitli TIFF sıkıştırmaları,
JPG/PNG/BMP/GIF/WebP ve bilerek bozuk dosyalar.

Kullanım: python test_uret.py <klasör>
Klasöre ayrıca beklenen.txt yazar; içinde --check çıktısının son satırı
("Dosya: X  Sayfa: Y  Hata: Z") vardır. Sayılar dosyalar üretilirken
sayılır, görüntüleyici çalıştırılarak hesaplanmaz.
"""
import base64
import io
import os
import random
import tempfile
import struct
import sys
import zipfile
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib import pdfencrypt

SIFRE = "1234"


class Sayac:
    def __init__(self, klasor):
        self.klasor = klasor
        self.dosya = 0
        self.sayfa = 0
        self.hata = 0
        self.liste = []

    def yol(self, ad):
        return os.path.join(self.klasor, ad)

    def iyi(self, ad, sayfa):
        self.dosya += 1
        self.sayfa += sayfa
        self.liste.append("%-30s %d sayfa" % (ad, sayfa))

    def bozuk(self, ad):
        self.dosya += 1
        self.hata += 1
        self.liste.append("%-30s BOZUK (bilerek)" % ad)


def _yazi(draw, xy, metin, boyut=40, renk=0):
    try:
        font = ImageFont.load_default(size=boyut)
    except TypeError:
        font = ImageFont.load_default()
    draw.text(xy, metin, fill=renk, font=font)


def _sayfa_resmi(boyut, kip, no, toplam, etiket):
    if kip == "1":
        im = Image.new("L", boyut, 255)
    elif kip in ("L",):
        im = Image.new("L", boyut, 235)
    else:
        im = Image.new("RGB", boyut, (245, 240, 230))
    d = ImageDraw.Draw(im)
    g, y = boyut
    siyah = 0 if im.mode == "L" else (20, 30, 60)
    d.rectangle([10, 10, g - 11, y - 11], outline=siyah, width=4)
    _yazi(d, (40, 40), "%s - sayfa %d/%d" % (etiket, no, toplam), max(14, g // 20), siyah)
    for k in range(8):
        d.line([(40, 140 + k * (y - 200) // 8), (g - 40, 140 + k * (y - 200) // 8)], fill=siyah, width=2)
    if im.mode == "RGB":
        d.ellipse([g // 2 - 60, y // 2 - 60, g // 2 + 60, y // 2 + 60], fill=(200, 60, 40))
    if kip == "1":
        im = im.convert("1", dither=Image.NONE)
    elif kip == "RGB" or kip == "L":
        im = im.convert(kip)
    else:
        im = im.convert(kip)
    return im


def _tiff(s, ad, sayfa, kip, sikistirma, boyut=(850, 1100), dpi=(200, 200)):
    kareler = [_sayfa_resmi(boyut, kip, i + 1, sayfa, ad) for i in range(sayfa)]
    kareler[0].save(s.yol(ad), "TIFF", save_all=True, append_images=kareler[1:],
                    compression=sikistirma, dpi=dpi)
    s.iyi(ad, sayfa)


def _pdf(s, ad, sayfa, yatay=False, sifreli=False):
    boyut = landscape(A4) if yatay else A4
    sifreleme = pdfencrypt.StandardEncryption(SIFRE, ownerPassword="sahip", strength=128) if sifreli else None
    c = canvas.Canvas(s.yol(ad), pagesize=boyut, encrypt=sifreleme)
    for i in range(sayfa):
        c.setFont("Helvetica-Bold", 28)
        c.drawString(60, boyut[1] - 100, "%s - page %d/%d" % (ad, i + 1, sayfa))
        c.setFont("Helvetica", 12)
        for k in range(30):
            c.drawString(60, boyut[1] - 140 - k * 18, "Line %d of the test document." % (k + 1))
        c.setFillColorRGB(0.2, 0.4, 0.8)
        c.rect(boyut[0] - 200, 60, 120, 80, fill=1)
        c.showPage()
    c.save()
    s.iyi(ad, sayfa)


def _udf_xml(paragraflar, sayfa_sonu_once=(), tablo=None, resim=None, yatay=False):
    """paragraflar: [(metin, {biçim}), ...]. Basit ama gerçek UDF yapısında content.xml üretir."""
    metin = ""
    ogeler = []
    for i, (p, bicim) in enumerate(paragraflar):
        if i in sayfa_sonu_once:
            ogeler.append('<page-break startOffset="%d" length="1" />' % len(metin))
            metin += "\n"
        bas = len(metin)
        metin += p + "\n"
        oz = " ".join('%s="%s"' % (k, v) for k, v in bicim.items() if k in ("bold", "italic", "underline", "size", "family", "foreground"))
        poz = " ".join('%s="%s"' % (k, v) for k, v in bicim.items() if k in ("Alignment", "LeftIndent", "FirstLineIndent", "SpaceAbove", "SpaceBelow", "LineSpacing"))
        ogeler.append('<paragraph %s><content %s startOffset="%d" length="%d" /></paragraph>' % (poz, oz, bas, len(p) + 1))
    if resim is not None:
        bas = len(metin)
        metin += " \n"
        ogeler.append('<paragraph Alignment="1"><image imageData="%s" width="120" height="60" startOffset="%d" length="1" /></paragraph>' % (resim, bas))
    if tablo:
        satirlar = []
        for satir in tablo:
            hucreler = []
            for h in satir:
                bas = len(metin)
                metin += h + "\n"
                hucreler.append('<cell><paragraph><content startOffset="%d" length="%d" /></paragraph></cell>' % (bas, len(h) + 1))
            satirlar.append('<row rowName="r" rowType="dataRow">%s</row>' % "".join(hucreler))
        ogeler.append('<table tableName="Sabit" columnCount="%d" columnSpans="150,300" border="borderCell">%s</table>'
                      % (len(tablo[0]), "".join(satirlar)))
    return ('<?xml version="1.0" encoding="UTF-8" ?>\n'
            '<template format_id="1.8">\n'
            '<content><![CDATA[%s]]></content>\n'
            '<properties><pageFormat mediaSizeName="1" leftMargin="70.875" rightMargin="70.875" '
            'topMargin="56.7" bottomMargin="56.7" paperOrientation="%s" headerFOffset="20.0" footerFOffset="20.0" /></properties>\n'
            '<elements resolver="hvl-default">%s</elements>\n'
            '<styles><style name="default" description="Geçerli" family="Dialog" size="12" bold="false" italic="false" foreground="-13421773" />'
            '<style name="hvl-default" family="Times New Roman" size="12" description="Gövde" /></styles>\n'
            '</template>\n') % (metin, "0" if yatay else "1", "\n".join(ogeler))


def _udf(s, ad, xml, sayfa):
    with zipfile.ZipFile(s.yol(ad), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("content.xml", xml.encode("utf-8"))
    s.iyi(ad, sayfa)


def _tiff_son_kayit_bozuk(s, ad, sayfa):
    """Sonuna genişlik/yükseklik etiketi olmayan bir sayfa kaydı (IFD) eklenmiş TIFF.
    Bazı tarayıcı/faks programları böyle dosya üretir; sağlam sayfalar açılmalı."""
    kareler = [_sayfa_resmi((600, 800), "1", i + 1, sayfa, ad) for i in range(sayfa)]
    b = io.BytesIO()
    kareler[0].save(b, "TIFF", save_all=True, append_images=kareler[1:], compression="group4", dpi=(200, 200))
    v = bytearray(b.getvalue())
    off = struct.unpack_from("<I", v, 4)[0]
    while True:
        n = struct.unpack_from("<H", v, off)[0]
        p = off + 2 + n * 12
        sonraki = struct.unpack_from("<I", v, p)[0]
        if sonraki == 0:
            break
        off = sonraki
    if len(v) % 2:
        v += b"\0"
    yeni = len(v)
    v += struct.pack("<H", 1) + struct.pack("<HHII", 259, 3, 1, 1) + struct.pack("<I", 0)
    struct.pack_into("<I", v, p, yeni)
    with open(s.yol(ad), "wb") as f:
        f.write(v)
    s.iyi(ad, sayfa)


def rar4_yaz(yol, dosyalar):
    """Sıkıştırmasız (store) RAR 4 arşivi yazar: [(arşivdeki ad, bayt), ...].
    RAR oluşturan araç her yerde bulunmadığı için test arşivi böyle üretilir;
    okuma tarafı yine 7-Zip'tir. Adlar ASCII olmalı."""
    import zlib

    def blok(tur, bayrak, govde):
        h = struct.pack("<BHH", tur, bayrak, 7 + len(govde)) + govde
        return struct.pack("<H", zlib.crc32(h) & 0xFFFF) + h

    zaman = ((2026 - 1980) << 25) | (12 << 21) | (7 << 16) | (10 << 11)

    def baslik(ad, veri, klasor=False):
        isim = ad.replace("/", "\\").encode("ascii")
        govde = struct.pack("<IIBIIBBHI", len(veri), len(veri), 2, zlib.crc32(veri) & 0xFFFFFFFF, zaman,
                            20, 0x30, len(isim), 0x10 if klasor else 0x20) + isim
        return blok(0x74, 0x8000 | (0x00E0 if klasor else 0), govde)

    cikti = bytearray(b"Rar!\x1a\x07\x00")
    cikti += blok(0x73, 0, struct.pack("<HI", 0, 0))
    klasorler = set()
    for ad, veri in dosyalar:
        parcalar = ad.split("/")
        for i in range(1, len(parcalar)):
            k = "/".join(parcalar[:i])
            if k not in klasorler:
                klasorler.add(k)
                cikti += baslik(k, b"", klasor=True)
        cikti += baslik(ad, veri) + veri
    cikti += blok(0x7B, 0, b"")
    with open(yol, "wb") as f:
        f.write(cikti)


def _oku(yol):
    with open(yol, "rb") as f:
        return f.read()


def arsivleri_uret(klasor):
    """klasor/arsiv/ altına test arşivleri ve arsiv_beklenen.txt yazar.
    Satır biçimi: ad  açılacak_belge_sayısı  toplam_sayfa"""
    hedef = os.path.join(klasor, "arsiv")
    os.makedirs(hedef, exist_ok=True)
    for ad in os.listdir(hedef):
        if os.path.isfile(os.path.join(hedef, ad)):
            os.remove(os.path.join(hedef, ad))
    k = lambda ad: _oku(os.path.join(klasor, ad))  # noqa: E731
    beklenen = []

    # 1) İç içe: ZIP içinde klasörler, desteklenmeyen dosya ve bir RAR
    ic_rar = os.path.join(hedef, "_ic.rar")
    rar4_yaz(ic_rar, [("faks.tif", k("tiff_g3_faks.tif")), ("foto.jpg", k("resim_foto.jpg"))])
    with zipfile.ZipFile(os.path.join(hedef, "dava_dosyasi.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Dava 2026/Dilekçe.udf", k("udf_dilekce.udf"))
        z.writestr("Dava 2026/Ekler/tebligat.tif", k("tiff_g4.tif"))
        z.writestr("Dava 2026/Ekler/karar.pdf", k("pdf_cok.pdf"))
        z.writestr("notlar.txt", "Bu dosya görüntülenemez, yalnızca kaydedilebilir.\n".encode("utf-8"))
        z.write(ic_rar, "ic/ekler.rar")
    os.remove(ic_rar)
    beklenen.append(("dava_dosyasi.zip", 5, 1 + 4 + 6 + 3 + 1))

    # 2) Eski Türkçe Windows zip'i: adlar UTF-8 işaretsiz, cp857
    adlar = [("Tutanak_çğışöü.tif", "tiff_lzw.tif"), ("Klasör/Ek_İ.pdf", "pdf_tek.pdf")]
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for i, (ad, kaynak) in enumerate(adlar):
            z.writestr("Q%02d" % i + "#" * (len(ad.encode("cp857")) - 3), k(kaynak))
    v = tampon.getvalue()
    for i, (ad, _k) in enumerate(adlar):
        yer = ("Q%02d" % i + "#" * (len(ad.encode("cp857")) - 3)).encode("ascii")
        assert v.count(yer) == 2, "yer tutucu ad iki kez (yerel + merkezi) geçmeli"
        v = v.replace(yer, ad.encode("cp857"))
    with open(os.path.join(hedef, "eski_turkce.zip"), "wb") as f:
        f.write(v)
    beklenen.append(("eski_turkce.zip", 2, 3 + 1))

    # 3) RAR (WinRAR) arşivi, klasörlü
    rar4_yaz(os.path.join(hedef, "belgeler.rar"), [
        ("Tarama/sayfa1.tif", k("tiff_jpeg.tif")), ("Tarama/sayfa2.tif", k("tiff_packbits.tif")),
        ("rapor.pdf", k("pdf_yatay.pdf")), ("oku.txt", b"metin\n")])
    beklenen.append(("belgeler.rar", 3, 2 + 2 + 2))

    # 4) Şifreli arşivler (şifre 1234): 7-Zip varsa
    import arsiv
    yedizip = arsiv.yedizip_yolu()
    if yedizip:
        import subprocess
        gecici = tempfile.mkdtemp(prefix="bg_test_")
        for ad in ("pdf_tek.pdf", "resim_foto.png", "udf_4sayfa.udf"):
            with open(os.path.join(gecici, ad), "wb") as f:
                f.write(k(ad))
        subprocess.run([yedizip, "a", "-tzip", "-p" + SIFRE, "-mem=AES256", os.path.join(hedef, "sifreli_aes.zip"),
                        os.path.join(gecici, "pdf_tek.pdf"), os.path.join(gecici, "resim_foto.png")],
                       check=True, stdout=subprocess.DEVNULL)
        beklenen.append(("sifreli_aes.zip", 2, 2))
        subprocess.run([yedizip, "a", "-t7z", "-p" + SIFRE, "-mhe=on", os.path.join(hedef, "sifreli.7z"),
                        os.path.join(gecici, "udf_4sayfa.udf")], check=True, stdout=subprocess.DEVNULL)
        beklenen.append(("sifreli.7z", 1, 4))
        for ad in os.listdir(gecici):
            os.remove(os.path.join(gecici, ad))
        os.rmdir(gecici)

    # 5) Tehlikeli yollar ve görüntülenemeyen dosyalar (MP4): klasöre çıkarma sınaması için.
    #    Hiçbir dosya hedef klasörün dışına yazılmamalı; belge yok, yalnızca çıkarılır.
    rnd = random.Random(7)
    video = bytes(rnd.randrange(256) for _ in range(300000))
    with zipfile.ZipFile(os.path.join(hedef, "tehlikeli.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("../../kacak.txt", b"disari kacmaya calisan dosya\n")
        z.writestr("/mutlak.txt", b"mutlak yol\n")
        z.writestr("C:\\win.txt", b"surucu harfi\n")
        z.writestr("a/../../b.txt", b"ara kacis\n")
        z.writestr("CON.txt", b"windows ayrilmis ad\n")
        z.writestr("video.mp4", video)
        z.writestr("Klasör/İç Klasör/çekim.mp4", video[:5000])
        z.writestr("x/y/aynı.txt", b"bir\n")
        z.writestr("z/aynı.txt", b"iki\n")
    beklenen.append(("tehlikeli.zip", 0, 0))

    with open(os.path.join(hedef, "arsiv_beklenen.txt"), "w", encoding="utf-8") as f:
        for b in beklenen:
            f.write("%s %d %d\n" % b)
    return beklenen


OCR_SATIRLAR = ["T.C. ANTALYA 3. ASLİYE HUKUK MAHKEMESİ", "Davacı: Çağrı Şükrü Öztürk",
                "Konu: Tebligat ve ödeme emri itirazı", "Dilekçe tarihi: 07.12.2026"]
OCR_KELIMELER = ["ANTALYA", "ASLİYE", "MAHKEMESİ", "Davacı", "Çağrı", "Şükrü", "Öztürk", "Tebligat",
                 "ödeme", "itirazı", "Dilekçe", "07.12.2026"]


def _yazi_tipi(boy):
    adaylar = [os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "arial.ttf"),
               "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
               "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"]
    for a in adaylar:
        if os.path.isfile(a):
            return ImageFont.truetype(a, boy)
    return ImageFont.load_default(size=boy)


def ocr_sayfasi(s):
    """300 dpi A5 boyutunda, Türkçe karakterli 4 satırlık 'taranmış' sayfa."""
    im = Image.new("L", (1748, 1240), 255)
    d = ImageDraw.Draw(im)
    font = _yazi_tipi(58)
    for k, satir in enumerate(OCR_SATIRLAR):
        d.text((120, 160 + k * 150), satir, fill=0, font=font)
    im.save(s.yol("ocr_turkce.png"), dpi=(300, 300))
    s.iyi("ocr_turkce.png", 1)
    im.save(s.yol("ocr_taranmis.pdf"), "PDF", resolution=300)
    s.iyi("ocr_taranmis.pdf", 1)
    with open(s.yol("ocr_beklenen.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(OCR_KELIMELER) + "\n")


def uret(klasor):
    os.makedirs(klasor, exist_ok=True)
    for n in os.listdir(klasor):
        p = os.path.join(klasor, n)
        if os.path.isfile(p):
            os.remove(p)
    s = Sayac(klasor)
    rnd = random.Random(1234)

    # ---------------- PDF (5 dosya)
    _pdf(s, "pdf_tek.pdf", 1)
    _pdf(s, "pdf_cok.pdf", 6)
    _pdf(s, "pdf_yatay.pdf", 2, yatay=True)
    _pdf(s, "pdf_sifreli.pdf", 3, sifreli=True)
    _pdf(s, "pdf_uzun.pdf", 12)

    # ---------------- UDF (5 dosya)
    tr = "Çağrı Şükrü Öztürk İğneada'da ılık gün; ÇĞİÖŞÜ çğıöşü"
    dilekce = [
        ("ANTALYA 3. ASLİYE HUKUK MAHKEMESİ'NE", {"bold": "true", "Alignment": "1", "size": "13"}),
        ("", {}),
        ("DAVACI      : " + tr, {"family": "Times New Roman"}),
        ("KONU        : Test amaçlı örnek dilekçe.", {"italic": "true"}),
        ("AÇIKLAMALAR : " + ("Bu paragraf iki yana yaslanmış uzun bir metindir. " * 8), {"Alignment": "3", "FirstLineIndent": "35", "LineSpacing": "0.5"}),
        ("Altı çizili ve renkli satır.", {"underline": "true", "foreground": "-65536"}),
        ("Saygılarımla.", {"Alignment": "2", "SpaceAbove": "20"}),
    ]
    _udf(s, "udf_dilekce.udf", _udf_xml(dilekce), 1)
    sayfali = [("Bölüm %d - %s" % (k + 1, tr), {"bold": "true", "size": "14"}) for k in range(4)]
    _udf(s, "udf_4sayfa.udf", _udf_xml(sayfali, sayfa_sonu_once=(1, 2, 3)), 4)
    _udf(s, "udf_yatay.udf", _udf_xml([("Yatay sayfa " + tr, {"Alignment": "1"})], yatay=True), 1)
    png = io.BytesIO()
    _sayfa_resmi((240, 120), "RGB", 1, 1, "logo").save(png, "PNG")
    _udf(s, "udf_tablo_resim.udf",
         _udf_xml([("Tablolu belge", {"bold": "true"})],
                  tablo=[["Sıra", "Açıklama"], ["1", "İlk satır " + tr], ["2", "İkinci satır"]],
                  resim=base64.b64encode(png.getvalue()).decode("ascii")), 1)
    imzali = io.BytesIO()
    with zipfile.ZipFile(s.yol("udf_imzali.udf"), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("content.xml", _udf_xml([("İmzalı belge örneği " + tr, {})]).encode("utf-8"))
        z.writestr("sign.sgn", b"\x30\x82\x01\x00" + bytes(rnd.randrange(256) for _ in range(256)))
    s.iyi("udf_imzali.udf", 1)

    # ---------------- TIFF (10 dosya)
    _tiff(s, "tiff_g4.tif", 4, "1", "group4", dpi=(200, 200))
    _tiff(s, "tiff_g3_faks.tif", 3, "1", "group3", boyut=(1728, 1100), dpi=(204, 98))
    _tiff(s, "tiff_lzw.tif", 3, "RGB", "tiff_lzw")
    _tiff(s, "tiff_jpeg.tif", 2, "RGB", "jpeg")
    _tiff(s, "tiff_packbits.tif", 2, "L", "packbits")
    _tiff(s, "tiff_deflate.tif", 2, "RGB", "tiff_adobe_deflate")
    _tiff(s, "tiff_sikistirmasiz.tiff", 1, "L", None)
    _tiff(s, "tiff_cmyk.tif", 1, "CMYK", "tiff_lzw")
    _tiff(s, "tiff_g4_uzun.tif", 20, "1", "group4", boyut=(400, 560), dpi=(100, 100))
    _tiff_son_kayit_bozuk(s, "tiff_son_kayit_bozuk.tif", 2)

    # ---------------- Resimler (14 dosya)
    foto = _sayfa_resmi((1200, 800), "RGB", 1, 1, "foto")
    foto.save(s.yol("resim_foto.jpg"), "JPEG", quality=85); s.iyi("resim_foto.jpg", 1)
    foto.convert("L").save(s.yol("resim_gri.jpeg"), "JPEG"); s.iyi("resim_gri.jpeg", 1)
    exif = Image.Exif(); exif[0x0112] = 6
    foto.save(s.yol("resim_exif_dondur.jpg"), "JPEG", exif=exif); s.iyi("resim_exif_dondur.jpg", 1)
    foto.save(s.yol("resim_foto.png"), "PNG"); s.iyi("resim_foto.png", 1)
    seffaf = foto.convert("RGBA"); seffaf.putalpha(128)
    seffaf.save(s.yol("resim_seffaf.png"), "PNG"); s.iyi("resim_seffaf.png", 1)
    foto.convert("P", palette=Image.ADAPTIVE).save(s.yol("resim_palet.png")); s.iyi("resim_palet.png", 1)
    Image.linear_gradient("L").resize((300, 300)).convert("I").point(lambda v: v * 256).convert("I;16") \
        .save(s.yol("resim_16bit.png")); s.iyi("resim_16bit.png", 1)
    foto.save(s.yol("resim_foto.bmp"), "BMP"); s.iyi("resim_foto.bmp", 1)
    foto.convert("1").save(s.yol("resim_1bit.bmp"), "BMP"); s.iyi("resim_1bit.bmp", 1)
    kareler = [_sayfa_resmi((400, 300), "RGB", i + 1, 3, "gif").convert("P", palette=Image.ADAPTIVE) for i in range(3)]
    kareler[0].save(s.yol("resim_anim.gif"), save_all=True, append_images=kareler[1:], duration=300, loop=0)
    s.iyi("resim_anim.gif", 3)
    kareler[0].save(s.yol("resim_tek.gif")); s.iyi("resim_tek.gif", 1)
    foto.save(s.yol("resim_foto.webp"), "WEBP", quality=80); s.iyi("resim_foto.webp", 1)
    w = [Image.new("RGB", (300, 200), renk) for renk in ((200, 40, 40), (40, 40, 200))]
    for i, k in enumerate(w):
        _yazi(ImageDraw.Draw(k), (20, 20), "webp %d/2" % (i + 1), 30, (255, 255, 255))
    w[0].save(s.yol("resim_anim.webp"), "WEBP", save_all=True, append_images=w[1:],
              duration=400, lossless=True, minimize_size=False, allow_mixed=False)
    s.iyi("resim_anim.webp", 2)
    seffaf.save(s.yol("resim_seffaf.webp"), "WEBP", lossless=True); s.iyi("resim_seffaf.webp", 1)

    # ---------------- Sabit TIFF örnekleri (test_ek/, ek_uret.py ile üretildi)
    # Faks bit sırası, 2D G3, döşemeli TIFF, tahmincili LZW/Deflate, YCbCr JPEG ve
    # bozuk/eksik sayfa kaydı olan dosyalar. Bozuk kayıtlı olanlarda sağlam sayfalar açılmalı.
    import shutil
    ek = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ek")
    with open(os.path.join(ek, "beklenen.txt"), encoding="utf-8") as f:
        for satir in f:
            if not satir.strip() or satir.startswith("#"):
                continue
            ad, n = satir.split()[:2]
            shutil.copyfile(os.path.join(ek, ad), s.yol(ad))
            s.iyi(ad, int(n))

    # ---------------- OCR: metin katmanı olmayan "taranmış" sayfa (resim + yalnız resimden PDF)
    ocr_sayfasi(s)

    # ---------------- Bilerek bozuk (5 dosya)
    with open(s.yol("bozuk_kesik.pdf"), "wb") as f:
        f.write(b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R")
    s.bozuk("bozuk_kesik.pdf")
    open(s.yol("bozuk_bos.tif"), "wb").close()
    s.bozuk("bozuk_bos.tif")
    with open(s.yol("bozuk_zip_degil.udf"), "wb") as f:
        f.write(b"PK\x03\x04" + bytes(rnd.randrange(256) for _ in range(300)))
    s.bozuk("bozuk_zip_degil.udf")
    with open(s.yol("bozuk_metin.png"), "w", encoding="utf-8") as f:
        f.write("Bu bir resim değil, düz metin.\n")
    s.bozuk("bozuk_metin.png")
    with zipfile.ZipFile(s.yol("bozuk_xml.udf"), "w") as z:
        z.writestr("content.xml", "<template><content><![CDATA[yarım")
    s.bozuk("bozuk_xml.udf")

    arsivler = arsivleri_uret(klasor)
    ozet = "Dosya: %d  Sayfa: %d  Hata: %d" % (s.dosya, s.sayfa, s.hata)
    with open(os.path.join(klasor, "beklenen.txt"), "w", encoding="utf-8") as f:
        f.write(ozet + "\n")
    with open(os.path.join(klasor, "liste.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(s.liste) + "\n")
        for b in arsivler:
            f.write("arsiv/%-24s %d belge, %d sayfa\n" % b)
    return ozet


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanım: python test_uret.py <klasör>")
        sys.exit(2)
    print(uret(sys.argv[1]))
