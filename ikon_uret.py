# -*- coding: utf-8 -*-
"""Uygulama ikonunu (ikon.ico) Pillow ile çizer. Kullanım: python ikon_uret.py [ikon.ico]"""
import os
import sys

from PIL import Image, ImageDraw


def ciz(boyut=256):
    k = 4  # kenar yumuşatma için büyük çiz, sonra küçült
    s = boyut * k
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Kâğıt
    x0, y0, x1, y1 = int(s * 0.17), int(s * 0.06), int(s * 0.83), int(s * 0.94)
    kat = int(s * 0.20)
    d.polygon([(x0, y0), (x1 - kat, y0), (x1, y0 + kat), (x1, y1), (x0, y1)], fill=(255, 255, 255, 255),
              outline=(31, 78, 121, 255), width=int(s * 0.025))
    d.polygon([(x1 - kat, y0), (x1 - kat, y0 + kat), (x1, y0 + kat)], fill=(200, 216, 232, 255),
              outline=(31, 78, 121, 255), width=int(s * 0.02))
    # Satırlar
    for i in range(5):
        y = int(s * (0.36 + i * 0.09))
        d.rounded_rectangle([int(s * 0.27), y, int(s * (0.73 if i % 2 == 0 else 0.62)), y + int(s * 0.035)],
                            radius=int(s * 0.015), fill=(120, 140, 160, 255))
    # Büyüteç
    cx, cy, r = int(s * 0.62), int(s * 0.66), int(s * 0.16)
    d.line([(cx + int(r * 0.7), cy + int(r * 0.7)), (int(s * 0.92), int(s * 0.96))], fill=(15, 118, 110, 255),
           width=int(s * 0.07))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(220, 245, 242, 235), outline=(15, 118, 110, 255),
              width=int(s * 0.045))
    return im.resize((boyut, boyut), Image.LANCZOS)


# Dosya türü ikonları: ana ikonun sol alt köşesine türün renkli etiketi
TURLER = {
    # tür: (etiket, renk)
    "pdf": ("PDF", (210, 35, 42)),
    "rar": ("RAR", (122, 54, 160)),
    "zip": ("ZIP", (214, 128, 0)),
    "7z": ("7Z", (55, 55, 55)),
    "tif": ("TIF", (15, 118, 110)),
    "udf": ("UDF", (31, 78, 121)),
    "jpg": ("JPG", (46, 125, 50)),
    "png": ("PNG", (21, 101, 192)),
    "bmp": ("BMP", (96, 106, 120)),
    "gif": ("GIF", (194, 24, 91)),
    "webp": ("WEBP", (0, 131, 143)),
}
BOYUTLAR = (16, 24, 32, 48, 64, 128, 256)


def _kalin_font(boy):
    from PIL import ImageFont
    adaylar = []
    windir = os.environ.get("WINDIR")
    if windir:
        adaylar += [os.path.join(windir, "Fonts", f) for f in ("segoeuib.ttf", "arialbd.ttf")]
    adaylar += ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
    for a in adaylar:
        if os.path.isfile(a):
            return ImageFont.truetype(a, boy)
    try:
        return ImageFont.load_default(size=boy)
    except TypeError:
        return ImageFont.load_default()


def tur_ciz(tur, boyut):
    """Ana ikon + sol altta türün etiketi. Küçük boyutlarda yazı okunmayacağı için yalnızca renkli şerit."""
    etiket, renk = TURLER[tur]
    k = 4
    s = boyut * k
    taban = ciz(boyut).resize((s, s), Image.LANCZOS)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    im.alpha_composite(taban)
    d = ImageDraw.Draw(im)
    yazili = boyut >= 32
    gen = int(s * (0.74 if len(etiket) > 3 else 0.62)) if yazili else int(s * 0.72)
    yuk = int(s * (0.34 if yazili else 0.44))
    x0, y1 = 0, s
    y0 = y1 - yuk
    kenar = max(k, int(s * 0.035))
    # Beyaz dış çizgi: koyu ya da açık masaüstünde etiket ikondan ayrılsın
    d.rounded_rectangle([x0, y0, x0 + gen, y1 - 1], radius=int(yuk * 0.28), fill=(255, 255, 255, 255))
    d.rounded_rectangle([x0 + kenar, y0 + kenar, x0 + gen - kenar, y1 - 1 - kenar], radius=int(yuk * 0.22),
                        fill=renk + (255,))
    if yazili:
        font = _kalin_font(int(yuk * (0.62 if len(etiket) > 3 else 0.70)))
        kutu = d.textbbox((0, 0), etiket, font=font)
        tw, th = kutu[2] - kutu[0], kutu[3] - kutu[1]
        d.text((x0 + (gen - tw) / 2 - kutu[0], y0 + (yuk - th) / 2 - kutu[1]), etiket, font=font,
               fill=(255, 255, 255, 255))
    return im.resize((boyut, boyut), Image.LANCZOS)


def tur_ikonu_kaydet(tur, hedef):
    resimler = [tur_ciz(tur, b) for b in BOYUTLAR]
    # ICO'ya her boyut ayrı çizilmiş hâliyle girsin (küçültülmüş değil)
    resimler[-1].save(hedef, format="ICO", sizes=[(b, b) for b in BOYUTLAR], append_images=resimler[:-1])


if __name__ == "__main__":
    hedef = sys.argv[1] if len(sys.argv) > 1 else "ikon.ico"
    ciz(256).save(hedef, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(hedef)
    if "--turler" in sys.argv:
        klasor = sys.argv[sys.argv.index("--turler") + 1]
        os.makedirs(klasor, exist_ok=True)
        for tur in TURLER:
            tur_ikonu_kaydet(tur, os.path.join(klasor, "%s.ico" % tur))
        print("%d tür ikonu -> %s" % (len(TURLER), klasor))
