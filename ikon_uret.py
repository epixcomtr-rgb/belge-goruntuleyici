# -*- coding: utf-8 -*-
"""Uygulama ikonunu (ikon.ico) Pillow ile çizer. Kullanım: python ikon_uret.py [ikon.ico]"""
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


if __name__ == "__main__":
    hedef = sys.argv[1] if len(sys.argv) > 1 else "ikon.ico"
    ciz(256).save(hedef, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(hedef)
