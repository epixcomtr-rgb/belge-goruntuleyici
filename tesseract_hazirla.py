# -*- coding: utf-8 -*-
"""Derleme sırasında programa gömülecek Tesseract OCR klasörünü hazırlar (Windows).

python tesseract_hazirla.py <7z.exe> <çıktı klasörü>

- UB Mannheim'ın Windows derlemesi (Tesseract 5.4.0) sabit adresten indirilir, SHA-256 denetlenir,
  7-Zip ile açılır.
- tesseract.exe'nin gerçekten kullandığı DLL'ler içe aktarma tablosundan zincirleme bulunur (pefile);
  eğitim araçları, Java dosyaları ve belgeler alınmaz.
- DLL'lerdeki hata ayıklama bilgisi silinir (libtesseract 101 MB -> ~4 MB); strip.exe yoksa olduğu gibi kalır.
- Türkçe (tessdata_best) ve İngilizce (tessdata_fast) modeller sabit sürümden indirilip denetlenir.
- Aranabilir PDF / TSV / metin çıktısı için configs ve pdf.ttf, bir de lisans metni kopyalanır.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request

KURULUM = ("https://github.com/UB-Mannheim/tesseract/releases/download/v5.4.0.20240606/"
           "tesseract-ocr-w64-setup-5.4.0.20240606.exe",
           "c885fff6998e0608ba4bb8ab51436e1c6775c2bafc2559a19b423e18678b60c9")
MODELLER = {
    "tur.traineddata": ("https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/"
                        "e12c65a915945e4c28e237a9b52bc4a8f39a0cec/tur.traineddata",
                        "e0c3338dc17503dc7d335a507c9ae01b2b46cfd07561171e1e1ac55d85e8e438"),
    "eng.traineddata": ("https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/"
                        "87416418657359cb625c412a48b6e1d6d41c29bd/eng.traineddata",
                        "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"),
}
CONFIGS = ("pdf", "tsv", "txt")


def indir(adres, hedef, ozet):
    for deneme in range(4):
        try:
            with urllib.request.urlopen(adres, timeout=120) as y, open(hedef, "wb") as f:
                shutil.copyfileobj(y, f)
            break
        except Exception:
            if deneme == 3:
                raise
    with open(hedef, "rb") as f:
        gercek = hashlib.sha256(f.read()).hexdigest()
    if gercek != ozet:
        raise SystemExit("SHA-256 tutmuyor: %s\n  beklenen %s\n  gelen    %s" % (adres, ozet, gercek))
    print("indirildi ve doğrulandı:", os.path.basename(hedef))


def bagimliliklar(kok):
    import pefile
    mevcut = {f.lower(): f for f in os.listdir(kok) if f.lower().endswith(".dll")}
    gerek, kuyruk = set(), ["tesseract.exe"]
    while kuyruk:
        pe = pefile.PE(os.path.join(kok, kuyruk.pop()), fast_load=True)
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                               pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
        for g in list(getattr(pe, "DIRECTORY_ENTRY_IMPORT", [])) + list(getattr(pe, "DIRECTORY_ENTRY_DELAY_IMPORT", [])):
            d = g.dll.decode().lower()
            if d in mevcut and d not in gerek:
                gerek.add(d)
                kuyruk.append(mevcut[d])
    return sorted(mevcut[d] for d in gerek)


def strip_bul():
    adaylar = [shutil.which("strip")]
    for kok in (r"C:\Strawberry\c\bin", r"C:\msys64\mingw64\bin", r"C:\msys64\ucrt64\bin",
                r"C:\ProgramData\mingw64\mingw64\bin", r"C:\mingw64\bin"):
        adaylar.append(os.path.join(kok, "strip.exe"))
    return next((a for a in adaylar if a and os.path.isfile(a)), None)


def main():
    yedizip, cikti = sys.argv[1], os.path.abspath(sys.argv[2])
    gecici = tempfile.mkdtemp(prefix="tess_")
    kurulum = os.path.join(gecici, "kurulum.exe")
    indir(KURULUM[0], kurulum, KURULUM[1])
    ham = os.path.join(gecici, "ham")
    subprocess.run([yedizip, "x", "-y", "-o" + ham, kurulum], check=True, stdout=subprocess.DEVNULL)
    shutil.rmtree(cikti, ignore_errors=True)
    os.makedirs(os.path.join(cikti, "tessdata", "configs"))
    dosyalar = ["tesseract.exe"] + bagimliliklar(ham)
    for f in dosyalar:
        shutil.copyfile(os.path.join(ham, f), os.path.join(cikti, f))
    print("%d dosya: %s" % (len(dosyalar), ", ".join(dosyalar)))
    strip = strip_bul()
    if strip:
        for f in dosyalar:
            if f.lower().endswith(".dll"):
                subprocess.run([strip, "--strip-debug", os.path.join(cikti, f)], check=False)
        print("hata ayıklama bilgisi silindi:", strip)
    else:
        print("UYARI: strip.exe bulunamadı, DLL'ler küçültülmedi")
    for c in CONFIGS:
        shutil.copyfile(os.path.join(ham, "tessdata", "configs", c), os.path.join(cikti, "tessdata", "configs", c))
    shutil.copyfile(os.path.join(ham, "tessdata", "pdf.ttf"), os.path.join(cikti, "tessdata", "pdf.ttf"))
    for ad, (adres, ozet) in MODELLER.items():
        indir(adres, os.path.join(cikti, "tessdata", ad), ozet)
    lisans = os.path.join(ham, "doc", "LICENSE")
    if os.path.isfile(lisans):
        shutil.copyfile(lisans, os.path.join(cikti, "LICENSE-Tesseract.txt"))
    toplam = sum(os.path.getsize(os.path.join(r, f)) for r, _d, fs in os.walk(cikti) for f in fs)
    print("Tesseract klasörü hazır: %s (%.1f MB)" % (cikti, toplam / 1e6))
    shutil.rmtree(gecici, ignore_errors=True)


if __name__ == "__main__":
    main()
