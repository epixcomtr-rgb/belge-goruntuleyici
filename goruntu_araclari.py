# -*- coding: utf-8 -*-
"""Kırpma, belge içinden ekran görüntüsü, panoya kopyalama ve kaydetme.

Kırpma ekranda seçilen dikdörtgeni sayfanın kendi koordinatlarına çevirir ve sayfayı
yüksek çözünürlükte (resimlerde asıl çözünürlükte, PDF/UDF'de 300 dpi) yeniden çizip keser;
ekrandaki küçültülmüş görüntüden kesilmez.
"""
import io
import os
import sys
import time

from PIL import Image, ImageOps

KIRPMA_DPI = 300
KAYIT_TURLERI = [("PNG", "*.png"), ("JPEG", "*.jpg"), ("TIFF", "*.tif"), ("BMP", "*.bmp"), ("PDF", "*.pdf")]
YERINE_KAYDEDILEBILIR = (".jpg", ".jpeg", ".jpe", ".jfif", ".png", ".bmp", ".webp", ".tif", ".tiff", ".gif")


def dogal_olcek(belge, sayfa=0):
    """Kırpılan alanın çizileceği ölçek (punto başına piksel)."""
    boy = getattr(belge, "_boyutlar", None)
    if boy and getattr(belge, "tur", "") in ("TIFF", "Resim"):
        # Resim: sayfanın asıl piksellerinden (çok sayfalı TIFF'te sayfalar farklı dpi'da olabilir)
        _g, _y, dx, dy = boy[min(sayfa, len(boy) - 1)]
        return max(dx, dy) / 72.0
    return KIRPMA_DPI / 72.0


def kesirli_secim(secim, sayfa_kutusu):
    """Tuval koordinatındaki seçimi (x0, y0, x1, y1) sayfa kutusuna (x, y, gen, yük) kırpar ve
    sayfaya göre 0..1 kesirlerine çevirir. Seçim sayfanın dışındaysa None."""
    x, y, g, h = sayfa_kutusu
    a0, b0, a1, b1 = secim
    a0, a1 = sorted((a0, a1))
    b0, b1 = sorted((b0, b1))
    a0, a1 = max(a0, x), min(a1, x + g)
    b0, b1 = max(b0, y), min(b1, y + h)
    if a1 - a0 < 3 or b1 - b0 < 3:
        return None
    return ((a0 - x) / float(g), (b0 - y) / float(h), (a1 - x) / float(g), (b1 - y) / float(h))


def kirp(belge, sayfa, kesir, donus=0, olcek=None):
    """Sayfayı yüksek çözünürlükte çizer, ekrandaki dönüşü uygular ve kesirli alanı keser."""
    olcek = olcek or dogal_olcek(belge, sayfa)
    im = belge.goruntu(sayfa, olcek)
    if donus:
        im = im.rotate(-donus, expand=True)
    W, H = im.size
    kutu = (int(round(kesir[0] * W)), int(round(kesir[1] * H)),
            max(int(round(kesir[0] * W)) + 1, int(round(kesir[2] * W))),
            max(int(round(kesir[1] * H)) + 1, int(round(kesir[3] * H))))
    sonuc = im.crop(kutu)
    sonuc.info["dpi"] = (olcek * 72.0, olcek * 72.0)
    return sonuc


def asil_resimden_kirp(yol, kesir, donus=0):
    """Asıl dosyanın üzerine kaydetmek için: dosyanın kendi pikselleri ve kipiyle keser
    (1 bit faks, palet, saydamlık korunur)."""
    with Image.open(yol) as kaynak:
        bilgi = dict(kaynak.info)
        bicim = kaynak.format
        im = ImageOps.exif_transpose(kaynak)
        im.load()
    if donus:
        im = im.rotate(-donus, expand=True)
    W, H = im.size
    kutu = (int(round(kesir[0] * W)), int(round(kesir[1] * H)),
            max(int(round(kesir[0] * W)) + 1, int(round(kesir[2] * W))),
            max(int(round(kesir[1] * H)) + 1, int(round(kesir[3] * H))))
    return im.crop(kutu), bicim, bilgi


def gorunen_alan(uyg):
    """Görüntüleyicide o an görünen alanın görüntüsü (sayfalar ekrandaki ölçek ve dönüşle).
    Ekranı yakalamak yerine sayfalar yeniden çizilir: üstte açık pencere olsa da doğru çıkar."""
    from PIL import ImageDraw
    t = uyg.tuval
    W, H = max(1, t.winfo_width()), max(1, t.winfo_height())
    sol, ust = t.canvasx(0), t.canvasy(0)
    renk = tuple(int(uyg.tuval.winfo_rgb(uyg.tuval.cget("background"))[i] / 257) for i in range(3))
    im = Image.new("RGB", (W, H), renk)
    ciz = ImageDraw.Draw(im)
    olcek = uyg.zoom * uyg.ekran_dpi / 72.0
    for i, (x, y, g, h) in enumerate(uyg.yerlesim):
        if x + g < sol or y + h < ust or x > sol + W or y > ust + H:
            continue
        sayfa = uyg.belge.goruntu(i, olcek)
        if uyg.donus:
            sayfa = sayfa.rotate(-uyg.donus, expand=True)
        if sayfa.size != (g, h):
            sayfa = sayfa.resize((g, h))
        px, py = int(x - sol), int(y - ust)
        ciz.rectangle([px + 3, py + 3, px + g + 3, py + h + 3], fill=(63, 69, 80))
        im.paste(sayfa.convert("RGB"), (px, py))
    return im


def kaydet(im, hedef, dpi=None):
    uz = os.path.splitext(hedef)[1].lower()
    dpi = dpi or im.info.get("dpi") or (96, 96)
    dpi = (float(dpi[0]), float(dpi[1]))
    gecici = hedef + ".yaziliyor"
    if uz in (".jpg", ".jpeg", ".jpe", ".jfif"):
        im.convert("RGB").save(gecici, "JPEG", quality=95, dpi=dpi)
    elif uz in (".tif", ".tiff"):
        if im.mode == "1":
            im.save(gecici, "TIFF", compression="group4", dpi=dpi)
        else:
            im.save(gecici, "TIFF", compression="tiff_lzw", dpi=dpi)
    elif uz == ".bmp":
        im.convert("RGB" if im.mode not in ("1", "L", "P") else im.mode).save(gecici, "BMP", dpi=dpi)
    elif uz == ".pdf":
        im.convert("RGB" if im.mode not in ("1", "L") else im.mode).save(gecici, "PDF", resolution=dpi[0])
    else:
        im.save(gecici, "PNG", dpi=dpi)
    os.replace(gecici, hedef)
    return hedef


def yerine_kaydet(yol, im, bicim, bilgi):
    """Asıl dosyanın üzerine, aynı biçimde kaydeder (önce geçici dosyaya, sonra yer değiştirir)."""
    secenek = {}
    if bilgi.get("dpi"):
        secenek["dpi"] = bilgi["dpi"]
    if bilgi.get("icc_profile"):
        secenek["icc_profile"] = bilgi["icc_profile"]
    if bicim == "JPEG":
        secenek["quality"] = 95
        if im.mode not in ("RGB", "L", "CMYK"):
            im = im.convert("RGB")
    elif bicim == "TIFF":
        sikistirma = bilgi.get("compression")
        if sikistirma in ("group3", "group4") and im.mode != "1":
            sikistirma = "tiff_lzw"
        secenek["compression"] = sikistirma or "tiff_lzw"
    elif bicim == "WEBP":
        secenek["quality"] = 95
        secenek.pop("dpi", None)
    elif bicim == "GIF":
        secenek.pop("dpi", None)
    gecici = yol + ".yaziliyor"
    im.save(gecici, bicim, **secenek)
    os.replace(gecici, yol)
    return yol


def panoya_kopyala(im, hwnd=None):
    """Görüntüyü Windows panosuna kopyalar (Word, WhatsApp, e-posta… içine yapıştırılabilir)."""
    if sys.platform != "win32":
        raise RuntimeError("Panoya kopyalama yalnızca Windows'ta çalışır.")
    import ctypes
    from ctypes import wintypes as w
    tampon = io.BytesIO()
    im.convert("RGB").save(tampon, "BMP")
    veri = tampon.getvalue()[14:]           # BMP dosya başlığı atılır: CF_DIB
    k32 = ctypes.WinDLL("kernel32")
    u32 = ctypes.WinDLL("user32")
    k32.GlobalAlloc.restype = ctypes.c_void_p
    k32.GlobalAlloc.argtypes = [w.UINT, ctypes.c_size_t]
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalLock.argtypes = [ctypes.c_void_p]
    k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    k32.GlobalFree.argtypes = [ctypes.c_void_p]
    u32.OpenClipboard.argtypes = [w.HWND]
    u32.SetClipboardData.restype = ctypes.c_void_p
    u32.SetClipboardData.argtypes = [w.UINT, ctypes.c_void_p]
    h = k32.GlobalAlloc(0x0002, len(veri))   # GMEM_MOVEABLE
    if not h:
        raise RuntimeError("Bellek ayrılamadı.")
    p = k32.GlobalLock(h)
    ctypes.memmove(p, veri, len(veri))
    k32.GlobalUnlock(h)
    for _ in range(20):
        if u32.OpenClipboard(hwnd):
            break
        time.sleep(0.05)
    else:
        k32.GlobalFree(h)
        raise RuntimeError("Pano başka bir program tarafından kullanılıyor.")
    try:
        u32.EmptyClipboard()
        if not u32.SetClipboardData(8, h):  # CF_DIB
            k32.GlobalFree(h)
            raise RuntimeError("Panoya yazılamadı.")
    finally:
        u32.CloseClipboard()


def panoda_resim_var_mi():
    if sys.platform != "win32":
        return False
    import ctypes
    return bool(ctypes.WinDLL("user32").IsClipboardFormatAvailable(8))
