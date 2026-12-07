# -*- coding: utf-8 -*-
"""UYAP UDF dosyasını vektörel PDF'e çevirir.

UDF, içinde content.xml bulunan bir zip arşividir. content.xml'de bütün metin
tek bir CDATA bloğunda durur; <elements> altındaki paragraf, tablo ve resim
öğeleri bu metne startOffset/length ile başvurur ve biçimi taşır.
Çıktı reportlab ile üretilir; yazılar vektör olarak kalır.
"""
import base64
import io
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, A3, A5, LETTER, LEGAL, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, PageBreak,
                                Paragraph, Spacer, Table, TableStyle, Image as RLImage)


class UdfHatasi(Exception):
    pass


# --------------------------------------------------------------------------
# Yazı tipleri
# --------------------------------------------------------------------------
_WIN_DOSYALARI = {
    "times new roman": ("times", "timesbd", "timesi", "timesbi"),
    "arial": ("arial", "arialbd", "ariali", "arialbi"),
    "calibri": ("calibri", "calibrib", "calibrii", "calibriz"),
    "cambria": ("cambria", "cambriab", "cambriai", "cambriaz"),
    "tahoma": ("tahoma", "tahomabd", None, None),
    "verdana": ("verdana", "verdanab", "verdanai", "verdanaz"),
    "courier new": ("cour", "courbd", "couri", "courbi"),
    "georgia": ("georgia", "georgiab", "georgiai", "georgiaz"),
    "trebuchet ms": ("trebuc", "trebucbd", "trebucit", "trebucbi"),
    "segoe ui": ("segoeui", "segoeuib", "segoeuii", "segoeuiz"),
}
_LINUX_SERIF = ("LiberationSerif-Regular", "LiberationSerif-Bold",
                "LiberationSerif-Italic", "LiberationSerif-BoldItalic")
_LINUX_SANS = ("LiberationSans-Regular", "LiberationSans-Bold",
               "LiberationSans-Italic", "LiberationSans-BoldItalic")
_LINUX_MONO = ("LiberationMono-Regular", "LiberationMono-Bold",
               "LiberationMono-Italic", "LiberationMono-BoldItalic")
_DEJAVU_SERIF = ("DejaVuSerif", "DejaVuSerif-Bold", "DejaVuSerif-Italic", "DejaVuSerif-BoldItalic")
_DEJAVU_SANS = ("DejaVuSans", "DejaVuSans-Bold", "DejaVuSans-Oblique", "DejaVuSans-BoldOblique")

_SERIF_ADLARI = ("times", "serif", "roman", "garamond", "georgia", "cambria", "book")
_MONO_ADLARI = ("courier", "mono", "consol")


def _font_klasorleri():
    yerler = []
    windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot")
    if windir:
        yerler.append(os.path.join(windir, "Fonts"))
    yerel = os.environ.get("LOCALAPPDATA")
    if yerel:
        yerler.append(os.path.join(yerel, "Microsoft", "Windows", "Fonts"))
    if getattr(sys, "frozen", False):
        yerler.append(os.path.join(getattr(sys, "_MEIPASS", ""), "fonts"))
    yerler.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts"))
    for kok in ("/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts")):
        if os.path.isdir(kok):
            for d, _alt, _dosyalar in os.walk(kok):
                yerler.append(d)
    return [y for y in yerler if os.path.isdir(y)]


_KLASORLER = None
_KAYITLI = {}


def _bul(ad):
    global _KLASORLER
    if ad is None:
        return None
    if _KLASORLER is None:
        _KLASORLER = _font_klasorleri()
    for k in _KLASORLER:
        for uz in (".ttf", ".TTF"):
            yol = os.path.join(k, ad + uz)
            if os.path.isfile(yol):
                return yol
    return None


def _aday_listeleri(aile):
    a = (aile or "").strip().lower()
    adaylar = []
    if a in _WIN_DOSYALARI:
        adaylar.append(_WIN_DOSYALARI[a])
    if any(s in a for s in _MONO_ADLARI):
        adaylar += [_WIN_DOSYALARI["courier new"], _LINUX_MONO]
    elif any(s in a for s in _SERIF_ADLARI):
        adaylar += [_WIN_DOSYALARI["times new roman"], _LINUX_SERIF, _DEJAVU_SERIF]
    adaylar += [_WIN_DOSYALARI["arial"], _LINUX_SANS, _DEJAVU_SANS,
                _WIN_DOSYALARI["times new roman"], _LINUX_SERIF, _DEJAVU_SERIF]
    return adaylar


def font_ailesi(aile):
    """UDF'deki yazı tipi adına karşılık gelen, Türkçe karakterleri gösterebilen
    bir reportlab yazı tipi ailesi adı döndürür."""
    anahtar = (aile or "").strip().lower()
    if anahtar in _KAYITLI:
        return _KAYITLI[anahtar]
    secilen = None
    for liste in _aday_listeleri(aile):
        normal = _bul(liste[0])
        if not normal:
            continue
        yollar = [normal] + [(_bul(x) or normal) for x in liste[1:]]
        ad = "F_" + re.sub(r"[^A-Za-z0-9]", "", os.path.splitext(os.path.basename(normal))[0])
        if ad not in pdfmetrics.getRegisteredFontNames():
            try:
                for i, ek in enumerate(("", "_B", "_I", "_BI")):
                    if ad + ek not in pdfmetrics.getRegisteredFontNames():
                        pdfmetrics.registerFont(TTFont(ad + ek, yollar[i]))
            except Exception:
                continue
            addMapping(ad, 0, 0, ad)
            addMapping(ad, 1, 0, ad + "_B")
            addMapping(ad, 0, 1, ad + "_I")
            addMapping(ad, 1, 1, ad + "_BI")
        secilen = ad
        break
    if secilen is None:
        # Son çare: yerleşik Helvetica (Türkçe harflerin bir kısmı eksik çıkar)
        secilen = "Helvetica"
    _KAYITLI[anahtar] = secilen
    return secilen


# --------------------------------------------------------------------------
# Yardımcılar
# --------------------------------------------------------------------------
def _sayi(deger, varsayilan=0.0):
    try:
        return float(deger)
    except (TypeError, ValueError):
        return varsayilan


def _tamsayi(deger, varsayilan=0):
    try:
        return int(float(deger))
    except (TypeError, ValueError):
        return varsayilan


def _dogru(deger):
    return str(deger).strip().lower() in ("true", "1", "yes")


def _renk(deger):
    """Java ARGB tamsayısını (#rrggbb) biçimine çevirir."""
    if deger is None or deger == "":
        return None
    try:
        v = int(float(deger)) & 0xFFFFFFFF
    except (TypeError, ValueError):
        return None
    return "#%06x" % (v & 0xFFFFFF)


def _yerel(etiket):
    """{ad alanı}etiket -> etiket, küçük harf."""
    if "}" in etiket:
        etiket = etiket.split("}", 1)[1]
    return etiket.lower()


def _oz(el, ad, varsayilan=None):
    """Öznitelik adını büyük/küçük harf duyarsız okur."""
    if ad in el.attrib:
        return el.attrib[ad]
    k = ad.lower()
    for a, v in el.attrib.items():
        if a.lower() == k:
            return v
    return varsayilan


_SAYFA_BOYUTLARI = {"0": LETTER, "1": A4, "2": A3, "3": A5, "4": LEGAL, "5": LETTER}


# --------------------------------------------------------------------------
# Çevirici
# --------------------------------------------------------------------------
class _Cevirici:
    def __init__(self, xml_bayt):
        try:
            self.kok = ET.fromstring(xml_bayt)
        except ET.ParseError as e:
            raise UdfHatasi("content.xml okunamadı: %s" % e)
        if _yerel(self.kok.tag) != "template":
            raise UdfHatasi("Bu bir UDF belgesi değil (template öğesi yok).")
        self.metin = ""
        self.ogeler = None
        self.ozellikler = None
        self.stiller = {}
        for c in self.kok:
            t = _yerel(c.tag)
            if t == "content":
                self.metin = c.text or ""
            elif t == "elements":
                self.ogeler = c
            elif t == "properties":
                self.ozellikler = c
            elif t == "styles":
                for s in c:
                    ad = _oz(s, "name")
                    if ad:
                        self.stiller[ad] = s
        self.varsayilan_aile = "Times New Roman"
        self.varsayilan_boyut = 12.0
        cozucu = _oz(self.ogeler, "resolver") if self.ogeler is not None else None
        for ad in (cozucu, "hvl-default", "default"):
            s = self.stiller.get(ad) if ad else None
            if s is not None:
                if _oz(s, "family") and _oz(s, "family") not in ("Dialog",):
                    self.varsayilan_aile = _oz(s, "family")
                self.varsayilan_boyut = _sayi(_oz(s, "size"), self.varsayilan_boyut) or 12.0
                break
        self._sayfa_duzeni()

    # ---- sayfa düzeni
    def _sayfa_duzeni(self):
        boyut = A4
        sol = sag = 70.875
        ust = alt = 56.7
        yatay = False
        pf = None
        if self.ozellikler is not None:
            for c in self.ozellikler.iter():
                if _yerel(c.tag) == "pageformat":
                    pf = c
                    break
        if pf is not None:
            boyut = _SAYFA_BOYUTLARI.get(str(_oz(pf, "mediaSizeName", "1")).strip(), A4)
            sol = _sayi(_oz(pf, "leftMargin"), sol)
            sag = _sayi(_oz(pf, "rightMargin"), sag)
            ust = _sayi(_oz(pf, "topMargin"), ust)
            alt = _sayi(_oz(pf, "bottomMargin"), alt)
            # Java PageFormat: 0 = yatay, 1 = dikey, 2 = ters yatay
            yatay = str(_oz(pf, "paperOrientation", "1")).strip() in ("0", "2")
        if yatay:
            boyut = landscape(boyut)
        self.sayfa = boyut
        gen, yuk = boyut
        # Saçma kenar boşluklarına karşı koruma
        if sol + sag > gen * 0.8:
            sol = sag = 56.7
        if ust + alt > yuk * 0.8:
            ust = alt = 56.7
        self.kenar = (sol, sag, ust, alt)
        self.cerceve_gen = gen - sol - sag

    # ---- metin parçaları
    def _parca_metni(self, el):
        bas = _tamsayi(_oz(el, "startOffset"), -1)
        uz = _tamsayi(_oz(el, "length"), 0)
        if bas < 0 or uz <= 0:
            return ""
        return self.metin[bas:bas + uz]

    def _bicim(self, el, ust):
        b = dict(ust)
        aile = _oz(el, "family")
        if aile and aile != "Dialog":
            b["aile"] = aile
        if _oz(el, "size") is not None:
            b["boyut"] = _sayi(_oz(el, "size"), b["boyut"]) or b["boyut"]
        for anahtar, oz in (("kalin", "bold"), ("italik", "italic"), ("alti", "underline"),
                            ("ustu", "strikethrough")):
            if _oz(el, oz) is not None:
                b[anahtar] = _dogru(_oz(el, oz))
        if _oz(el, "foreground") is not None:
            b["renk"] = _renk(_oz(el, "foreground"))
        if _oz(el, "background") is not None:
            r = _renk(_oz(el, "background"))
            b["zemin"] = None if r in (None, "#ffffff") else r
        return b

    @staticmethod
    def _bosluklari_koru(s):
        s = s.replace("\t", "\u00a0" * 8)
        # Arka arkaya boşluklar korunsun (dilekçelerde hizalama için kullanılıyor)
        return re.sub(r" {2,}", lambda m: " " + "\u00a0" * (len(m.group(0)) - 1), s)

    def _isaretle(self, metin, b):
        if not metin:
            return ""
        parcalar = metin.split("\n")
        cikti = []
        for i, p in enumerate(parcalar):
            if i:
                cikti.append("<br/>")
            if p:
                cikti.append(escape(self._bosluklari_koru(p)))
        icerik = "".join(cikti)
        if not icerik.replace("<br/>", ""):
            return icerik
        ac = '<font face="%s" size="%.2f"%s%s>' % (
            font_ailesi(b["aile"]), b["boyut"],
            (' color="%s"' % b["renk"]) if b.get("renk") and b["renk"] != "#000000" else "",
            (' backColor="%s"' % b["zemin"]) if b.get("zemin") else "")
        kapa = "</font>"
        if b.get("kalin"):
            ac += "<b>"
            kapa = "</b>" + kapa
        if b.get("italik"):
            ac += "<i>"
            kapa = "</i>" + kapa
        if b.get("alti"):
            ac += "<u>"
            kapa = "</u>" + kapa
        if b.get("ustu"):
            ac += "<strike>"
            kapa = "</strike>" + kapa
        return ac + icerik + kapa

    def _resim_isareti(self, el, azami_gen):
        veri = _oz(el, "imageData")
        if not veri:
            return ""
        try:
            ham = base64.b64decode(veri)
            okuyucu = ImageReader(io.BytesIO(ham))
            pw, ph = okuyucu.getSize()
        except Exception:
            return ""
        gen = _sayi(_oz(el, "width"), 0) or pw * 0.75
        yuk = _sayi(_oz(el, "height"), 0) or ph * 0.75
        if gen > azami_gen:
            yuk = yuk * azami_gen / gen
            gen = azami_gen
        tur = "png"
        if ham[:3] == b"\xff\xd8\xff":
            tur = "jpeg"
        elif ham[:3] == b"GIF":
            tur = "gif"
        uri = "data:image/%s;base64,%s" % (tur, base64.b64encode(ham).decode("ascii"))
        self._resim_yuk = max(getattr(self, "_resim_yuk", 0.0), yuk)
        self._resimler.append((ham, gen, yuk))
        return '<img src="%s" width="%.2f" height="%.2f" valign="bottom"/>' % (uri, gen, yuk)

    # ---- paragraf
    def _paragraf(self, el, azami_gen, ust_bicim=None):
        temel = ust_bicim or {"aile": self.varsayilan_aile, "boyut": self.varsayilan_boyut,
                              "kalin": False, "italik": False, "alti": False, "ustu": False,
                              "renk": None, "zemin": None}
        stil_adi = _oz(el, "style")
        if stil_adi and stil_adi in self.stiller:
            temel = self._bicim(self.stiller[stil_adi], temel)
        pb = self._bicim(el, temel)
        parcalar = []
        en_buyuk = pb["boyut"]
        self._resim_yuk = 0.0
        self._resimler = []
        cocuklar = list(el)
        if not cocuklar:
            parcalar.append(self._isaretle(self._parca_metni(el).rstrip("\n"), pb))
        for c in cocuklar:
            t = _yerel(c.tag)
            if t == "image":
                parcalar.append(self._resim_isareti(c, azami_gen))
                continue
            if t == "tab":
                parcalar.append(self._isaretle("\t", pb))
                continue
            cb = self._bicim(c, pb)
            en_buyuk = max(en_buyuk, cb["boyut"])
            parcalar.append(self._isaretle(self._parca_metni(c), cb))
        isaret = "".join(parcalar)
        while isaret.endswith("<br/>"):
            isaret = isaret[:-5]
        # Paragrafın sonundaki satır sonu biçim etiketlerinin içinde kalmış olabilir
        isaret = re.sub(r"(<br/>)+((?:</[a-z]+>)+)$", r"\2", isaret)

        hiza = {0: TA_LEFT, 1: TA_CENTER, 2: TA_RIGHT, 3: TA_JUSTIFY}.get(
            _tamsayi(_oz(el, "Alignment"), 0), TA_LEFT)
        satir_arasi = _sayi(_oz(el, "LineSpacing"), 0.0)
        if satir_arasi < 0 or satir_arasi > 5:
            satir_arasi = 0.0
        stil = ParagraphStyle(
            "p",
            fontName=font_ailesi(pb["aile"]),
            fontSize=pb["boyut"],
            leading=en_buyuk * (1.17 + satir_arasi),
            alignment=hiza,
            leftIndent=max(0.0, _sayi(_oz(el, "LeftIndent"))),
            rightIndent=max(0.0, _sayi(_oz(el, "RightIndent"))),
            firstLineIndent=_sayi(_oz(el, "FirstLineIndent")),
            spaceBefore=max(0.0, _sayi(_oz(el, "SpaceAbove"))),
            spaceAfter=max(0.0, _sayi(_oz(el, "SpaceBelow"))),
            allowWidows=1, allowOrphans=1,
        )
        duz_metin = re.sub(r"<[^>]+>", "", isaret).strip("\u00a0 ")
        if not duz_metin and self._resimler:
            # Yalnızca resimden oluşan paragraf (logo, imza, mühür): ayrı resim olarak yerleştir
            yer = {TA_CENTER: "CENTER", TA_RIGHT: "RIGHT"}.get(hiza, "LEFT")
            cikti = [Spacer(1, stil.spaceBefore)] if stil.spaceBefore else []
            for ham, gen, yuk in self._resimler:
                r = RLImage(io.BytesIO(ham), width=gen, height=yuk)
                r.hAlign = yer
                cikti.append(r)
            if stil.spaceAfter:
                cikti.append(Spacer(1, stil.spaceAfter))
            return cikti
        if self._resimler:
            # Metinle karışık resim: ilk satırın üstüne taşmasın diye yer aç
            stil.spaceBefore += max(0.0, self._resim_yuk - stil.fontSize)
        if not duz_metin and not self._resimler:
            # Boş satır: yalnızca yüksekliği kadar yer kaplasın
            return [Spacer(1, stil.leading + stil.spaceBefore + stil.spaceAfter)]
        try:
            return [Paragraph(isaret, stil)]
        except Exception:
            # Biçim çözümlenemezse düz metne düş
            duz = re.sub(r"<[^>]+>", "", isaret.replace("<br/>", "\n"))
            return [Paragraph(escape(duz).replace("\n", "<br/>"), stil)]

    # ---- tablo
    def _tablo(self, el, azami_gen):
        satirlar = [r for r in el if _yerel(r.tag) == "row"]
        if not satirlar:
            return []
        sutun_sayisi = max(_tamsayi(_oz(el, "columnCount"), 0),
                           max(len([c for c in r if _yerel(c.tag) == "cell"]) for r in satirlar), 1)
        genislikler = []
        for p in str(_oz(el, "columnSpans", "")).split(","):
            v = _sayi(p.strip(), 0)
            if v > 0:
                genislikler.append(v)
        if len(genislikler) != sutun_sayisi:
            genislikler = [1.0] * sutun_sayisi
        toplam = sum(genislikler)
        genislikler = [azami_gen * g / toplam for g in genislikler]
        veri = []
        for r in satirlar:
            hucreler = [c for c in r if _yerel(c.tag) == "cell"]
            satir = []
            for i in range(sutun_sayisi):
                if i < len(hucreler):
                    icerik = []
                    for alt in hucreler[i]:
                        icerik += self._oge(alt, max(10.0, genislikler[i] - 6))
                    satir.append(icerik or "")
                else:
                    satir.append("")
            veri.append(satir)
        kenarlik = str(_oz(el, "border", "borderCell")).lower()
        stil = [("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
        if "none" not in kenarlik:
            stil.append(("GRID", (0, 0), (-1, -1), 0.5, colors.black))
        t = Table(veri, colWidths=genislikler, style=TableStyle(stil), hAlign="LEFT",
                  splitByRow=1)
        return [t, Spacer(1, 2)]

    # ---- genel öğe
    def _oge(self, el, azami_gen):
        t = _yerel(el.tag)
        if t == "paragraph":
            return self._paragraf(el, azami_gen)
        if t == "table":
            return self._tablo(el, azami_gen)
        if t in ("page-break", "pagebreak"):
            return [PageBreak()]
        if t == "image":
            self._resim_yuk = 0.0
            self._resimler = []
            self._resim_isareti(el, azami_gen)
            return [RLImage(io.BytesIO(h), width=g, height=y) for h, g, y in self._resimler]
        if t in ("header", "footer"):
            return []
        cikti = []
        for c in el:
            cikti += self._oge(c, azami_gen)
        return cikti

    def _ust_alt_bilgi(self):
        ust, alt = [], []
        if self.ogeler is None:
            return ust, alt
        for c in self.ogeler:
            t = _yerel(c.tag)
            if t in ("header", "footer"):
                hedef = ust if t == "header" else alt
                for p in c:
                    hedef += self._oge(p, self.cerceve_gen)
        return ust, alt

    def pdf(self):
        hikaye = []
        if self.ogeler is not None and len(self.ogeler):
            for c in self.ogeler:
                hikaye += self._oge(c, self.cerceve_gen)
        else:
            stil = ParagraphStyle("d", fontName=font_ailesi(self.varsayilan_aile),
                                  fontSize=self.varsayilan_boyut,
                                  leading=self.varsayilan_boyut * 1.2)
            for satir in self.metin.split("\n"):
                if satir.strip():
                    hikaye.append(Paragraph(escape(self._bosluklari_koru(satir)), stil))
                else:
                    hikaye.append(Spacer(1, stil.leading))
        # Sondaki boş sayfa sonlarını at
        while hikaye and isinstance(hikaye[-1], (PageBreak, Spacer)):
            hikaye.pop()
        if not hikaye:
            hikaye = [Spacer(1, 1)]

        ust_bilgi, alt_bilgi = self._ust_alt_bilgi()
        sol, sag, ust, alt = self.kenar
        gen, yuk = self.sayfa
        cikti = io.BytesIO()

        def kenar_ciz(canvas, doc):
            for liste, ustte in ((ust_bilgi, True), (alt_bilgi, False)):
                if not liste:
                    continue
                y = yuk - 20 if ustte else 20
                for f in liste:
                    _w, h = f.wrap(self.cerceve_gen, ust if ustte else alt)
                    if ustte:
                        y -= h
                        f.drawOn(canvas, sol, y)
                    else:
                        f.drawOn(canvas, sol, y)
                        y += h

        belge = BaseDocTemplate(cikti, pagesize=self.sayfa, leftMargin=sol, rightMargin=sag,
                                topMargin=ust, bottomMargin=alt, title="UDF belgesi",
                                creator="Belge Görüntüleyici")
        cerceve = Frame(sol, alt, gen - sol - sag, yuk - ust - alt, id="govde",
                        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        belge.addPageTemplates([PageTemplate(id="s", frames=[cerceve], onPage=kenar_ciz)])
        belge.build(hikaye)
        return cikti.getvalue()


def udf_xml_oku(yol_veya_bayt):
    """UDF arşivinden content.xml baytlarını döndürür."""
    try:
        if isinstance(yol_veya_bayt, (bytes, bytearray)):
            z = zipfile.ZipFile(io.BytesIO(yol_veya_bayt))
        else:
            z = zipfile.ZipFile(yol_veya_bayt)
    except zipfile.BadZipFile:
        raise UdfHatasi("Dosya bozuk ya da UDF değil (zip arşivi açılamadı).")
    with z:
        adlar = {n.lower(): n for n in z.namelist()}
        ad = adlar.get("content.xml")
        if ad is None:
            raise UdfHatasi("UDF içinde content.xml bulunamadı.")
        try:
            return z.read(ad)
        except Exception as e:
            raise UdfHatasi("content.xml okunamadı: %s" % e)


def udf_to_pdf(yol_veya_bayt):
    """UDF'yi PDF baytlarına çevirir."""
    return _Cevirici(udf_xml_oku(yol_veya_bayt)).pdf()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanım: udf_okuyucu.py girdi.udf [cikti.pdf]")
        sys.exit(2)
    hedef = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(sys.argv[1])[0] + ".pdf"
    with open(hedef, "wb") as f:
        f.write(udf_to_pdf(sys.argv[1]))
    print(hedef)
