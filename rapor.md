# Derleme raporu

- Commit: 054db001fb7f41db0c1abb5c7525443770b41a15
- Çalıştırma: https://github.com/epixcomtr-rgb/belge-goruntuleyici/actions/runs/47874773816 (deneme 1)
- Tarih (UTC): 2026-12-07 17:10:22
- Release: v1.8.0-15

| Adım | Sonuç |
|---|---|
| doğrula | success |
| kur | success |
| kaynaktan test | success |
| pyinstaller klasör | success |
| pyinstaller tek exe | success |
| 7-Zip bileşeni | success |
| Tesseract OCR | success |
| exe sınama | success |
| doğrudan yazdırma | success |
| sağ tık / toplama | success |
| zip | success |
| release | success |

## 7zip_surum.log

```

7-Zip 26.06 (x64) : Copyright (c) 1999-2026 Igor Pavlov : 2026-11-06

```

## dogrula.log

```
TAMAM   belge_goruntuleyici.py
TAMAM   belgeler.py
TAMAM   udf_okuyucu.py
TAMAM   arsiv.py
TAMAM   arama.py
TAMAM   ocr.py
TAMAM   tesseract_hazirla.py
TAMAM   cikar.py
TAMAM   yazici.py
TAMAM   baski.py
TAMAM   kayit.py
TAMAM   goruntu_araclari.py
TAMAM   surum_bilgisi.py
TAMAM   test_uret.py
TAMAM   ek_uret.py
TAMAM   ikon_uret.py
TAMAM   dogrula.py
TAMAM   requirements.txt
TAMAM   README.md
TAMAM   build.bat
TAMAM   ilisklendir.bat
TAMAM   ilisklendirmeyi_kaldir.bat
TAMAM   .github/workflows/build.yml
23 dosya, 0 sorun
```

## freeze.log

```
altgraph==0.17.5
argcomplete==3.8.0
charset-normalizer==3.5.3
click==8.5.1
colorama==0.4.6
filelock==4.3.2
packaging==26.4
pefile==2023.2.7
pillow==13.0.0
pipx==1.19.2
platformdirs==4.14.9
pyinstaller==6.16.0
pyinstaller-hooks-contrib==2026.10
pypdfium2==5.15.2
pywin32-ctypes==0.2.3
reportlab==5.1.3
setuptools==84.2.1
userpath==1.9.2
```

## kaynak_check.log

```
C:\hostedtoolcache\windows\Python\3.12.10\x64\Lib\site-packages\PIL\TiffImagePlugin.py:982: UserWarning: Corrupt EXIF data.  Expecting to read 2 bytes but only got 0. 
  warnings.warn(str(msg))
TIFFAdvanceDirectory: D:\a\Pillow\Pillow\winbuild\build\src\tiff-4.7.2\libtiff\tif_dir.c:1904: tempfile.tif: Error fetching directory count.
Belge Görüntüleyici 1.8.0 - kontrol raporu
Klasör: D:\a\belge-goruntuleyici\belge-goruntuleyici\test_dosyalari
Tarih: 2026-12-07 17:07:24

HATA   bozuk_bos.tif                      Dosya boş.
HATA   bozuk_kesik.pdf                    PDF açılamadı: Failed to load document (PDFium: Data format error).
HATA   bozuk_metin.png                    Resim açılamadı: cannot identify image file 'test_dosyalari\\bozuk_metin.png'
HATA   bozuk_xml.udf                      content.xml okunamadı: unclosed CDATA section: line 1, column 33
HATA   bozuk_zip_degil.udf                Dosya bozuk ya da UDF değil (zip arşivi açılamadı).
TAMAM  ek_ara_kayit_bozuk.tif             TIFF    2 sayfa   0.00 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  ek_deflate_tahminci.tif            TIFF    2 sayfa   0.01 sn
TAMAM  ek_doseme_g4.tif                   TIFF    3 sayfa   0.01 sn
TAMAM  ek_doseme_lzw_tahminci.tif         TIFF    2 sayfa   0.01 sn
TAMAM  ek_faks_g3_1d_fill2.tif            TIFF    3 sayfa   0.01 sn
TAMAM  ek_faks_g3_2d_fill2.tif            TIFF    3 sayfa   0.01 sn
TAMAM  ek_faks_g4_fill2.tif               TIFF    3 sayfa   0.01 sn
TAMAM  ek_jpeg_ycbcr.tif                  TIFF    2 sayfa   0.01 sn
TAMAM  ek_kayit_dosya_disinda.tif         TIFF    2 sayfa   0.00 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  ek_lzw_tahminci.tif                TIFF    2 sayfa   0.01 sn
TAMAM  ek_tek_serit_g4.tif                TIFF    3 sayfa   0.01 sn
TAMAM  ek_yarim_veri.tif                  TIFF    1 sayfa   0.00 sn
       uyarı: 1. sayfanın verisi eksik; okunabilen kısmı gösteriliyor.
TAMAM  ocr_taranmis.pdf                   PDF     1 sayfa   0.00 sn
TAMAM  ocr_turkce.png                     Resim   1 sayfa   0.01 sn
TAMAM  pdf_cok.pdf                        PDF     6 sayfa   0.07 sn
TAMAM  pdf_sifreli.pdf                    PDF     3 sayfa   0.00 sn
TAMAM  pdf_tek.pdf                        PDF     1 sayfa   0.00 sn
TAMAM  pdf_uzun.pdf                       PDF    12 sayfa   0.01 sn
TAMAM  pdf_yatay.pdf                      PDF     2 sayfa   0.00 sn
TAMAM  resim_16bit.png                    Resim   1 sayfa   0.00 sn
TAMAM  resim_1bit.bmp                     Resim   1 sayfa   0.00 sn
TAMAM  resim_anim.gif                     Resim   3 sayfa   0.01 sn
TAMAM  resim_anim.webp                    Resim   2 sayfa   0.00 sn
TAMAM  resim_exif_dondur.jpg              Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.bmp                     Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.jpg                     Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.png                     Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.webp                    Resim   1 sayfa   0.02 sn
TAMAM  resim_gri.jpeg                     Resim   1 sayfa   0.00 sn
TAMAM  resim_palet.png                    Resim   1 sayfa   0.02 sn
TAMAM  resim_seffaf.png                   Resim   1 sayfa   0.02 sn
TAMAM  resim_seffaf.webp                  Resim   1 sayfa   0.03 sn
TAMAM  resim_tek.gif                      Resim   1 sayfa   0.00 sn
TAMAM  tiff_cmyk.tif                      TIFF    1 sayfa   0.01 sn
TAMAM  tiff_deflate.tif                   TIFF    2 sayfa   0.01 sn
TAMAM  tiff_g3_faks.tif                   TIFF    3 sayfa   0.02 sn
TAMAM  tiff_g4.tif                        TIFF    4 sayfa   0.01 sn
TAMAM  tiff_g4_uzun.tif                   TIFF   20 sayfa   0.02 sn
TAMAM  tiff_jpeg.tif                      TIFF    2 sayfa   0.02 sn
TAMAM  tiff_lzw.tif                       TIFF    3 sayfa   0.02 sn
TAMAM  tiff_packbits.tif                  TIFF    2 sayfa   0.01 sn
TAMAM  tiff_sikistirmasiz.tiff            TIFF    1 sayfa   0.00 sn
TAMAM  tiff_son_kayit_bozuk.tif           TIFF    2 sayfa   0.00 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  udf_4sayfa.udf                     UDF     4 sayfa   0.09 sn
TAMAM  udf_dilekce.udf                    UDF     1 sayfa   0.02 sn
TAMAM  udf_imzali.udf                     UDF     1 sayfa   0.01 sn
TAMAM  udf_tablo_resim.udf                UDF     1 sayfa   0.01 sn
TAMAM  udf_yatay.udf                      UDF     1 sayfa   0.01 sn

Dosya: 53  Sayfa: 119  Hata: 5
```

## kaynak_kontrol_raporu.txt

```
Belge Görüntüleyici 1.8.0 - kontrol raporu
Klasör: D:\a\belge-goruntuleyici\belge-goruntuleyici\test_dosyalari
Tarih: 2026-12-07 17:07:24

HATA   bozuk_bos.tif                      Dosya boş.
HATA   bozuk_kesik.pdf                    PDF açılamadı: Failed to load document (PDFium: Data format error).
HATA   bozuk_metin.png                    Resim açılamadı: cannot identify image file 'test_dosyalari\\bozuk_metin.png'
HATA   bozuk_xml.udf                      content.xml okunamadı: unclosed CDATA section: line 1, column 33
HATA   bozuk_zip_degil.udf                Dosya bozuk ya da UDF değil (zip arşivi açılamadı).
TAMAM  ek_ara_kayit_bozuk.tif             TIFF    2 sayfa   0.00 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  ek_deflate_tahminci.tif            TIFF    2 sayfa   0.01 sn
TAMAM  ek_doseme_g4.tif                   TIFF    3 sayfa   0.01 sn
TAMAM  ek_doseme_lzw_tahminci.tif         TIFF    2 sayfa   0.01 sn
TAMAM  ek_faks_g3_1d_fill2.tif            TIFF    3 sayfa   0.01 sn
TAMAM  ek_faks_g3_2d_fill2.tif            TIFF    3 sayfa   0.01 sn
TAMAM  ek_faks_g4_fill2.tif               TIFF    3 sayfa   0.01 sn
TAMAM  ek_jpeg_ycbcr.tif                  TIFF    2 sayfa   0.01 sn
TAMAM  ek_kayit_dosya_disinda.tif         TIFF    2 sayfa   0.00 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  ek_lzw_tahminci.tif                TIFF    2 sayfa   0.01 sn
TAMAM  ek_tek_serit_g4.tif                TIFF    3 sayfa   0.01 sn
TAMAM  ek_yarim_veri.tif                  TIFF    1 sayfa   0.00 sn
       uyarı: 1. sayfanın verisi eksik; okunabilen kısmı gösteriliyor.
TAMAM  ocr_taranmis.pdf                   PDF     1 sayfa   0.00 sn
TAMAM  ocr_turkce.png                     Resim   1 sayfa   0.01 sn
TAMAM  pdf_cok.pdf                        PDF     6 sayfa   0.07 sn
TAMAM  pdf_sifreli.pdf                    PDF     3 sayfa   0.00 sn
TAMAM  pdf_tek.pdf                        PDF     1 sayfa   0.00 sn
TAMAM  pdf_uzun.pdf                       PDF    12 sayfa   0.01 sn
TAMAM  pdf_yatay.pdf                      PDF     2 sayfa   0.00 sn
TAMAM  resim_16bit.png                    Resim   1 sayfa   0.00 sn
TAMAM  resim_1bit.bmp                     Resim   1 sayfa   0.00 sn
TAMAM  resim_anim.gif                     Resim   3 sayfa   0.01 sn
TAMAM  resim_anim.webp                    Resim   2 sayfa   0.00 sn
TAMAM  resim_exif_dondur.jpg              Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.bmp                     Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.jpg                     Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.png                     Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.webp                    Resim   1 sayfa   0.02 sn
TAMAM  resim_gri.jpeg                     Resim   1 sayfa   0.00 sn
TAMAM  resim_palet.png                    Resim   1 sayfa   0.02 sn
TAMAM  resim_seffaf.png                   Resim   1 sayfa   0.02 sn
TAMAM  resim_seffaf.webp                  Resim   1 sayfa   0.03 sn
TAMAM  resim_tek.gif                      Resim   1 sayfa   0.00 sn
TAMAM  tiff_cmyk.tif                      TIFF    1 sayfa   0.01 sn
TAMAM  tiff_deflate.tif                   TIFF    2 sayfa   0.01 sn
TAMAM  tiff_g3_faks.tif                   TIFF    3 sayfa   0.02 sn
TAMAM  tiff_g4.tif                        TIFF    4 sayfa   0.01 sn
TAMAM  tiff_g4_uzun.tif                   TIFF   20 sayfa   0.02 sn
TAMAM  tiff_jpeg.tif                      TIFF    2 sayfa   0.02 sn
TAMAM  tiff_lzw.tif                       TIFF    3 sayfa   0.02 sn
TAMAM  tiff_packbits.tif                  TIFF    2 sayfa   0.01 sn
TAMAM  tiff_sikistirmasiz.tiff            TIFF    1 sayfa   0.00 sn
TAMAM  tiff_son_kayit_bozuk.tif           TIFF    2 sayfa   0.00 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  udf_4sayfa.udf                     UDF     4 sayfa   0.09 sn
TAMAM  udf_dilekce.udf                    UDF     1 sayfa   0.02 sn
TAMAM  udf_imzali.udf                     UDF     1 sayfa   0.01 sn
TAMAM  udf_tablo_resim.udf                UDF     1 sayfa   0.01 sn
TAMAM  udf_yatay.udf                      UDF     1 sayfa   0.01 sn

Dosya: 53  Sayfa: 119  Hata: 5
```

## kontrol_raporu_klasor.txt

```
Belge Görüntüleyici 1.8.0 - kontrol raporu
Klasör: D:\a\belge-goruntuleyici\belge-goruntuleyici\test_dosyalari
Tarih: 2026-12-07 17:08:13

HATA   bozuk_bos.tif                      Dosya boş.
HATA   bozuk_kesik.pdf                    PDF açılamadı: Failed to load document (PDFium: Data format error).
HATA   bozuk_metin.png                    Resim açılamadı: cannot identify image file 'D:\\a\\belge-goruntuleyici\\belge-goruntuleyici\\test_dosyalari\\bozuk_metin.png'
HATA   bozuk_xml.udf                      content.xml okunamadı: unclosed CDATA section: line 1, column 33
HATA   bozuk_zip_degil.udf                Dosya bozuk ya da UDF değil (zip arşivi açılamadı).
TAMAM  ek_ara_kayit_bozuk.tif             TIFF    2 sayfa   0.01 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  ek_deflate_tahminci.tif            TIFF    2 sayfa   0.01 sn
TAMAM  ek_doseme_g4.tif                   TIFF    3 sayfa   0.01 sn
TAMAM  ek_doseme_lzw_tahminci.tif         TIFF    2 sayfa   0.01 sn
TAMAM  ek_faks_g3_1d_fill2.tif            TIFF    3 sayfa   0.01 sn
TAMAM  ek_faks_g3_2d_fill2.tif            TIFF    3 sayfa   0.01 sn
TAMAM  ek_faks_g4_fill2.tif               TIFF    3 sayfa   0.01 sn
TAMAM  ek_jpeg_ycbcr.tif                  TIFF    2 sayfa   0.01 sn
TAMAM  ek_kayit_dosya_disinda.tif         TIFF    2 sayfa   0.01 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  ek_lzw_tahminci.tif                TIFF    2 sayfa   0.01 sn
TAMAM  ek_tek_serit_g4.tif                TIFF    3 sayfa   0.01 sn
TAMAM  ek_yarim_veri.tif                  TIFF    1 sayfa   0.00 sn
       uyarı: 1. sayfanın verisi eksik; okunabilen kısmı gösteriliyor.
TAMAM  ocr_taranmis.pdf                   PDF     1 sayfa   0.01 sn
TAMAM  ocr_turkce.png                     Resim   1 sayfa   0.00 sn
TAMAM  pdf_cok.pdf                        PDF     6 sayfa   0.01 sn
TAMAM  pdf_sifreli.pdf                    PDF     3 sayfa   0.00 sn
TAMAM  pdf_tek.pdf                        PDF     1 sayfa   0.00 sn
TAMAM  pdf_uzun.pdf                       PDF    12 sayfa   0.01 sn
TAMAM  pdf_yatay.pdf                      PDF     2 sayfa   0.00 sn
TAMAM  resim_16bit.png                    Resim   1 sayfa   0.00 sn
TAMAM  resim_1bit.bmp                     Resim   1 sayfa   0.00 sn
TAMAM  resim_anim.gif                     Resim   3 sayfa   0.01 sn
TAMAM  resim_anim.webp                    Resim   2 sayfa   0.00 sn
TAMAM  resim_exif_dondur.jpg              Resim   1 sayfa   0.02 sn
TAMAM  resim_foto.bmp                     Resim   1 sayfa   0.02 sn
TAMAM  resim_foto.jpg                     Resim   1 sayfa   0.02 sn
TAMAM  resim_foto.png                     Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.webp                    Resim   1 sayfa   0.02 sn
TAMAM  resim_gri.jpeg                     Resim   1 sayfa   0.00 sn
TAMAM  resim_palet.png                    Resim   1 sayfa   0.02 sn
TAMAM  resim_seffaf.png                   Resim   1 sayfa   0.02 sn
TAMAM  resim_seffaf.webp                  Resim   1 sayfa   0.03 sn
TAMAM  resim_tek.gif                      Resim   1 sayfa   0.00 sn
TAMAM  tiff_cmyk.tif                      TIFF    1 sayfa   0.02 sn
TAMAM  tiff_deflate.tif                   TIFF    2 sayfa   0.01 sn
TAMAM  tiff_g3_faks.tif                   TIFF    3 sayfa   0.02 sn
TAMAM  tiff_g4.tif                        TIFF    4 sayfa   0.01 sn
TAMAM  tiff_g4_uzun.tif                   TIFF   20 sayfa   0.02 sn
TAMAM  tiff_jpeg.tif                      TIFF    2 sayfa   0.02 sn
TAMAM  tiff_lzw.tif                       TIFF    3 sayfa   0.03 sn
TAMAM  tiff_packbits.tif                  TIFF    2 sayfa   0.01 sn
TAMAM  tiff_sikistirmasiz.tiff            TIFF    1 sayfa   0.00 sn
TAMAM  tiff_son_kayit_bozuk.tif           TIFF    2 sayfa   0.00 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  udf_4sayfa.udf                     UDF     4 sayfa   0.05 sn
TAMAM  udf_dilekce.udf                    UDF     1 sayfa   0.02 sn
TAMAM  udf_imzali.udf                     UDF     1 sayfa   0.01 sn
TAMAM  udf_tablo_resim.udf                UDF     1 sayfa   0.02 sn
TAMAM  udf_yatay.udf                      UDF     1 sayfa   0.01 sn

Dosya: 53  Sayfa: 119  Hata: 5
```

## kontrol_raporu_tek.txt

```
Belge Görüntüleyici 1.8.0 - kontrol raporu
Klasör: D:\a\belge-goruntuleyici\belge-goruntuleyici\test_dosyalari
Tarih: 2026-12-07 17:08:40

HATA   bozuk_bos.tif                      Dosya boş.
HATA   bozuk_kesik.pdf                    PDF açılamadı: Failed to load document (PDFium: Data format error).
HATA   bozuk_metin.png                    Resim açılamadı: cannot identify image file 'D:\\a\\belge-goruntuleyici\\belge-goruntuleyici\\test_dosyalari\\bozuk_metin.png'
HATA   bozuk_xml.udf                      content.xml okunamadı: unclosed CDATA section: line 1, column 33
HATA   bozuk_zip_degil.udf                Dosya bozuk ya da UDF değil (zip arşivi açılamadı).
TAMAM  ek_ara_kayit_bozuk.tif             TIFF    2 sayfa   0.00 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  ek_deflate_tahminci.tif            TIFF    2 sayfa   0.01 sn
TAMAM  ek_doseme_g4.tif                   TIFF    3 sayfa   0.01 sn
TAMAM  ek_doseme_lzw_tahminci.tif         TIFF    2 sayfa   0.01 sn
TAMAM  ek_faks_g3_1d_fill2.tif            TIFF    3 sayfa   0.01 sn
TAMAM  ek_faks_g3_2d_fill2.tif            TIFF    3 sayfa   0.01 sn
TAMAM  ek_faks_g4_fill2.tif               TIFF    3 sayfa   0.01 sn
TAMAM  ek_jpeg_ycbcr.tif                  TIFF    2 sayfa   0.01 sn
TAMAM  ek_kayit_dosya_disinda.tif         TIFF    2 sayfa   0.00 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  ek_lzw_tahminci.tif                TIFF    2 sayfa   0.01 sn
TAMAM  ek_tek_serit_g4.tif                TIFF    3 sayfa   0.01 sn
TAMAM  ek_yarim_veri.tif                  TIFF    1 sayfa   0.00 sn
       uyarı: 1. sayfanın verisi eksik; okunabilen kısmı gösteriliyor.
TAMAM  ocr_taranmis.pdf                   PDF     1 sayfa   0.00 sn
TAMAM  ocr_turkce.png                     Resim   1 sayfa   0.01 sn
TAMAM  pdf_cok.pdf                        PDF     6 sayfa   0.01 sn
TAMAM  pdf_sifreli.pdf                    PDF     3 sayfa   0.00 sn
TAMAM  pdf_tek.pdf                        PDF     1 sayfa   0.00 sn
TAMAM  pdf_uzun.pdf                       PDF    12 sayfa   0.01 sn
TAMAM  pdf_yatay.pdf                      PDF     2 sayfa   0.00 sn
TAMAM  resim_16bit.png                    Resim   1 sayfa   0.00 sn
TAMAM  resim_1bit.bmp                     Resim   1 sayfa   0.00 sn
TAMAM  resim_anim.gif                     Resim   3 sayfa   0.01 sn
TAMAM  resim_anim.webp                    Resim   2 sayfa   0.00 sn
TAMAM  resim_exif_dondur.jpg              Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.bmp                     Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.jpg                     Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.png                     Resim   1 sayfa   0.01 sn
TAMAM  resim_foto.webp                    Resim   1 sayfa   0.02 sn
TAMAM  resim_gri.jpeg                     Resim   1 sayfa   0.01 sn
TAMAM  resim_palet.png                    Resim   1 sayfa   0.02 sn
TAMAM  resim_seffaf.png                   Resim   1 sayfa   0.02 sn
TAMAM  resim_seffaf.webp                  Resim   1 sayfa   0.03 sn
TAMAM  resim_tek.gif                      Resim   1 sayfa   0.00 sn
TAMAM  tiff_cmyk.tif                      TIFF    1 sayfa   0.02 sn
TAMAM  tiff_deflate.tif                   TIFF    2 sayfa   0.01 sn
TAMAM  tiff_g3_faks.tif                   TIFF    3 sayfa   0.02 sn
TAMAM  tiff_g4.tif                        TIFF    4 sayfa   0.01 sn
TAMAM  tiff_g4_uzun.tif                   TIFF   20 sayfa   0.02 sn
TAMAM  tiff_jpeg.tif                      TIFF    2 sayfa   0.02 sn
TAMAM  tiff_lzw.tif                       TIFF    3 sayfa   0.02 sn
TAMAM  tiff_packbits.tif                  TIFF    2 sayfa   0.00 sn
TAMAM  tiff_sikistirmasiz.tiff            TIFF    1 sayfa   0.00 sn
TAMAM  tiff_son_kayit_bozuk.tif           TIFF    2 sayfa   0.00 sn
       uyarı: Dosyada okunamayan 1 sayfa kaydı atlandı (Missing dimensions). Okunabilen 2 sayfa gösteriliyor. Dosya eksik inmiş ya da bozuk olabilir.
TAMAM  udf_4sayfa.udf                     UDF     4 sayfa   0.04 sn
TAMAM  udf_dilekce.udf                    UDF     1 sayfa   0.02 sn
TAMAM  udf_imzali.udf                     UDF     1 sayfa   0.01 sn
TAMAM  udf_tablo_resim.udf                UDF     1 sayfa   0.01 sn
TAMAM  udf_yatay.udf                      UDF     1 sayfa   0.01 sn

Dosya: 53  Sayfa: 119  Hata: 5
```

## kur.log

```
Collecting pyinstaller==6.16.0
  Downloading pyinstaller-6.16.0-py3-none-win_amd64.whl.metadata (8.5 kB)
Collecting pillow==13.0.0 (from -r requirements.txt (line 1))
  Downloading pillow-13.0.0-cp312-cp312-win_amd64.whl.metadata (9.3 kB)
Collecting pypdfium2==5.15.2 (from -r requirements.txt (line 2))
  Downloading pypdfium2-5.15.2-py3-none-win_amd64.whl.metadata (65 kB)
Collecting reportlab==5.1.3 (from -r requirements.txt (line 3))
  Downloading reportlab-5.1.3-py3-none-any.whl.metadata (1.7 kB)
Collecting altgraph (from pyinstaller==6.16.0)
  Downloading altgraph-0.17.5-py2.py3-none-any.whl.metadata (7.5 kB)
Requirement already satisfied: packaging>=22.0 in C:\hostedtoolcache\windows\Python\3.12.10\x64\Lib\site-packages (from pyinstaller==6.16.0) (26.4)
Collecting pefile!=2024.8.26,>=2022.5.30 (from pyinstaller==6.16.0)
  Downloading pefile-2023.2.7-py3-none-any.whl.metadata (1.4 kB)
Collecting pyinstaller-hooks-contrib>=2025.8 (from pyinstaller==6.16.0)
  Downloading pyinstaller_hooks_contrib-2026.10-py3-none-any.whl.metadata (16 kB)
Collecting pywin32-ctypes>=0.2.1 (from pyinstaller==6.16.0)
  Downloading pywin32_ctypes-0.2.3-py3-none-any.whl.metadata (3.9 kB)
Collecting setuptools>=42.0.0 (from pyinstaller==6.16.0)
  Downloading setuptools-84.2.1-py3-none-any.whl.metadata (6.6 kB)
Collecting charset-normalizer (from reportlab==5.1.3->-r requirements.txt (line 3))
  Downloading charset_normalizer-3.5.3-cp312-cp312-win_amd64.whl.metadata (44 kB)
Downloading pyinstaller-6.16.0-py3-none-win_amd64.whl (1.4 MB)
   ---------------------------------------- 1.4/1.4 MB 7.9 MB/s  0:00:00
Downloading pillow-13.0.0-cp312-cp312-win_amd64.whl (7.3 MB)
   ---------------------------------------- 7.3/7.3 MB 19.5 MB/s  0:00:00
Downloading pypdfium2-5.15.2-py3-none-win_amd64.whl (4.2 MB)
   ---------------------------------------- 4.2/4.2 MB 31.4 MB/s  0:00:00
Downloading reportlab-5.1.3-py3-none-any.whl (2.0 MB)
   ---------------------------------------- 2.0/2.0 MB 27.9 MB/s  0:00:00
Downloading pefile-2023.2.7-py3-none-any.whl (71 kB)
Downloading pyinstaller_hooks_contrib-2026.10-py3-none-any.whl (463 kB)
Downloading pywin32_ctypes-0.2.3-py3-none-any.whl (30 kB)
Downloading setuptools-84.2.1-py3-none-any.whl (876 kB)
   ---------------------------------------- 876.3/876.3 kB 19.8 MB/s  0:00:00
Downloading altgraph-0.17.5-py2.py3-none-any.whl (21 kB)
Downloading charset_normalizer-3.5.3-cp312-cp312-win_amd64.whl (214 kB)
Installing collected packages: altgraph, setuptools, pywin32-ctypes, pypdfium2, pyinstaller-hooks-contrib, pillow, pefile, charset-normalizer, reportlab, pyinstaller

Successfully installed altgraph-0.17.5 charset-normalizer-3.5.3 pefile-2023.2.7 pillow-13.0.0 pyinstaller-6.16.0 pyinstaller-hooks-contrib-2026.10 pypdfium2-5.15.2 pywin32-ctypes-0.2.3 reportlab-5.1.3 setuptools-84.2.1
```

## ocr.log

```
[klasor] OCR metni:
T.C. ANTALYA 3. ASLİYE HUKUK MAHKEMESİ
Davacı: Çağrı Şükrü Öztürk
Konu: Tebligat ve ödeme emri itirazı

Dilekçe tarihi: 07.12.2026

[klasor] OCR: 12 / 12 kelime
[tek] OCR metni:
T.C. ANTALYA 3. ASLİYE HUKUK MAHKEMESİ
Davacı: Çağrı Şükrü Öztürk
Konu: Tebligat ve ödeme emri itirazı

Dilekçe tarihi: 07.12.2026

[tek] OCR: 12 / 12 kelime
```

## pyinstaller_onedir.log

```
240 INFO: PyInstaller: 6.16.0, contrib hooks: 2026.10
240 INFO: Python: 3.12.10
261 INFO: Platform: Windows-2025Server-10.0.26100-SP0
261 INFO: Python environment: C:\hostedtoolcache\windows\Python\3.12.10\x64
261 INFO: wrote D:\a\belge-goruntuleyici\belge-goruntuleyici\BelgeGoruntuleyici.spec
269 INFO: Removing temporary files and cleaning cache in C:\Users\runneradmin\AppData\Local\pyinstaller
1562 INFO: Module search paths (PYTHONPATH):
['C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Scripts\\pyinstaller.exe',
 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\python312.zip',
 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\DLLs',
 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib',
 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64',
 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages',
 'D:\\a\\belge-goruntuleyici\\belge-goruntuleyici']
1747 INFO: Appending 'binaries' from .spec
1747 INFO: Appending 'datas' from .spec
1752 INFO: checking Analysis
1752 INFO: Building Analysis because Analysis-00.toc is non existent
1752 INFO: Looking for Python shared library...
1752 INFO: Using Python shared library: C:\hostedtoolcache\windows\Python\3.12.10\x64\python312.dll
1752 INFO: Running Analysis Analysis-00.toc
1752 INFO: Target bytecode optimization level: 0
1752 INFO: Initializing module dependency graph...
1753 INFO: Initializing module graph hook caches...
1763 INFO: Analyzing modules for base_library.zip ...
2655 INFO: Processing standard module hook 'hook-encodings.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
4011 INFO: Processing standard module hook 'hook-pickle.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
4875 INFO: Processing standard module hook 'hook-heapq.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
5364 INFO: Caching module dependency graph...
5390 INFO: Analyzing D:\a\belge-goruntuleyici\belge-goruntuleyici\belge_goruntuleyici.py
5509 INFO: Processing standard module hook 'hook-PIL.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
5578 INFO: Processing standard module hook 'hook-PIL.Image.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
5813 INFO: Processing standard module hook 'hook-xml.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
5835 INFO: Processing standard module hook 'hook-xml.etree.cElementTree.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
5975 INFO: Processing standard module hook 'hook-PIL.ImageFilter.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
6199 INFO: Processing standard module hook 'hook-_ctypes.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
6206 INFO: Processing pre-find-module-path hook 'hook-tkinter.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks\\pre_find_module_path'
6206 INFO: TclTkInfo: initializing cached Tcl/Tk info...
7079 INFO: Processing standard module hook 'hook-_tkinter.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
7195 INFO: Processing standard module hook 'hook-pypdfium2.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\_pyinstaller_hooks_contrib\\stdhooks'
7204 INFO: Processing standard module hook 'hook-pypdfium2_raw.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\_pyinstaller_hooks_contrib\\stdhooks'
7230 INFO: Processing standard module hook 'hook-platform.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
7777 INFO: Processing standard module hook 'hook-reportlab.lib.utils.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\_pyinstaller_hooks_contrib\\stdhooks'
7868 INFO: Processing standard module hook 'hook-reportlab.pdfbase._fontdata.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\_pyinstaller_hooks_contrib\\stdhooks'
8196 INFO: Processing standard module hook 'hook-charset_normalizer.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\_pyinstaller_hooks_contrib\\stdhooks'
8408 INFO: Processing standard module hook 'hook-difflib.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
8645 INFO: Processing standard module hook 'hook-sysconfig.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
8985 INFO: Processing standard module hook 'hook-multiprocessing.util.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
10294 INFO: Processing standard module hook 'hook-xml.dom.domreg.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
10391 INFO: Analyzing hidden import 'PIL._tkinter_finder'
10392 INFO: Analyzing hidden import 'reportlab.pdfbase._can_cmap_data'
10429 INFO: Analyzing hidden import 'reportlab.pdfbase.pdfform'
10440 INFO: Analyzing hidden import 'reportlab.lib.codecharts'
10447 INFO: Analyzing hidden import 'reportlab.lib.extformat'
10449 INFO: Analyzing hidden import 'reportlab.lib.fontfinder'
10455 INFO: Analyzing hidden import 'reportlab.lib.pygments2xpre'
10459 INFO: Analyzing hidden import 'reportlab.lib.testutils'
10499 INFO: Analyzing hidden import 'reportlab.lib.yaml'
10501 INFO: Analyzing hidden import 'pypdfium2.__main__'
10511 INFO: Processing module hooks (post-graph stage)...
10696 INFO: Processing standard module hook 'hook-PIL.SpiderImagePlugin.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
10796 INFO: Processing standard module hook 'hook-_tkinter.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
10808 INFO: Performing binary vs. data reclassification (1096 entries)
11380 INFO: Looking for ctypes DLLs
11388 WARNING: Library winspool.drv required via ctypes not found
11445 INFO: Analyzing run-time hooks ...
11447 INFO: Including run-time hook 'pyi_rth_inspect.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks\\rthooks'
11449 INFO: Including run-time hook 'pyi_rth_pkgutil.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks\\rthooks'
11451 INFO: Including run-time hook 'pyi_rth_multiprocessing.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks\\rthooks'
11453 INFO: Including run-time hook 'pyi_rth__tkinter.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks\\rthooks'
11475 INFO: Creating base_library.zip...
11489 INFO: Looking for dynamic libraries
11941 INFO: Extra DLL search directories (AddDllDirectory): []
11941 INFO: Extra DLL search directories (PATH): []
12695 WARNING: Library not found: could not resolve 'api-ms-win-core-path-l1-1-0.dll', dependency of 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\python312.dll'.
12715 INFO: Warnings written to D:\a\belge-goruntuleyici\belge-goruntuleyici\build\BelgeGoruntuleyici\warn-BelgeGoruntuleyici.txt
12750 INFO: Graph cross-reference written to D:\a\belge-goruntuleyici\belge-goruntuleyici\build\BelgeGoruntuleyici\xref-BelgeGoruntuleyici.html
12780 INFO: checking PYZ
12780 INFO: Building PYZ because PYZ-00.toc is non existent
12780 INFO: Building PYZ (ZlibArchive) D:\a\belge-goruntuleyici\belge-goruntuleyici\build\BelgeGoruntuleyici\PYZ-00.pyz
13222 INFO: Building PYZ (ZlibArchive) D:\a\belge-goruntuleyici\belge-goruntuleyici\build\BelgeGoruntuleyici\PYZ-00.pyz completed successfully.
13235 INFO: checking PKG
13235 INFO: Building PKG because PKG-00.toc is non existent
13235 INFO: Building PKG (CArchive) BelgeGoruntuleyici.pkg
13306 INFO: Building PKG (CArchive) BelgeGoruntuleyici.pkg completed successfully.
13308 INFO: Bootloader C:\hostedtoolcache\windows\Python\3.12.10\x64\Lib\site-packages\PyInstaller\bootloader\Windows-64bit-intel\runw.exe
13308 INFO: checking EXE
13308 INFO: Building EXE because EXE-00.toc is non existent
13308 INFO: Building EXE from EXE-00.toc
13308 INFO: Copying bootloader EXE to D:\a\belge-goruntuleyici\belge-goruntuleyici\build\BelgeGoruntuleyici\BelgeGoruntuleyici.exe
13310 INFO: Copying icon to EXE
13312 INFO: Copying version information to EXE
13314 INFO: Copying 0 resources to EXE
13314 INFO: Embedding manifest in EXE
13316 INFO: Appending PKG archive to EXE
13318 INFO: Fixing EXE headers
13365 INFO: Building EXE from EXE-00.toc completed successfully.
13372 INFO: checking COLLECT
13372 INFO: Building COLLECT because COLLECT-00.toc is non existent
13372 INFO: Building COLLECT COLLECT-00.toc
13922 INFO: Building COLLECT COLLECT-00.toc completed successfully.
13936 INFO: Build complete! The results are available in: D:\a\belge-goruntuleyici\belge-goruntuleyici\dist
```

## pyinstaller_onefile.log

```
93 INFO: PyInstaller: 6.16.0, contrib hooks: 2026.10
93 INFO: Python: 3.12.10
124 INFO: Platform: Windows-2025Server-10.0.26100-SP0
124 INFO: Python environment: C:\hostedtoolcache\windows\Python\3.12.10\x64
125 INFO: wrote D:\a\belge-goruntuleyici\belge-goruntuleyici\BelgeGoruntuleyici.spec
1159 INFO: Module search paths (PYTHONPATH):
['C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Scripts\\pyinstaller.exe',
 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\python312.zip',
 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\DLLs',
 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib',
 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64',
 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages',
 'D:\\a\\belge-goruntuleyici\\belge-goruntuleyici']
1336 INFO: Appending 'binaries' from .spec
1336 INFO: Appending 'datas' from .spec
1341 INFO: checking Analysis
1341 INFO: Building Analysis because Analysis-00.toc is non existent
1341 INFO: Looking for Python shared library...
1341 INFO: Using Python shared library: C:\hostedtoolcache\windows\Python\3.12.10\x64\python312.dll
1341 INFO: Running Analysis Analysis-00.toc
1341 INFO: Target bytecode optimization level: 0
1341 INFO: Initializing module dependency graph...
1342 INFO: Initializing module graph hook caches...
1352 INFO: Analyzing modules for base_library.zip ...
2208 INFO: Processing standard module hook 'hook-encodings.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
3394 INFO: Processing standard module hook 'hook-pickle.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
4238 INFO: Processing standard module hook 'hook-heapq.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
4497 INFO: Caching module dependency graph...
4521 INFO: Analyzing D:\a\belge-goruntuleyici\belge-goruntuleyici\belge_goruntuleyici.py
4636 INFO: Processing standard module hook 'hook-PIL.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
4702 INFO: Processing standard module hook 'hook-PIL.Image.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
4936 INFO: Processing standard module hook 'hook-xml.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
4991 INFO: Processing standard module hook 'hook-xml.etree.cElementTree.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
5101 INFO: Processing standard module hook 'hook-PIL.ImageFilter.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
5318 INFO: Processing standard module hook 'hook-_ctypes.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
5326 INFO: Processing pre-find-module-path hook 'hook-tkinter.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks\\pre_find_module_path'
5326 INFO: TclTkInfo: initializing cached Tcl/Tk info...
5504 INFO: Processing standard module hook 'hook-_tkinter.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
5584 INFO: Processing standard module hook 'hook-pypdfium2.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\_pyinstaller_hooks_contrib\\stdhooks'
5594 INFO: Processing standard module hook 'hook-pypdfium2_raw.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\_pyinstaller_hooks_contrib\\stdhooks'
5616 INFO: Processing standard module hook 'hook-platform.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
6193 INFO: Processing standard module hook 'hook-reportlab.lib.utils.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\_pyinstaller_hooks_contrib\\stdhooks'
6289 INFO: Processing standard module hook 'hook-reportlab.pdfbase._fontdata.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\_pyinstaller_hooks_contrib\\stdhooks'
6666 INFO: Processing standard module hook 'hook-charset_normalizer.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\_pyinstaller_hooks_contrib\\stdhooks'
6899 INFO: Processing standard module hook 'hook-difflib.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
7104 INFO: Processing standard module hook 'hook-sysconfig.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
7390 INFO: Processing standard module hook 'hook-multiprocessing.util.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
8719 INFO: Processing standard module hook 'hook-xml.dom.domreg.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
8816 INFO: Analyzing hidden import 'PIL._tkinter_finder'
8817 INFO: Analyzing hidden import 'reportlab.pdfbase._can_cmap_data'
8855 INFO: Analyzing hidden import 'reportlab.pdfbase.pdfform'
8864 INFO: Analyzing hidden import 'reportlab.lib.codecharts'
8871 INFO: Analyzing hidden import 'reportlab.lib.extformat'
8873 INFO: Analyzing hidden import 'reportlab.lib.fontfinder'
8879 INFO: Analyzing hidden import 'reportlab.lib.pygments2xpre'
8882 INFO: Analyzing hidden import 'reportlab.lib.testutils'
8915 INFO: Analyzing hidden import 'reportlab.lib.yaml'
8918 INFO: Analyzing hidden import 'pypdfium2.__main__'
8928 INFO: Processing module hooks (post-graph stage)...
9098 INFO: Processing standard module hook 'hook-PIL.SpiderImagePlugin.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
9193 INFO: Processing standard module hook 'hook-_tkinter.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks'
9204 INFO: Performing binary vs. data reclassification (1096 entries)
9258 INFO: Looking for ctypes DLLs
9267 WARNING: Library winspool.drv required via ctypes not found
9321 INFO: Analyzing run-time hooks ...
9325 INFO: Including run-time hook 'pyi_rth_inspect.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks\\rthooks'
9327 INFO: Including run-time hook 'pyi_rth_pkgutil.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks\\rthooks'
9327 INFO: Including run-time hook 'pyi_rth_multiprocessing.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks\\rthooks'
9329 INFO: Including run-time hook 'pyi_rth__tkinter.py' from 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\Lib\\site-packages\\PyInstaller\\hooks\\rthooks'
9351 INFO: Creating base_library.zip...
9364 INFO: Looking for dynamic libraries
9628 INFO: Extra DLL search directories (AddDllDirectory): []
9628 INFO: Extra DLL search directories (PATH): []
10095 WARNING: Library not found: could not resolve 'api-ms-win-core-path-l1-1-0.dll', dependency of 'C:\\hostedtoolcache\\windows\\Python\\3.12.10\\x64\\python312.dll'.
10113 INFO: Warnings written to D:\a\belge-goruntuleyici\belge-goruntuleyici\build1\BelgeGoruntuleyici\warn-BelgeGoruntuleyici.txt
10142 INFO: Graph cross-reference written to D:\a\belge-goruntuleyici\belge-goruntuleyici\build1\BelgeGoruntuleyici\xref-BelgeGoruntuleyici.html
10172 INFO: checking PYZ
10172 INFO: Building PYZ because PYZ-00.toc is non existent
10172 INFO: Building PYZ (ZlibArchive) D:\a\belge-goruntuleyici\belge-goruntuleyici\build1\BelgeGoruntuleyici\PYZ-00.pyz
10621 INFO: Building PYZ (ZlibArchive) D:\a\belge-goruntuleyici\belge-goruntuleyici\build1\BelgeGoruntuleyici\PYZ-00.pyz completed successfully.
10641 INFO: checking PKG
10641 INFO: Building PKG because PKG-00.toc is non existent
10641 INFO: Building PKG (CArchive) BelgeGoruntuleyici.pkg
24396 INFO: Building PKG (CArchive) BelgeGoruntuleyici.pkg completed successfully.
24412 INFO: Bootloader C:\hostedtoolcache\windows\Python\3.12.10\x64\Lib\site-packages\PyInstaller\bootloader\Windows-64bit-intel\runw.exe
24412 INFO: checking EXE
24412 INFO: Building EXE because EXE-00.toc is non existent
24412 INFO: Building EXE from EXE-00.toc
24412 INFO: Copying bootloader EXE to D:\a\belge-goruntuleyici\belge-goruntuleyici\dist1\BelgeGoruntuleyici.exe
24414 INFO: Copying icon to EXE
24415 INFO: Copying version information to EXE
24419 INFO: Copying 0 resources to EXE
24419 INFO: Embedding manifest in EXE
24419 INFO: Appending PKG archive to EXE
24452 INFO: Fixing EXE headers
24880 INFO: Building EXE from EXE-00.toc completed successfully.
24895 INFO: Build complete! The results are available in: D:\a\belge-goruntuleyici\belge-goruntuleyici\dist1
```

## sagtik.log

```
pdf komutu: "D:\a\belge-goruntuleyici\belge-goruntuleyici\dist\BelgeGoruntuleyici\BelgeGoruntuleyici.exe" --yazdir "%1"
jpg menü metni: Belge Görüntüleyici ile yazdır
.udf: BelgeGoruntuleyici.UDF
.pdf: ikon=C:\Users\runneradmin\AppData\Local\BelgeGoruntuleyici\ikonlar\pdf.ico var=True openwith=BelgeGoruntuleyici.PDF
.rar: ikon=C:\Users\runneradmin\AppData\Local\BelgeGoruntuleyici\ikonlar\rar.ico var=True openwith=BelgeGoruntuleyici.RAR
.zip: ikon=C:\Users\runneradmin\AppData\Local\BelgeGoruntuleyici\ikonlar\zip.ico var=True openwith=BelgeGoruntuleyici.ZIP
.tif: ikon=C:\Users\runneradmin\AppData\Local\BelgeGoruntuleyici\ikonlar\tif.ico var=True openwith=BelgeGoruntuleyici.TIF
.jpg: ikon=C:\Users\runneradmin\AppData\Local\BelgeGoruntuleyici\ikonlar\jpg.ico var=True openwith=BelgeGoruntuleyici.JPG
udf ikonu (32px): sol altta UDF rengi 56 piksel
exe sürüm bilgisi: Belge Görüntüleyici 1.8.0 Epix
kaldırıldıktan sonra kalan: False
toplanan: 4
D:\a\belge-goruntuleyici\belge-goruntuleyici\test_dosyalari\pdf_tek.pdf
D:\a\belge-goruntuleyici\belge-goruntuleyici\test_dosyalari\resim_foto.jpg
D:\a\belge-goruntuleyici\belge-goruntuleyici\test_dosyalari\tiff_g4.tif
D:\a\belge-goruntuleyici\belge-goruntuleyici\test_dosyalari\udf_dilekce.udf
```

## selftest_raporu_klasor.txt

```
Belge Görüntüleyici 1.8.0 - selftest
Tarih: 2026-12-07 17:08:14
Python: 3.12.10
Ekran dpi: 96.0

TAMAM  ek_ara_kayit_bozuk.tif             TIFF    2 sayfa   0.74 sn
TAMAM  ek_deflate_tahminci.tif            TIFF    2 sayfa   0.54 sn
TAMAM  ek_doseme_g4.tif                   TIFF    3 sayfa   0.38 sn
TAMAM  ek_doseme_lzw_tahminci.tif         TIFF    2 sayfa   0.51 sn
TAMAM  ek_faks_g3_1d_fill2.tif            TIFF    3 sayfa   0.37 sn
TAMAM  ek_faks_g3_2d_fill2.tif            TIFF    3 sayfa   0.36 sn
TAMAM  ek_faks_g4_fill2.tif               TIFF    3 sayfa   0.37 sn
TAMAM  ek_jpeg_ycbcr.tif                  TIFF    2 sayfa   0.52 sn
TAMAM  ek_kayit_dosya_disinda.tif         TIFF    2 sayfa   0.32 sn
TAMAM  ek_lzw_tahminci.tif                TIFF    2 sayfa   0.53 sn
TAMAM  ek_tek_serit_g4.tif                TIFF    3 sayfa   0.37 sn
TAMAM  ek_yarim_veri.tif                  TIFF    1 sayfa   0.21 sn
TAMAM  ocr_taranmis.pdf                   PDF     1 sayfa   0.73 sn  OCR: 12/12 kelime, güven %95
TAMAM  ocr_turkce.png                     Resim   1 sayfa   0.63 sn  OCR: 12/12 kelime, güven %95
TAMAM  pdf_cok.pdf                        PDF     6 sayfa   0.75 sn
TAMAM  pdf_tek.pdf                        PDF     1 sayfa   0.44 sn
TAMAM  pdf_uzun.pdf                       PDF    12 sayfa   0.75 sn
TAMAM  pdf_yatay.pdf                      PDF     2 sayfa   0.61 sn
TAMAM  resim_16bit.png                    Resim   1 sayfa   0.16 sn
TAMAM  resim_1bit.bmp                     Resim   1 sayfa   0.25 sn
TAMAM  resim_anim.gif                     Resim   3 sayfa   0.31 sn
TAMAM  resim_anim.webp                    Resim   2 sayfa   0.26 sn
TAMAM  resim_exif_dondur.jpg              Resim   1 sayfa   0.50 sn
TAMAM  resim_foto.bmp                     Resim   1 sayfa   0.34 sn
TAMAM  resim_foto.jpg                     Resim   1 sayfa   0.35 sn
TAMAM  resim_foto.png                     Resim   1 sayfa   0.34 sn
TAMAM  resim_foto.webp                    Resim   1 sayfa   0.36 sn
TAMAM  resim_gri.jpeg                     Resim   1 sayfa   0.23 sn
TAMAM  resim_palet.png                    Resim   1 sayfa   0.35 sn
TAMAM  resim_seffaf.png                   Resim   1 sayfa   0.35 sn
TAMAM  resim_seffaf.webp                  Resim   1 sayfa   0.36 sn
TAMAM  resim_tek.gif                      Resim   1 sayfa   0.17 sn
TAMAM  tiff_cmyk.tif                      TIFF    1 sayfa   0.30 sn
TAMAM  tiff_deflate.tif                   TIFF    2 sayfa   0.56 sn
TAMAM  tiff_g3_faks.tif                   TIFF    3 sayfa   0.60 sn
TAMAM  tiff_g4_uzun.tif                   TIFF   20 sayfa   0.37 sn
TAMAM  tiff_g4.tif                        TIFF    4 sayfa   0.39 sn
TAMAM  tiff_jpeg.tif                      TIFF    2 sayfa   0.61 sn
TAMAM  tiff_lzw.tif                       TIFF    3 sayfa   0.65 sn
TAMAM  tiff_packbits.tif                  TIFF    2 sayfa   0.33 sn
TAMAM  tiff_sikistirmasiz.tiff            TIFF    1 sayfa   0.20 sn
TAMAM  tiff_son_kayit_bozuk.tif           TIFF    2 sayfa   0.34 sn
TAMAM  udf_4sayfa.udf                     UDF     4 sayfa   0.79 sn
TAMAM  udf_dilekce.udf                    UDF     1 sayfa   0.46 sn
TAMAM  udf_imzali.udf                     UDF     1 sayfa   0.43 sn
TAMAM  udf_tablo_resim.udf                UDF     1 sayfa   0.45 sn
TAMAM  udf_yatay.udf                      UDF     1 sayfa   0.44 sn
TAMAM  belgeler.rar                       ARŞİV   3 belge   6 sayfa   0.40 sn
TAMAM  dava_dosyasi.zip                   ARŞİV   5 belge  15 sayfa   0.36 sn
TAMAM  eski_turkce.zip                    ARŞİV   2 belge   4 sayfa   0.16 sn
TAMAM  sifreli_aes.zip                    ARŞİV   2 belge   2 sayfa   0.92 sn
TAMAM  sifreli.7z                         ARŞİV   1 belge   4 sayfa   0.21 sn
TAMAM  tehlikeli.zip                      ARŞİV   0 belge   0 sayfa   0.06 sn
TAMAM  yerine_resim_1bit.bmp              yerine kaydet (1200, 800) -> (600, 800)
TAMAM  yerine_resim_foto.jpg              yerine kaydet (1200, 800) -> (600, 800)
TAMAM  yerine_resim_seffaf.png            yerine kaydet (1200, 800) -> (600, 800)
TAMAM  yerine_tiff_sikistirmasiz.tiff     yerine kaydet (850, 1100) -> (425, 1100)

Dosya: 53
HATALAR: 0
```

## selftest_raporu_tek.txt

```
Belge Görüntüleyici 1.8.0 - selftest
Tarih: 2026-12-07 17:08:44
Python: 3.12.10
Ekran dpi: 96.0

TAMAM  ek_ara_kayit_bozuk.tif             TIFF    2 sayfa   0.41 sn
TAMAM  ek_deflate_tahminci.tif            TIFF    2 sayfa   0.52 sn
TAMAM  ek_doseme_g4.tif                   TIFF    3 sayfa   0.38 sn
TAMAM  ek_doseme_lzw_tahminci.tif         TIFF    2 sayfa   0.56 sn
TAMAM  ek_faks_g3_1d_fill2.tif            TIFF    3 sayfa   0.41 sn
TAMAM  ek_faks_g3_2d_fill2.tif            TIFF    3 sayfa   0.38 sn
TAMAM  ek_faks_g4_fill2.tif               TIFF    3 sayfa   0.37 sn
TAMAM  ek_jpeg_ycbcr.tif                  TIFF    2 sayfa   0.52 sn
TAMAM  ek_kayit_dosya_disinda.tif         TIFF    2 sayfa   0.33 sn
TAMAM  ek_lzw_tahminci.tif                TIFF    2 sayfa   0.50 sn
TAMAM  ek_tek_serit_g4.tif                TIFF    3 sayfa   0.38 sn
TAMAM  ek_yarim_veri.tif                  TIFF    1 sayfa   0.24 sn
TAMAM  ocr_taranmis.pdf                   PDF     1 sayfa   0.84 sn  OCR: 12/12 kelime, güven %95
TAMAM  ocr_turkce.png                     Resim   1 sayfa   0.60 sn  OCR: 12/12 kelime, güven %95
TAMAM  pdf_cok.pdf                        PDF     6 sayfa   0.75 sn
TAMAM  pdf_tek.pdf                        PDF     1 sayfa   0.45 sn
TAMAM  pdf_uzun.pdf                       PDF    12 sayfa   0.81 sn
TAMAM  pdf_yatay.pdf                      PDF     2 sayfa   0.66 sn
TAMAM  resim_16bit.png                    Resim   1 sayfa   0.16 sn
TAMAM  resim_1bit.bmp                     Resim   1 sayfa   0.23 sn
TAMAM  resim_anim.gif                     Resim   3 sayfa   0.29 sn
TAMAM  resim_anim.webp                    Resim   2 sayfa   0.26 sn
TAMAM  resim_exif_dondur.jpg              Resim   1 sayfa   0.50 sn
TAMAM  resim_foto.bmp                     Resim   1 sayfa   0.34 sn
TAMAM  resim_foto.jpg                     Resim   1 sayfa   0.35 sn
TAMAM  resim_foto.png                     Resim   1 sayfa   0.33 sn
TAMAM  resim_foto.webp                    Resim   1 sayfa   0.35 sn
TAMAM  resim_gri.jpeg                     Resim   1 sayfa   0.23 sn
TAMAM  resim_palet.png                    Resim   1 sayfa   0.34 sn
TAMAM  resim_seffaf.png                   Resim   1 sayfa   0.34 sn
TAMAM  resim_seffaf.webp                  Resim   1 sayfa   0.37 sn
TAMAM  resim_tek.gif                      Resim   1 sayfa   0.19 sn
TAMAM  tiff_cmyk.tif                      TIFF    1 sayfa   0.33 sn
TAMAM  tiff_deflate.tif                   TIFF    2 sayfa   0.57 sn
TAMAM  tiff_g3_faks.tif                   TIFF    3 sayfa   0.59 sn
TAMAM  tiff_g4_uzun.tif                   TIFF   20 sayfa   0.35 sn
TAMAM  tiff_g4.tif                        TIFF    4 sayfa   0.38 sn
TAMAM  tiff_jpeg.tif                      TIFF    2 sayfa   0.61 sn
TAMAM  tiff_lzw.tif                       TIFF    3 sayfa   0.64 sn
TAMAM  tiff_packbits.tif                  TIFF    2 sayfa   0.33 sn
TAMAM  tiff_sikistirmasiz.tiff            TIFF    1 sayfa   0.20 sn
TAMAM  tiff_son_kayit_bozuk.tif           TIFF    2 sayfa   0.34 sn
TAMAM  udf_4sayfa.udf                     UDF     4 sayfa   0.74 sn
TAMAM  udf_dilekce.udf                    UDF     1 sayfa   0.45 sn
TAMAM  udf_imzali.udf                     UDF     1 sayfa   0.42 sn
TAMAM  udf_tablo_resim.udf                UDF     1 sayfa   0.44 sn
TAMAM  udf_yatay.udf                      UDF     1 sayfa   0.38 sn
TAMAM  belgeler.rar                       ARŞİV   3 belge   6 sayfa   0.39 sn
TAMAM  dava_dosyasi.zip                   ARŞİV   5 belge  15 sayfa   0.34 sn
TAMAM  eski_turkce.zip                    ARŞİV   2 belge   4 sayfa   0.15 sn
TAMAM  sifreli_aes.zip                    ARŞİV   2 belge   2 sayfa   0.35 sn
TAMAM  sifreli.7z                         ARŞİV   1 belge   4 sayfa   0.20 sn
TAMAM  tehlikeli.zip                      ARŞİV   0 belge   0 sayfa   0.05 sn
TAMAM  yerine_resim_1bit.bmp              yerine kaydet (1200, 800) -> (600, 800)
TAMAM  yerine_resim_foto.jpg              yerine kaydet (1200, 800) -> (600, 800)
TAMAM  yerine_resim_seffaf.png            yerine kaydet (1200, 800) -> (600, 800)
TAMAM  yerine_tiff_sikistirmasiz.tiff     yerine kaydet (850, 1100) -> (425, 1100)

Dosya: 53
HATALAR: 0
```

## sha256.txt

```
9792132c3eda0b73ebd5e724e0533b36007607337a3988585c02c3b20a6c6fc7  57016770  BelgeGoruntuleyici-portable.zip
e94a525fee35179024fb8ebf3a791700bbfcb27eecac7cb19d1ef6f2b9faefe7  55340346  BelgeGoruntuleyici-tek-exe.zip
```

## tesseract.log

```
indirildi ve doğrulandı: kurulum.exe
27 dosya: tesseract.exe, libLerc.dll, libarchive-13.dll, libb2-1.dll, libbz2-1.dll, libcrypto-3-x64.dll, libdeflate.dll, libexpat-1.dll, libgcc_s_seh-1.dll, libgif-7.dll, libiconv-2.dll, libjbig-0.dll, libjpeg-8.dll, libleptonica-6.dll, liblz4.dll, liblzma-5.dll, libopenjp2-7.dll, libpng16-16.dll, libsharpyuv-0.dll, libstdc++-6.dll, libtesseract-5.dll, libtiff-6.dll, libwebp-7.dll, libwebpmux-3.dll, libwinpthread-1.dll, libzstd.dll, zlib1.dll
hata ayıklama bilgisi silindi: C:\mingw64\bin\strip.EXE
indirildi ve doğrulandı: tur.traineddata
indirildi ve doğrulandı: eng.traineddata
Tesseract klasörü hazır: D:\a\belge-goruntuleyici\belge-goruntuleyici\tesseract (35.7 MB)
tesseract v5.4.0.20240606
 leptonica-1.84.1
List of available languages in "tesseract\tessdata/" (2):
eng
tur
```

## test_uret.log

```
Dosya: 53  Sayfa: 119  Hata: 5
```

## yazdir.log

```
Belge Görüntüleyici 1.8.0 - yazdırma sınaması
YAZDIRILDI: 6 sayfa -> D:\a\belge-goruntuleyici\belge-goruntuleyici\sina_yazdir\pdf_cok.pdf.yazdir.pdf
[pdf_cok.pdf] yazıcı çıktısı: 6 sayfa (beklenen 6), 1811914 bayt
Belge Görüntüleyici 1.8.0 - yazdırma sınaması
YAZDIRILDI: 3 sayfa -> D:\a\belge-goruntuleyici\belge-goruntuleyici\sina_yazdir\tiff_g3_faks.tif.yazdir.pdf
[tiff_g3_faks.tif] yazıcı çıktısı: 3 sayfa (beklenen 3), 767579 bayt
Belge Görüntüleyici 1.8.0 - yazdırma sınaması
YAZDIRILDI: 1 sayfa -> D:\a\belge-goruntuleyici\belge-goruntuleyici\sina_yazdir\udf_dilekce.udf.yazdir.pdf
[udf_dilekce.udf] yazıcı çıktısı: 1 sayfa (beklenen 1), 235497 bayt
Belge Görüntüleyici 1.8.0 - yazdırma sınaması
YAZDIRILDI: 2 sayfa -> D:\a\belge-goruntuleyici\belge-goruntuleyici\sina_yazdir\pdf_yatay.pdf.yazdir.pdf
[pdf_yatay.pdf] yazıcı çıktısı: 2 sayfa (beklenen 2), 561239 bayt
Belge Görüntüleyici 1.8.0 - toplu yazdırma sınaması
TOPLU: 5 belge, 15 sayfa, 0 hata
[toplu dava_dosyasi.zip] 5 belge / 15 sayfa (beklenen 5 / 15)
Belge Görüntüleyici 1.8.0 - toplu yazdırma sınaması
TOPLU: 3 belge, 6 sayfa, 0 hata
[toplu belgeler.rar] 3 belge / 6 sayfa (beklenen 3 / 6)
Belge Görüntüleyici 1.8.0 - toplu yazdırma sınaması
TOPLU: 1 belge, 4 sayfa, 0 hata
[toplu sifreli.7z] 1 belge / 4 sayfa (beklenen 1 / 4)
Belge Görüntüleyici 1.8.0 - düzen sınaması
DUZEN: 10 sayfa, 10 kağıt, dikey
[düzen 1/kâğıt] 10 kâğıt, yatay=0 (beklenen 10, 0)
Belge Görüntüleyici 1.8.0 - düzen sınaması
DUZEN: 10 sayfa, 5 kağıt, yatay
[düzen 2/kâğıt] 5 kâğıt, yatay=1 (beklenen 5, 1)
Belge Görüntüleyici 1.8.0 - düzen sınaması
DUZEN: 10 sayfa, 3 kağıt, dikey
[düzen 4/kâğıt] 3 kâğıt, yatay=0 (beklenen 3, 0)
Belge Görüntüleyici 1.8.0 - düzen sınaması
DUZEN: 10 sayfa, 2 kağıt, dikey
[düzen 9/kâğıt] 2 kâğıt, yatay=0 (beklenen 2, 0)
```

## yazicilar.log

```

Name                   DriverName
----                   ----------
Microsoft Print to PDF Microsoft Print To PDF


```
