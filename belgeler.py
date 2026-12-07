# -*- coding: utf-8 -*-
"""Belge modeli: PDF, UYAP UDF, TIFF ve yaygın resim türleri.

Her belge sayfa sayısını, sayfa boyutunu (punto, 1/72 inç) ve istenen
ölçekte sayfa görüntüsünü (PIL.Image) verir. Arayüzden bağımsızdır;
komut satırı modları (--check, --pdf) da buradadır.
"""
import io
import os
import sys
import time
import traceback

from PIL import Image, ImageFile, ImageOps, ImageSequence  # noqa: F401  (ImageSequence PyInstaller için)

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c

import udf_okuyucu

Image.MAX_IMAGE_PIXELS = 600_000_000

SURUM = "1.8.0"

UZANTILAR = {
    ".pdf": "PDF", ".udf": "UDF",
    ".tif": "TIFF", ".tiff": "TIFF",
    ".jpg": "Resim", ".jpeg": "Resim", ".jpe": "Resim", ".jfif": "Resim",
    ".png": "Resim", ".bmp": "Resim", ".dib": "Resim",
    ".gif": "Resim", ".webp": "Resim",
}

DOSYA_TURLERI = [
    ("Desteklenen dosyalar", "*.pdf *.udf *.tif *.tiff *.jpg *.jpeg *.jpe *.jfif *.png *.bmp *.dib *.gif *.webp *.zip *.rar *.7z"),
    ("PDF", "*.pdf"),
    ("UYAP UDF", "*.udf"),
    ("TIFF", "*.tif *.tiff"),
    ("Resim", "*.jpg *.jpeg *.jpe *.jfif *.png *.bmp *.dib *.gif *.webp"),
    ("Arşiv (ZIP, RAR, 7z)", "*.zip *.rar *.7z"),
    ("Tüm dosyalar", "*.*"),
]

# Tek bir sayfa görüntüsü için üst sınır (bellek taşmasın)
AZAMI_PIKSEL = 60_000_000


class BelgeHatasi(Exception):
    pass


class SifreGerekli(BelgeHatasi):
    def __init__(self, yanlis=False):
        self.yanlis = yanlis
        super().__init__("Belge şifreli. Şifre yanlış." if yanlis else "Belge şifreli. Şifre gerekiyor.")


def _olcek_sinirla(gen, yuk, olcek):
    if gen * yuk * olcek * olcek > AZAMI_PIKSEL:
        olcek = (AZAMI_PIKSEL / float(gen * yuk)) ** 0.5
    return olcek


# --------------------------------------------------------------------------
class Belge:
    tur = "?"

    def __init__(self, yol):
        self.yol = yol
        self.ad = os.path.basename(yol) if yol else "belge"
        self.uyari = None

    def sayfa_sayisi(self):
        raise NotImplementedError

    def sayfa_boyutu(self, i):
        """(genişlik, yükseklik) punto cinsinden."""
        raise NotImplementedError

    def goruntu(self, i, olcek):
        """olcek: punto başına piksel. RGB ya da L kipte PIL.Image döner."""
        raise NotImplementedError

    def pdf_baytlari(self):
        raise NotImplementedError

    # ---- OCR ile tanınan metin (taranmış sayfalarda arama için; bkz. ocr.belgeye_isle)
    def _ocr_metni(self, i):
        sonuc = getattr(self, "_ocr", {}).get(i)
        if sonuc is None:
            return None
        onbellek = self.__dict__.setdefault("_ocr_onbellek", {})
        if i not in onbellek:
            onbellek[i] = sonuc.arama_metni()
        return onbellek[i]

    def metin(self, i):
        o = self._ocr_metni(i)
        return o[0] if o else ""

    def metin_kutulari(self, i, bas, adet, olcek):
        """OCR kelime kutularından: goruntu(i, olcek) görüntüsündeki dikdörtgenler (satır satır)."""
        o = self._ocr_metni(i)
        if not o:
            return []
        oran = olcek / float(self._ocr[i].olcek)
        kutular = []
        for k in o[1][bas:bas + adet]:
            if k is None:
                continue
            r = [k[0] * oran, k[1] * oran, k[2] * oran, k[3] * oran]
            if kutular and abs(kutular[-1][1] - r[1]) <= 4 and abs(kutular[-1][3] - r[3]) <= 4 \
                    and r[0] - kutular[-1][2] < (r[3] - r[1]) * 1.5:
                son = kutular[-1]
                kutular[-1] = [min(son[0], r[0]), min(son[1], r[1]), max(son[2], r[2]), max(son[3], r[3])]
            else:
                kutular.append(r)
        return [tuple(int(round(v)) for v in k) for k in kutular]

    def kapat(self):
        pass


class PdfBelge(Belge):
    tur = "PDF"

    def __init__(self, yol, sifre=None, veri=None, tur=None):
        super().__init__(yol)
        if tur:
            self.tur = tur
        self._veri = veri
        try:
            if veri is not None:
                self.doc = pdfium.PdfDocument(veri, password=sifre)
            else:
                self.doc = pdfium.PdfDocument(yol, password=sifre)
        except pdfium.PdfiumError as e:
            if getattr(e, "err_code", None) == pdfium_c.FPDF_ERR_PASSWORD:
                raise SifreGerekli(yanlis=bool(sifre))
            raise BelgeHatasi("PDF açılamadı: %s" % e)
        self._n = len(self.doc)
        if self._n == 0:
            self.doc.close()
            raise BelgeHatasi("PDF'te hiç sayfa yok.")
        self._boyutlar = {}

    def sayfa_sayisi(self):
        return self._n

    def sayfa_boyutu(self, i):
        if i not in self._boyutlar:
            sayfa = self.doc[i]
            try:
                g, y = sayfa.get_size()
            finally:
                sayfa.close()
            self._boyutlar[i] = (max(g, 1.0), max(y, 1.0))
        return self._boyutlar[i]

    def goruntu(self, i, olcek):
        g, y = self.sayfa_boyutu(i)
        olcek = _olcek_sinirla(g, y, olcek)
        sayfa = self.doc[i]
        try:
            bmp = sayfa.render(scale=olcek, may_draw_forms=True)
            im = bmp.to_pil()
            im = im.convert("RGB") if im.mode not in ("RGB", "L") else im.copy()
            bmp.close()
        finally:
            sayfa.close()
        return im

    # ---- metin (arama için)
    def _pdf_metni_bos(self, i):
        return not self._pdf_metni(i).strip()

    def metin(self, i):
        """PDF'in kendi metni; sayfa taranmışsa (metin yoksa) ve OCR yapıldıysa OCR metni."""
        if self._pdf_metni_bos(i) and self._ocr_metni(i):
            return Belge.metin(self, i)
        return self._pdf_metni(i)

    def _pdf_metni(self, i):
        """Sayfanın metni; dizin k, PDFium'un k numaralı karakteridir (vurgu konumu için birebir)."""
        if not hasattr(self, "_metinler"):
            self._metinler = {}
        if i not in self._metinler:
            sayfa = self.doc[i]
            tp = sayfa.get_textpage()
            try:
                n = pdfium_c.FPDFText_CountChars(tp.raw)
                harfler = []
                for k in range(max(0, n)):
                    u = pdfium_c.FPDFText_GetUnicode(tp.raw, k)
                    harfler.append(" " if (not u or 0xD800 <= u <= 0xDFFF) else chr(u))
                self._metinler[i] = "".join(harfler)
            finally:
                tp.close()
                sayfa.close()
        return self._metinler[i]

    def metin_kutulari(self, i, bas, adet, olcek):
        """[bas, bas+adet) karakterlerinin, goruntu(i, olcek) görüntüsündeki dikdörtgenleri (satır satır)."""
        if self._pdf_metni_bos(i) and self._ocr_metni(i):
            return Belge.metin_kutulari(self, i, bas, adet, olcek)
        import ctypes
        g, y = self.sayfa_boyutu(i)
        W, H = max(1, int(round(g * olcek))), max(1, int(round(y * olcek)))
        sayfa = self.doc[i]
        tp = sayfa.get_textpage()
        kutular = []
        try:
            dx, dy = ctypes.c_int(), ctypes.c_int()

            def cihaz(px, py):
                pdfium_c.FPDF_PageToDevice(sayfa.raw, 0, 0, W, H, 0, px, py, ctypes.byref(dx), ctypes.byref(dy))
                return dx.value, dy.value
            for k in range(bas, bas + adet):
                try:
                    sol, alt, sag, ust = tp.get_charbox(k, loose=True)   # satır yüksekliğinde kutu
                except Exception:
                    continue
                if sag - sol <= 0 and ust - alt <= 0:
                    continue
                xs, ys = zip(cihaz(sol, alt), cihaz(sag, ust), cihaz(sol, ust), cihaz(sag, alt))
                r = [min(xs), min(ys), max(xs), max(ys)]
                # Aynı satırdaki harfleri tek dikdörtgende birleştir
                if kutular and abs(kutular[-1][1] - r[1]) <= 3 and abs(kutular[-1][3] - r[3]) <= 3 \
                        and r[0] - kutular[-1][2] < (r[3] - r[1]) * 1.5:
                    son = kutular[-1]
                    kutular[-1] = [min(son[0], r[0]), min(son[1], r[1]), max(son[2], r[2]), max(son[3], r[3])]
                else:
                    kutular.append(r)
        finally:
            tp.close()
            sayfa.close()
        return [tuple(k) for k in kutular]

    def pdf_baytlari(self):
        if self._veri is not None:
            return bytes(self._veri)
        with open(self.yol, "rb") as f:
            return f.read()

    def kapat(self):
        try:
            self.doc.close()
        except Exception:
            pass


class UdfBelge(PdfBelge):
    tur = "UDF"

    def __init__(self, yol):
        try:
            veri = udf_okuyucu.udf_to_pdf(yol)
        except udf_okuyucu.UdfHatasi as e:
            raise BelgeHatasi(str(e))
        except Exception as e:
            raise BelgeHatasi("UDF çevrilemedi: %s" % e)
        super().__init__(yol, veri=veri, tur="UDF")


def _cozunurluk(im):
    dpi = im.info.get("dpi")
    try:
        dx, dy = float(dpi[0]), float(dpi[1])
    except Exception:
        dx = dy = 0.0
    if not (20 <= dx <= 10000):
        dx = 0.0
    if not (20 <= dy <= 10000):
        dy = 0.0
    if dx and not dy:
        dy = dx
    if dy and not dx:
        dx = dy
    if not dx:
        dx = dy = 96.0
    return dx, dy


def _gorunur_kip(im):
    """Herhangi bir PIL kipini ekranda gösterilebilir RGB/L kipe çevirir."""
    m = im.mode
    if m in ("RGB", "L"):
        return im
    if m == "1":
        return im.convert("L")
    if m in ("I;16", "I;16B", "I;16L", "I;16N", "I"):
        im = im.convert("I") if m != "I" else im
        lo, hi = im.getextrema()
        if hi <= 255 and lo >= 0:
            return im.convert("L")
        if hi == lo:
            return Image.new("L", im.size, 0)
        return im.point(lambda v: (v - lo) * 255.0 / (hi - lo)).convert("L")
    if m == "F":
        lo, hi = im.getextrema()
        if hi == lo:
            return Image.new("L", im.size, 0)
        return im.point(lambda v: (v - lo) * 255.0 / (hi - lo)).convert("L")
    if m in ("RGBA", "LA", "PA", "P", "RGBa", "La"):
        rgba = im.convert("RGBA")
        zemin = Image.new("RGB", im.size, (255, 255, 255))
        zemin.paste(rgba, mask=rgba.getchannel("A"))
        return zemin
    return im.convert("RGB")


class ResimBelge(Belge):
    """TIFF (çok sayfalı, CCITT G3/G4, LZW…), JPEG, PNG, BMP, GIF, WebP."""

    # Art arda bu kadar sayfa kaydı okunamazsa dosyanın geri kalanı bozuk sayılır
    ART_ARDA_BOZUK = 3

    def __init__(self, yol, tur="Resim"):
        super().__init__(yol)
        self.tur = tur
        self._uyarilar = []
        try:
            self.im = Image.open(yol)
            # Sayfalar tek tek okunur; n_frames kullanılmaz. Taranmış evrak ve faks
            # TIFF'lerinde sık görülen bozukluklar: dosyanın sonu eksik olur ve son kayıt
            # dosyanın dışını gösterir, ya da araya boyutsuz bir kayıt (IFD) girer.
            # n_frames bunlardan birini görünce bütün dosyayı reddeder ("Missing
            # dimensions"); burada okunamayan kayıt atlanır, sağlam sayfalar gösterilir.
            self._boyutlar = []
            self._kare_no = []        # sayfa sırası -> dosyadaki kayıt sırası
            atlanan = []
            art_arda = 0
            k = 0
            while k < 100000:
                if k:
                    try:
                        self.im.seek(k)
                    except EOFError:
                        break
                    except Exception as e:
                        atlanan.append((k, str(e)))
                        art_arda += 1
                        if art_arda >= self.ART_ARDA_BOZUK:
                            break
                        k += 1
                        continue
                g, y = self.im.size
                if g <= 0 or y <= 0:
                    if k == 0:
                        raise BelgeHatasi("Sayfa 1 boyutu geçersiz.")
                    atlanan.append((k, "boyut geçersiz"))
                    art_arda += 1
                    if art_arda >= self.ART_ARDA_BOZUK:
                        break
                    k += 1
                    continue
                art_arda = 0
                dx, dy = _cozunurluk(self.im)
                if k == 0 and self._yon() in (5, 6, 7, 8):
                    g, y = y, g
                    dx, dy = dy, dx
                self._boyutlar.append((g * 72.0 / dx, y * 72.0 / dy, dx, dy))
                self._kare_no.append(k)
                k += 1
            self._n = len(self._boyutlar)
            if atlanan:
                ilk_hata = atlanan[0][1]
                self._uyarilar.append(
                    "Dosyada okunamayan %d sayfa kaydı atlandı (%s). Okunabilen %d sayfa gösteriliyor. "
                    "Dosya eksik inmiş ya da bozuk olabilir." % (len(atlanan), ilk_hata, self._n))
                # Hatalı kayıttan sonra Pillow'un iç durumuna güvenme: baştan aç
                self.im.close()
                self.im = Image.open(yol)
            self.im.seek(0)
        except BelgeHatasi:
            self.kapat()
            raise
        except Exception as e:
            self.kapat()
            raise BelgeHatasi("Resim açılamadı: %s" % e)
        self._onbellek = (None, None)

    @property
    def uyari(self):
        return " ".join(self._uyarilar) or None

    @uyari.setter
    def uyari(self, deger):
        # Belge.__init__ varsayılanı; ResimBelge uyarıları _uyarilar'da tutar
        pass

    def _yon(self):
        try:
            return self.im.getexif().get(0x0112, 1)
        except Exception:
            return 1

    def sayfa_sayisi(self):
        return self._n

    def sayfa_boyutu(self, i):
        g, y, _dx, _dy = self._boyutlar[i]
        return g, y

    def _oku(self, k):
        self.im.seek(k)
        kare = self.im.copy()
        kare.load()
        return kare

    def _kare(self, i):
        if self._onbellek[0] == i:
            return self._onbellek[1]
        k = self._kare_no[i]
        try:
            kare = self._oku(k)
        except OSError as e:
            if "truncated" not in str(e).lower():
                raise BelgeHatasi("Sayfa %d okunamadı: %s" % (i + 1, e))
            # Resim verisi yarıda kesilmiş: okunabilen kısmı göster
            try:
                self.im.close()
                self.im = Image.open(self.yol)
                ImageFile.LOAD_TRUNCATED_IMAGES = True
                kare = self._oku(k)
            except Exception as e2:
                raise BelgeHatasi("Sayfa %d okunamadı: %s" % (i + 1, e2))
            finally:
                ImageFile.LOAD_TRUNCATED_IMAGES = False
            not_ = "%d. sayfanın verisi eksik; okunabilen kısmı gösteriliyor." % (i + 1)
            if not_ not in self._uyarilar:
                self._uyarilar.append(not_)
        except Exception as e:
            raise BelgeHatasi("Sayfa %d okunamadı: %s" % (i + 1, e))
        if k == 0:
            kare = ImageOps.exif_transpose(kare)
        kare = _gorunur_kip(kare)
        self._onbellek = (i, kare)
        return kare

    def goruntu(self, i, olcek):
        kare = self._kare(i)
        g, y = self.sayfa_boyutu(i)
        olcek = _olcek_sinirla(g, y, olcek)
        hedef = (max(1, int(round(g * olcek))), max(1, int(round(y * olcek))))
        if hedef == kare.size:
            return kare.copy()
        yontem = Image.LANCZOS
        if hedef[0] > kare.size[0] * 2:
            yontem = Image.BICUBIC
        return kare.resize(hedef, yontem, reducing_gap=3.0 if hedef[0] < kare.size[0] else None)

    def pdf_baytlari(self):
        sayfalar = []
        for i in range(self._n):
            kare = self._kare(i)
            g, y, dx, dy = self._boyutlar[i]
            if abs(dx - dy) > 0.5:
                # Faks TIFF'lerindeki gibi kare olmayan çözünürlük: kare piksele çevir
                d = max(dx, dy)
                kare = kare.resize((int(round(g * d / 72.0)), int(round(y * d / 72.0))), Image.LANCZOS)
            else:
                d = dx
            if kare.mode == "L":
                renkler = kare.getcolors(2)
                if renkler and {r for _, r in renkler} <= {0, 255}:
                    # Siyah-beyaz tarama: 1 bit olarak sakla, PDF küçük kalsın
                    kare = kare.convert("1", dither=Image.NONE)
            sayfalar.append((kare, d))
        cikti = io.BytesIO()
        ilk, d = sayfalar[0]
        ilk.save(cikti, "PDF", resolution=d, save_all=True,
                 append_images=[s for s, _ in sayfalar[1:]],
                 title=os.path.splitext(self.ad)[0], creator="Belge Görüntüleyici")
        return cikti.getvalue()

    def kapat(self):
        try:
            self.im.close()
        except Exception:
            pass


# --------------------------------------------------------------------------
def tur_bul(yol):
    try:
        with open(yol, "rb") as f:
            bas = f.read(8)
    except OSError as e:
        raise BelgeHatasi("Dosya okunamadı: %s" % e)
    if not bas:
        raise BelgeHatasi("Dosya boş.")
    if bas.startswith(b"%PDF") or b"%PDF" in _ilk_kb(yol):
        return "PDF"
    if bas[:4] in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+"):
        return "TIFF"
    if bas[:2] == b"PK":
        return "UDF"
    uz = os.path.splitext(yol)[1].lower()
    return UZANTILAR.get(uz, "Resim")


def _ilk_kb(yol):
    try:
        with open(yol, "rb") as f:
            return f.read(1024)
    except OSError:
        return b""


def ac(yol, sifre=None):
    """Dosyayı türüne göre açar. SifreGerekli ya da BelgeHatasi fırlatabilir."""
    if not os.path.isfile(yol):
        raise BelgeHatasi("Dosya bulunamadı: %s" % yol)
    tur = tur_bul(yol)
    if tur == "PDF":
        return PdfBelge(yol, sifre=sifre)
    if tur == "UDF":
        return UdfBelge(yol)
    return ResimBelge(yol, tur="TIFF" if tur == "TIFF" else "Resim")


def pdf_olarak_kaydet(belge, hedef):
    veri = belge.pdf_baytlari()
    gecici = hedef + ".yaziliyor"
    with open(gecici, "wb") as f:
        f.write(veri)
    os.replace(gecici, hedef)
    return hedef


def sayfa_resmi_kaydet(belge, i, hedef, dpi=200):
    im = belge.goruntu(i, dpi / 72.0)
    uz = os.path.splitext(hedef)[1].lower()
    if uz in (".jpg", ".jpeg"):
        im.convert("RGB").save(hedef, "JPEG", quality=92, dpi=(dpi, dpi))
    elif uz in (".tif", ".tiff"):
        im.save(hedef, "TIFF", compression="tiff_lzw", dpi=(dpi, dpi))
    else:
        im.save(hedef, "PNG", dpi=(dpi, dpi))
    return hedef


# --------------------------------------------------------------------------
# Komut satırı
# --------------------------------------------------------------------------
def _yaz(metin):
    try:
        if sys.stdout is not None:
            print(metin)
            sys.stdout.flush()
    except Exception:
        pass


def kontrol(klasor, sifre=None, rapor_yolu=None, olcek=0.25):
    """Klasördeki desteklenen dosyaları açar, her sayfayı çizer, rapor yazar.
    Dönüş: (dosya, sayfa, hata)."""
    satirlar = ["Belge Görüntüleyici %s - kontrol raporu" % SURUM,
                "Klasör: %s" % os.path.abspath(klasor),
                "Tarih: %s" % time.strftime("%Y-%m-%d %H:%M:%S"), ""]
    dosya = sayfa = hata = 0
    adlar = sorted(n for n in os.listdir(klasor)
                   if os.path.splitext(n)[1].lower() in UZANTILAR
                   and os.path.isfile(os.path.join(klasor, n)))
    for ad in adlar:
        yol = os.path.join(klasor, ad)
        dosya += 1
        bas = time.time()
        b = None
        try:
            try:
                b = ac(yol)
            except SifreGerekli:
                if sifre is None:
                    raise
                b = ac(yol, sifre=sifre)
            n = b.sayfa_sayisi()
            for i in range(n):
                im = b.goruntu(i, olcek)
                if im.size[0] < 1 or im.size[1] < 1:
                    raise BelgeHatasi("Sayfa %d boş çizildi." % (i + 1))
            sayfa += n
            satirlar.append("TAMAM  %-34s %-5s %3d sayfa  %5.2f sn" % (ad, b.tur, n, time.time() - bas))
            if b.uyari:
                satirlar.append("       uyarı: %s" % b.uyari)
        except Exception as e:
            hata += 1
            satirlar.append("HATA   %-34s %s" % (ad, str(e).replace("\n", " ")[:200]))
        finally:
            if b is not None:
                b.kapat()
    ozet = "Dosya: %d  Sayfa: %d  Hata: %d" % (dosya, sayfa, hata)
    satirlar += ["", ozet]
    rapor_yolu = rapor_yolu or "kontrol_raporu.txt"
    with open(rapor_yolu, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")
    _yaz("\n".join(satirlar))
    return dosya, sayfa, hata


def cli(argv):
    """--check / --pdf modları. Mod tanınmazsa None döner."""
    if not argv:
        return None
    try:
        if argv[0] == "--check":
            if len(argv) < 2:
                _yaz("Kullanım: --check <klasör> [--sifre X]")
                return 2
            sifre = None
            if "--sifre" in argv:
                k = argv.index("--sifre")
                sifre = argv[k + 1] if k + 1 < len(argv) else ""
            kontrol(argv[1], sifre=sifre)
            return 0
        if argv[0] == "--pdf":
            if len(argv) < 2:
                _yaz("Kullanım: --pdf <giriş> [çıkış]")
                return 2
            giris = argv[1]
            cikis = argv[2] if len(argv) > 2 else os.path.splitext(giris)[0] + ".pdf"
            if os.path.abspath(cikis) == os.path.abspath(giris):
                cikis = os.path.splitext(giris)[0] + "-kopya.pdf"
            b = ac(giris)
            try:
                pdf_olarak_kaydet(b, cikis)
            finally:
                b.kapat()
            _yaz(cikis)
            return 0
    except Exception as e:
        _yaz("HATA: %s" % e)
        try:
            with open("hata_raporu.txt", "w", encoding="utf-8") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        return 1
    return None


if __name__ == "__main__":
    kod = cli(sys.argv[1:])
    if kod is None:
        _yaz("Kullanım: belgeler.py --check <klasör> [--sifre X] | --pdf <giriş> [çıkış]")
        kod = 2
    sys.exit(kod)
