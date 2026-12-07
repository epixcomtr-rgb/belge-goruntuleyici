# -*- coding: utf-8 -*-
"""ZIP (WinZip), RAR (WinRAR) ve 7z arşivlerinin içini listeler, tek tek dosya çıkarır.

- ZIP: Python'un zipfile modülü. Windows'ta Türkçe adlarla yapılmış eski zip'lerde
  dosya adları cp437 sanılıp bozuk görünür; UTF-8 işareti olmayan adlar cp857
  (Türkçe DOS kod sayfası) olarak yeniden çözülür.
- RAR / 7z / zipfile'ın açamadığı zip'ler (AES şifreli, Deflate64…): 7-Zip
  (programla birlikte gelen 7z.exe + 7z.dll; Linux'ta sistemdeki 7z).
Dosyalar her zaman arşivdeki yoluyla değil, güvenli bir adla geçici klasöre çıkarılır
(../ ile dışarı yazma ya da tuhaf adlar sorun olmaz).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ARSIV_UZANTILARI = (".zip", ".rar", ".7z")
# Tek bir dosya için üst sınır (arşiv bombasına karşı)
AZAMI_BOYUT = 2 * 1024 ** 3


class ArsivHatasi(Exception):
    pass


class ArsivSifreGerekli(ArsivHatasi):
    def __init__(self, yanlis=False):
        self.yanlis = yanlis
        super().__init__("Arşiv şifreli. Şifre yanlış." if yanlis else "Arşiv şifreli. Şifre gerekiyor.")


class Giris:
    """Arşivdeki bir dosya ya da klasör."""

    def __init__(self, yol, boyut=0, klasor=False, sifreli=False, anahtar=None):
        self.yol = yol.replace("\\", "/").strip("/")
        self.boyut = boyut
        self.klasor = klasor
        self.sifreli = sifreli
        self.anahtar = anahtar if anahtar is not None else yol   # arşivden okurken kullanılan ad

    @property
    def ad(self):
        return self.yol.rsplit("/", 1)[-1]

    def __repr__(self):
        return "Giris(%r, %d%s)" % (self.yol, self.boyut, ", klasör" if self.klasor else "")


def imza_turu(yol):
    try:
        with open(yol, "rb") as f:
            bas = f.read(8)
    except OSError:
        return None
    if bas.startswith(b"Rar!\x1a\x07"):
        return "rar"
    if bas.startswith(b"7z\xbc\xaf\x27\x1c"):
        return "7z"
    if bas[:2] == b"PK":
        return "zip"
    return None


def arsiv_mi(yol):
    """Uzantıya ya da imzaya göre arşiv mi? (.udf de bir zip'tir ama arşiv sayılmaz.)"""
    uz = os.path.splitext(yol)[1].lower()
    if uz == ".udf":
        return False
    if uz in ARSIV_UZANTILARI:
        return True
    tur = imza_turu(yol)
    if tur in ("rar", "7z"):
        return True
    if tur == "zip" and uz not in (".udf",):
        # İçinde content.xml varsa UDF'dir (uzantısı değiştirilmiş olabilir)
        try:
            with zipfile.ZipFile(yol) as z:
                return "content.xml" not in {n.lower() for n in z.namelist()}
        except Exception:
            return False
    return False


def yedizip_yolu():
    adaylar = []
    if getattr(sys, "frozen", False):
        taban = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        adaylar += [os.path.join(taban, "7z", "7z.exe"), os.path.join(os.path.dirname(sys.executable), "7z", "7z.exe")]
    adaylar.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "7z", "7z.exe"))
    for a in adaylar:
        if os.path.isfile(a):
            return a
    for ad in ("7z", "7zz", "7za"):
        y = shutil.which(ad)
        if y:
            return y
    for kok in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if kok and os.path.isfile(os.path.join(kok, "7-Zip", "7z.exe")):
            return os.path.join(kok, "7-Zip", "7z.exe")
    return None


def _guvenli_ad(ad):
    ad = ad.replace("\\", "/").rsplit("/", 1)[-1]
    ad = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", ad).strip(" .") or "dosya"
    return ad[:150]


class _Arsiv:
    def __init__(self, yol):
        self.yol = yol
        self.ad = os.path.basename(yol)
        self.sifre = None
        self.girisler = []
        self._gecici = tempfile.mkdtemp(prefix="bg_arsiv_")
        self._sayac = 0

    def _hedef(self, giris):
        self._sayac += 1
        klasor = os.path.join(self._gecici, "%04d" % self._sayac)
        os.makedirs(klasor, exist_ok=True)
        return os.path.join(klasor, _guvenli_ad(giris.ad))

    def kapat(self):
        shutil.rmtree(self._gecici, ignore_errors=True)


class ZipArsiv(_Arsiv):
    tur = "ZIP"

    def __init__(self, yol, sifre=None):
        super().__init__(yol)
        try:
            self.z = zipfile.ZipFile(yol)
        except (zipfile.BadZipFile, OSError) as e:
            self.kapat()
            raise ArsivHatasi("ZIP açılamadı: %s" % e)
        self.sifre = sifre
        klasorler = set()
        for bilgi in self.z.infolist():
            ad = bilgi.filename
            if not (bilgi.flag_bits & 0x800):
                # UTF-8 işareti yok: Türkçe Windows'ta yapılmış zip'ler cp857 kullanır
                try:
                    ad = ad.encode("cp437").decode("cp857")
                except (UnicodeEncodeError, UnicodeDecodeError):
                    pass
            ad = ad.replace("\\", "/")
            klasor = ad.endswith("/")
            g = Giris(ad, bilgi.file_size, klasor, bool(bilgi.flag_bits & 1), anahtar=bilgi)
            if klasor:
                klasorler.add(g.yol)
            self.girisler.append(g)
        self.desteklenmeyen_var = any(b.compress_type not in (0, 8, 12, 14) for b in self.z.infolist())
        self.aes_var = any(b.compress_type == 99 for b in self.z.infolist())

    def sifreli_mi(self):
        return any(g.sifreli for g in self.girisler)

    def cikar(self, giris):
        bilgi = giris.anahtar
        if bilgi.file_size > AZAMI_BOYUT:
            raise ArsivHatasi("Dosya çok büyük (%d MB)." % (bilgi.file_size // 1024 // 1024))
        hedef = self._hedef(giris)
        pw = self.sifre.encode("utf-8") if self.sifre else None
        try:
            with self.z.open(bilgi, pwd=pw) as kaynak, open(hedef, "wb") as f:
                yazilan = 0
                while True:
                    parca = kaynak.read(1 << 20)
                    if not parca:
                        break
                    yazilan += len(parca)
                    if yazilan > AZAMI_BOYUT:
                        raise ArsivHatasi("Dosya çok büyük.")
                    f.write(parca)
        except RuntimeError as e:
            # zipfile: "File ... is encrypted, password required" / "Bad password"
            if "password" in str(e).lower():
                raise ArsivSifreGerekli(yanlis=bool(self.sifre))
            raise ArsivHatasi(str(e))
        except NotImplementedError as e:
            raise ArsivHatasi("Bu sıkıştırma yöntemi desteklenmiyor: %s" % e)
        except zipfile.BadZipFile as e:
            if self.sifre and "crc" in str(e).lower():
                raise ArsivSifreGerekli(yanlis=True)
            raise ArsivHatasi("Dosya arşivden çıkarılamadı: %s" % e)
        return hedef

    def kapat(self):
        try:
            self.z.close()
        except Exception:
            pass
        super().kapat()


class YediZipArsiv(_Arsiv):
    """7-Zip ile: RAR4, RAR5, 7z ve zipfile'ın açamadığı zip'ler."""

    def __init__(self, yol, sifre=None):
        super().__init__(yol)
        self.exe = yedizip_yolu()
        if not self.exe:
            self.kapat()
            raise ArsivHatasi("RAR ve 7z dosyalarını açmak için gereken 7-Zip bileşeni bulunamadı.")
        self.sifre = sifre
        uz = os.path.splitext(yol)[1].lower()
        self.tur = {".rar": "RAR", ".7z": "7z"}.get(uz, (imza_turu(yol) or "arşiv").upper())
        cikti, hata, kod = self._calistir(["l", "-slt", "-sccUTF-8", self._sifre_secenegi(), "--", yol])
        # Windows'taki 7-Zip satırları \r\n ile bitirir; ayrıştırmadan önce tek biçime getir
        metin = cikti.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")
        try:
            self._sifre_hatasi_mi(metin + hata.decode("utf-8", "replace"))
        except ArsivSifreGerekli:
            self.kapat()
            raise
        if kod not in (0, 1) and "----------" not in metin:
            self.kapat()
            raise ArsivHatasi("Arşiv açılamadı: %s" % self._hata_ozeti(hata, cikti))
        # "----------" satırından sonra her kayıt boş satırla ayrılmış "Anahtar = Değer" grubu
        govde = metin.split("\n----------\n", 1)[-1] if "\n----------\n" in metin else ""
        for blok in re.split(r"\r?\n\r?\n", govde):
            alanlar = {}
            for satir in blok.splitlines():
                if " = " in satir:
                    k, v = satir.split(" = ", 1)
                    alanlar[k.strip()] = v
            if "Path" not in alanlar:
                continue
            klasor = alanlar.get("Folder") == "+" or "D" in alanlar.get("Attributes", "")[:1]
            try:
                boyut = int(alanlar.get("Size") or 0)
            except ValueError:
                boyut = 0
            self.girisler.append(Giris(alanlar["Path"], boyut, klasor, alanlar.get("Encrypted") == "+",
                                       anahtar=alanlar["Path"]))
        if not self.girisler:
            self.kapat()
            if kod == 0 and "\n----------\n" in metin:
                raise ArsivHatasi("Arşiv boş.")
            raise ArsivHatasi("Arşivin içeriği okunamadı: %s" % self._hata_ozeti(hata, cikti))

    def _sifre_secenegi(self):
        # Şifre verilmezse de -p geçilir; yoksa 7-Zip şifre sormak için bekler
        return "-p" + (self.sifre if self.sifre else "_")

    def _sifre_hatasi_mi(self, metin):
        m = metin.lower()
        if "wrong password" in m or "can not open encrypted archive" in m or "cannot open encrypted archive" in m:
            raise ArsivSifreGerekli(yanlis=bool(self.sifre))

    @staticmethod
    def _hata_ozeti(hata, cikti):
        satirlar = [s.strip() for s in (hata + b"\n" + cikti).decode("utf-8", "replace").splitlines()
                    if s.strip().startswith(("ERROR", "Error", "Can not", "Cannot", "Unexpected", "Is not"))]
        return "; ".join(satirlar[:3]) or "7-Zip hata verdi."

    def _calistir(self, argumanlar, stdout_dosya=None):
        bayrak = 0x08000000 if sys.platform == "win32" else 0   # CREATE_NO_WINDOW
        try:
            p = subprocess.run([self.exe] + argumanlar, stdin=subprocess.DEVNULL,
                               stdout=stdout_dosya if stdout_dosya else subprocess.PIPE,
                               stderr=subprocess.PIPE, creationflags=bayrak, timeout=600)
        except subprocess.TimeoutExpired:
            raise ArsivHatasi("7-Zip zaman aşımına uğradı.")
        except OSError as e:
            raise ArsivHatasi("7-Zip çalıştırılamadı: %s" % e)
        return (p.stdout or b""), (p.stderr or b""), p.returncode

    def sifreli_mi(self):
        return any(g.sifreli for g in self.girisler)

    def cikar(self, giris):
        if giris.boyut > AZAMI_BOYUT:
            raise ArsivHatasi("Dosya çok büyük (%d MB)." % (giris.boyut // 1024 // 1024))
        hedef = self._hedef(giris)
        with open(hedef, "wb") as f:
            _cikti, hata, kod = self._calistir(
                ["e", "-so", "-spd", "-sccUTF-8", self._sifre_secenegi(), "--", self.yol, giris.anahtar],
                stdout_dosya=f)
        self._sifre_hatasi_mi(hata.decode("utf-8", "replace"))
        if kod not in (0, 1):
            raise ArsivHatasi("Dosya arşivden çıkarılamadı: %s" % self._hata_ozeti(hata, b""))
        if giris.boyut and os.path.getsize(hedef) == 0:
            raise ArsivHatasi("Dosya arşivden çıkarılamadı (boş geldi).")
        return hedef


def ac(yol, sifre=None):
    """Arşivi açar. ArsivSifreGerekli ya da ArsivHatasi fırlatabilir."""
    if not os.path.isfile(yol):
        raise ArsivHatasi("Dosya bulunamadı: %s" % yol)
    tur = imza_turu(yol)
    if tur == "zip":
        try:
            a = ZipArsiv(yol, sifre=sifre)
            if not a.aes_var and not a.desteklenmeyen_var:
                return a
            a.kapat()
        except ArsivHatasi:
            if not yedizip_yolu():
                raise
        # AES şifreli, Deflate64 ya da zipfile'ın açamadığı zip: 7-Zip denesin
    return YediZipArsiv(yol, sifre=sifre)


def agac(girisler):
    """Düz giriş listesinden klasör ağacı: {ad: (Giris|None, alt_sozluk)}.
    Arşivde klasör kaydı olmasa bile ara klasörler oluşturulur."""
    kok = {}
    for g in girisler:
        parcalar = [p for p in g.yol.split("/") if p not in ("", ".", "..")]
        if not parcalar:
            continue
        dugum = kok
        for i, p in enumerate(parcalar):
            son = i == len(parcalar) - 1
            if p not in dugum:
                dugum[p] = [None, {}]
            if son:
                if g.klasor:
                    if dugum[p][0] is None:
                        dugum[p][0] = g
                else:
                    dugum[p][0] = g
            dugum = dugum[p][1]
    return kok
