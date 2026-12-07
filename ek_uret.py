# -*- coding: utf-8 -*-
"""test_ek/ klasöründeki sabit TIFF örneklerini üretir (Linux'ta libtiff-tools 'tiffcp' gerekir).
Bu dosyalar depoya eklidir; test_uret.py onları test klasörüne kopyalar.
Gerçek tarama/faks dosyalarında görülen, Windows Fotoğraf Görüntüleyicisi'nin açamadığı
yapılar: ters bit sırası (FillOrder=2), 2D G3, döşemeli (tiled) TIFF, tahmincili LZW/Deflate,
YCbCr JPEG, bozuk ya da dosya dışını gösteren sayfa kaydı (IFD), yarıda kesilmiş resim verisi.
Kullanım: python ek_uret.py
"""
import io
import os
import struct
import subprocess
import tempfile

from PIL import Image, ImageDraw

HEDEF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ek")


def sayfa(boyut, kip, no, toplam, etiket):
    im = Image.new("L" if kip in ("1", "L") else "RGB", boyut, 255 if kip in ("1", "L") else (240, 236, 225))
    d = ImageDraw.Draw(im)
    g, y = boyut
    renk = 0 if im.mode == "L" else (20, 40, 90)
    d.rectangle([8, 8, g - 9, y - 9], outline=renk, width=4)
    d.text((30, 30), "%s %d/%d" % (etiket, no, toplam), fill=renk)
    for k in range(10):
        d.line([(30, 80 + k * (y - 120) // 10), (g - 30, 80 + k * (y - 120) // 10)], fill=renk, width=2)
    if im.mode == "RGB":
        d.ellipse([g // 2 - 50, y // 2 - 50, g // 2 + 50, y // 2 + 50], fill=(200, 60, 40))
    return im.convert("1", dither=Image.NONE) if kip == "1" else im


def cok_sayfa(yol, n, kip, boyut=(800, 1000), dpi=(200, 200), etiket="sayfa"):
    k = [sayfa(boyut, kip, i + 1, n, etiket) for i in range(n)]
    k[0].save(yol, "TIFF", save_all=True, append_images=k[1:], dpi=dpi)


def tiffcp(giris, cikis, *secenek):
    subprocess.run(["tiffcp", *secenek, giris, cikis], check=True)


def ifd_zinciri(v):
    """(ifd_konumu, sonraki_işaretçinin_konumu) listesi, küçük-endian klasik TIFF."""
    off = struct.unpack_from("<I", v, 4)[0]
    liste = []
    while off:
        n = struct.unpack_from("<H", v, off)[0]
        p = off + 2 + n * 12
        liste.append((off, p))
        off = struct.unpack_from("<I", v, p)[0]
    return liste


def main():
    os.makedirs(HEDEF, exist_ok=True)
    beklenen = []
    with tempfile.TemporaryDirectory() as t:
        bw3 = os.path.join(t, "bw3.tif"); cok_sayfa(bw3, 3, "1", etiket="faks")
        rgb2 = os.path.join(t, "rgb2.tif"); cok_sayfa(rgb2, 2, "RGB", boyut=(700, 900), etiket="renkli")

        for ad, kaynak, secenek, n in [
            ("ek_faks_g3_2d_fill2.tif", bw3, ["-c", "g3:2d:fill", "-f", "lsb2msb"], 3),
            ("ek_faks_g3_1d_fill2.tif", bw3, ["-c", "g3:1d", "-f", "lsb2msb"], 3),
            ("ek_faks_g4_fill2.tif", bw3, ["-c", "g4", "-f", "lsb2msb"], 3),
            ("ek_doseme_g4.tif", bw3, ["-t", "-w", "256", "-l", "256", "-c", "g4"], 3),
            ("ek_doseme_lzw_tahminci.tif", rgb2, ["-t", "-w", "256", "-l", "256", "-c", "lzw:2"], 2),
            ("ek_lzw_tahminci.tif", rgb2, ["-c", "lzw:2"], 2),
            ("ek_deflate_tahminci.tif", rgb2, ["-c", "zip:2"], 2),
            ("ek_jpeg_ycbcr.tif", rgb2, ["-c", "jpeg:75", "-r", "16"], 2),
            ("ek_tek_serit_g4.tif", bw3, ["-c", "g4", "-r", "100000"], 3),
        ]:
            tiffcp(kaynak, os.path.join(HEDEF, ad), *secenek)
            beklenen.append((ad, n, ""))

        # Ortadaki sayfa kaydında genişlik/yükseklik yok; zincir 3. sayfaya devam ediyor.
        b = io.BytesIO(); k = [sayfa((500, 700), "1", i + 1, 3, "ara") for i in range(3)]
        k[0].save(b, "TIFF", save_all=True, append_images=k[1:], compression="group4")
        v = bytearray(b.getvalue())
        zincir = ifd_zinciri(v)
        ikinci, ikinci_p = zincir[1]
        ucuncu = zincir[2][0]
        if len(v) % 2:
            v += b"\0"
        yeni = len(v)
        v += struct.pack("<H", 1) + struct.pack("<HHII", 259, 3, 1, 4) + struct.pack("<I", ucuncu)
        struct.pack_into("<I", v, zincir[0][1], yeni)  # 1. sayfa -> bozuk kayıt -> 3. sayfa
        # 2. sayfanın kaydı artık zincirde yok; bozuk kayıt onun yerine geçti
        with open(os.path.join(HEDEF, "ek_ara_kayit_bozuk.tif"), "wb") as f:
            f.write(v)
        beklenen.append(("ek_ara_kayit_bozuk.tif", 2, "uyarı"))

        # Son sayfanın kaydı dosyanın dışını gösteriyor (eksik inmiş dosya gibi).
        b = io.BytesIO(); k = [sayfa((500, 700), "L", i + 1, 2, "kesik") for i in range(2)]
        k[0].save(b, "TIFF", save_all=True, append_images=k[1:], compression="tiff_lzw")
        v = bytearray(b.getvalue())
        zincir = ifd_zinciri(v)
        struct.pack_into("<I", v, zincir[-1][1], len(v) + 4096)
        with open(os.path.join(HEDEF, "ek_kayit_dosya_disinda.tif"), "wb") as f:
            f.write(v)
        beklenen.append(("ek_kayit_dosya_disinda.tif", 2, "uyarı"))

        # Tek sayfa, sıkıştırmasız; dosyanın son üçte biri eksik (yarım inmiş dosya).
        # Pillow kaydı (IFD) başa, resim verisini arkaya yazar; sondan kesmek veriyi yarım bırakır.
        b = io.BytesIO()
        sayfa((600, 800), "L", 1, 1, "yarim").save(b, "TIFF")
        v = b.getvalue()
        assert struct.unpack_from("<I", v, 4)[0] == 8, "IFD başta değil"
        with open(os.path.join(HEDEF, "ek_yarim_veri.tif"), "wb") as f:
            f.write(v[:len(v) * 2 // 3])
        beklenen.append(("ek_yarim_veri.tif", 1, "uyarı"))

    with open(os.path.join(HEDEF, "beklenen.txt"), "w", encoding="utf-8") as f:
        f.write("# dosya sayfa [uyarı]\n")
        for ad, n, u in beklenen:
            f.write("%s %d %s\n" % (ad, n, u))
    print("\n".join("%-32s %d %s" % b for b in beklenen))


if __name__ == "__main__":
    main()
