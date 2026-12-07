# -*- coding: utf-8 -*-
"""Arşivi (ZIP, RAR, 7z) klasöre çıkarma: tüm dosyalar ya da seçilenler, MP4 dahil her tür.

Güvenlik: arşivdeki yol ne olursa olsun ("../../", "C:\\", "/etc", CON.txt…) dosyalar yalnızca
seçilen hedef klasörün içine yazılır. Yol parçaları temizlenir, son yol hedefin içinde mi diye
ayrıca denetlenir.
- ZIP: Python zipfile ile dosya dosya akıtılır.
- RAR / 7z / AES zip: 7-Zip tek geçişte hedefin içindeki geçici bir klasöre çıkarır (katı
  arşivlerde dosya dosya çıkarmak çok yavaş olur), dosyalar oradan yerlerine taşınır.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading

import arsiv

WIN_AYRILMIS = {"CON", "PRN", "AUX", "NUL"} | {"COM%d" % i for i in range(1, 10)} | {"LPT%d" % i for i in range(1, 10)}
CAKISMA = ("yeniden_adlandir", "uzerine_yaz", "atla")


class Iptal(Exception):
    pass


def guvenli_parcalar(yol):
    """Arşivdeki yolu güvenli klasör/dosya adlarına böler. Boş liste: yazılacak bir şey yok."""
    yol = yol.replace("\\", "/")
    yol = re.sub(r"^[A-Za-z]:", "", yol)            # sürücü harfi
    parcalar = []
    for p in yol.split("/"):
        p = p.strip()
        if p in ("", ".", ".."):
            continue
        p = re.sub(r'[<>:"|?*\x00-\x1f]', "_", p).rstrip(" .")
        if not p:
            p = "_"
        if p.split(".")[0].upper() in WIN_AYRILMIS:
            p = "_" + p
        parcalar.append(p[:200])
    return parcalar


def icinde_mi(kok, yol):
    kok = os.path.normcase(os.path.abspath(kok))
    yol = os.path.normcase(os.path.abspath(yol))
    try:
        return os.path.commonpath([kok, yol]) == kok
    except ValueError:      # farklı sürücüler
        return False


def benzersiz(yol):
    if not os.path.exists(yol):
        return yol
    taban, uz = os.path.splitext(yol)
    n = 2
    while os.path.exists("%s (%d)%s" % (taban, n, uz)):
        n += 1
    return "%s (%d)%s" % (taban, n, uz)


class CikarmaIsi:
    """Arka planda çalışır; arayüz self.durum'u okuyarak ilerlemeyi gösterir.
    gruplar: [(arşiv nesnesi, girişler listesi ya da None = hepsi, hedefte ön ek klasör ya da "")]"""

    def __init__(self, gruplar, hedef, yapiyi_koru=True, cakisma="yeniden_adlandir"):
        self.gruplar = gruplar
        self.hedef = os.path.abspath(hedef)
        self.yapi = yapiyi_koru
        self.cakisma = cakisma if cakisma in CAKISMA else "yeniden_adlandir"
        self.durum = {"oran": 0.0, "metin": "", "bitti": False, "hata": None, "yazilan": 0, "atlanan": 0,
                      "bayt": 0, "sifre_hatasi": False}
        self._iptal = threading.Event()
        self._surec = None
        self.toplam_bayt = max(1, sum(self._grup_boyutu(a, g) for a, g, _ in gruplar))
        self._tamamlanan_bayt = 0

    @staticmethod
    def _grup_girisleri(a, girisler):
        return [g for g in (a.girisler if girisler is None else girisler) if not g.klasor]

    def _grup_boyutu(self, a, girisler):
        return sum(g.boyut for g in self._grup_girisleri(a, girisler))

    def iptal(self):
        self._iptal.set()
        if self._surec is not None:
            try:
                self._surec.terminate()
            except Exception:
                pass

    def baslat(self):
        t = threading.Thread(target=self._calistir, daemon=True)
        t.start()
        return t

    def _calistir(self):
        try:
            os.makedirs(self.hedef, exist_ok=True)
            for a, girisler, onek in self.gruplar:
                if self._iptal.is_set():
                    raise Iptal()
                if isinstance(a, arsiv.ZipArsiv):
                    self._zip_cikar(a, girisler, onek)
                else:
                    self._yedizip_cikar(a, girisler, onek)
            self.durum["oran"] = 1.0
        except Iptal:
            self.durum["hata"] = "İptal edildi."
        except arsiv.ArsivSifreGerekli as e:
            self.durum["hata"] = str(e)
            self.durum["sifre_hatasi"] = True
        except Exception as e:
            self.durum["hata"] = str(e)
        finally:
            self.durum["bitti"] = True

    # -------------------------------------------------------------- hedef yolu
    def _hedef_yolu(self, onek, arsiv_yolu):
        parcalar = guvenli_parcalar(arsiv_yolu)
        if not parcalar:
            return None
        if not self.yapi:
            parcalar = parcalar[-1:]
        kok = os.path.join(self.hedef, *guvenli_parcalar(onek)) if onek else self.hedef
        yol = os.path.join(kok, *parcalar)
        if not icinde_mi(self.hedef, yol):
            return None
        return yol

    def _cakisma_coz(self, yol):
        """Dönüş: yazılacak yol ya da None (atla)."""
        if not os.path.exists(yol):
            return yol
        if os.path.isdir(yol):
            return benzersiz(yol)
        if self.cakisma == "atla":
            return None
        if self.cakisma == "uzerine_yaz":
            return yol
        return benzersiz(yol)

    def _ilerle(self, metin, bayt=0):
        self._tamamlanan_bayt += bayt
        self.durum["bayt"] = self._tamamlanan_bayt
        self.durum["oran"] = min(0.999, self._tamamlanan_bayt / float(self.toplam_bayt))
        self.durum["metin"] = metin

    # -------------------------------------------------------------- ZIP
    def _zip_cikar(self, a, girisler, onek):
        liste = a.girisler if girisler is None else girisler
        pw = a.sifre.encode("utf-8") if a.sifre else None
        for g in liste:
            if self._iptal.is_set():
                raise Iptal()
            yol = self._hedef_yolu(onek, g.yol)
            if yol is None:
                self.durum["atlanan"] += 1
                continue
            if g.klasor:
                if self.yapi:
                    os.makedirs(yol, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(yol), exist_ok=True)
            yol = self._cakisma_coz(yol)
            if yol is None:
                self.durum["atlanan"] += 1
                self._ilerle(g.ad, g.boyut)
                continue
            gecici = yol + ".bg_cikariliyor"
            try:
                with a.z.open(g.anahtar, pwd=pw) as kaynak, open(gecici, "wb") as f:
                    while True:
                        if self._iptal.is_set():
                            raise Iptal()
                        parca = kaynak.read(1 << 20)
                        if not parca:
                            break
                        f.write(parca)
                        self._ilerle(g.ad, len(parca))
                os.replace(gecici, yol)
            except RuntimeError as e:
                self._sil(gecici)
                if "password" in str(e).lower():
                    raise arsiv.ArsivSifreGerekli(yanlis=bool(a.sifre))
                raise
            except BaseException:
                self._sil(gecici)
                raise
            self.durum["yazilan"] += 1

    @staticmethod
    def _sil(yol):
        try:
            os.remove(yol)
        except OSError:
            pass

    # -------------------------------------------------------------- RAR / 7z
    def _yedizip_cikar(self, a, girisler, onek):
        exe = arsiv.yedizip_yolu()
        if not exe:
            raise arsiv.ArsivHatasi("RAR ve 7z için gereken 7-Zip bileşeni bulunamadı.")
        gecici = tempfile.mkdtemp(prefix=".bg_cikar_", dir=self.hedef)
        liste_dosyasi = None
        try:
            komut = [exe, "x", a.yol, "-o" + gecici, "-y", "-sccUTF-8", "-scsUTF-8", "-spd",
                     "-bso0", "-bsp1", "-bse2", a._sifre_secenegi()]
            if girisler is not None:
                fd, liste_dosyasi = tempfile.mkstemp(suffix=".txt")
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    for g in girisler:
                        if not g.klasor:
                            f.write(g.anahtar + "\n")
                komut.insert(3, "@" + liste_dosyasi)
            bayrak = 0x08000000 if sys.platform == "win32" else 0
            boyut = self._grup_boyutu(a, girisler)
            self._surec = subprocess.Popen(komut, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                           stderr=subprocess.PIPE, creationflags=bayrak)
            hata_parcalari = []
            okuyucu = threading.Thread(target=lambda: hata_parcalari.append(self._surec.stderr.read()), daemon=True)
            okuyucu.start()
            onceki = 0
            tampon = b""
            while True:
                parca = self._surec.stdout.read(64)
                if not parca:
                    break
                tampon = (tampon + parca)[-200:]
                yuzdeler = re.findall(rb"(\d{1,3})%", tampon)
                if yuzdeler:
                    yuzde = min(100, int(yuzdeler[-1]))
                    simdi = boyut * yuzde // 100
                    if simdi > onceki:
                        self._ilerle(a.ad, simdi - onceki)
                        onceki = simdi
            kod = self._surec.wait()
            okuyucu.join(5)
            self._surec = None
            if self._iptal.is_set():
                raise Iptal()
            hata = b"".join(p for p in hata_parcalari if p).decode("utf-8", "replace")
            if "wrong password" in hata.lower() or "can not open encrypted" in hata.lower():
                raise arsiv.ArsivSifreGerekli(yanlis=bool(a.sifre))
            if kod not in (0, 1):
                satir = [s.strip() for s in hata.splitlines() if s.strip()]
                raise arsiv.ArsivHatasi("7-Zip çıkaramadı: %s" % ("; ".join(satir[:3]) or "hata kodu %d" % kod))
            self._ilerle(a.ad, max(0, boyut - onceki))
            self._yerlestir(gecici, onek)
        finally:
            if liste_dosyasi:
                self._sil(liste_dosyasi)
            shutil.rmtree(gecici, ignore_errors=True)

    def _yerlestir(self, gecici, onek):
        """Geçici klasördeki dosyaları seçeneklere göre hedefe taşır."""
        for kok, klasorler, dosyalar in os.walk(gecici):
            klasorler.sort()
            goreli = os.path.relpath(kok, gecici)
            goreli = "" if goreli == "." else goreli
            if self.yapi and goreli:
                yol = self._hedef_yolu(onek, goreli)
                if yol:
                    os.makedirs(yol, exist_ok=True)
            for ad in sorted(dosyalar):
                if self._iptal.is_set():
                    raise Iptal()
                hedef = self._hedef_yolu(onek, os.path.join(goreli, ad))
                if hedef is None:
                    self.durum["atlanan"] += 1
                    continue
                os.makedirs(os.path.dirname(hedef), exist_ok=True)
                hedef = self._cakisma_coz(hedef)
                if hedef is None:
                    self.durum["atlanan"] += 1
                    continue
                kaynak = os.path.join(kok, ad)
                try:
                    os.replace(kaynak, hedef)
                except OSError:
                    shutil.move(kaynak, hedef)
                self.durum["yazilan"] += 1


def klasoru_ac(yol):
    try:
        if sys.platform == "win32":
            os.startfile(yol)
        else:
            subprocess.Popen(["xdg-open", yol], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


# ---------------------------------------------------------------------------------- pencere
class CikarmaPenceresi:
    def __init__(self, uyg, kok_arsiv, secili_gruplar, secili_ozet):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.ttk = tk, ttk
        self.uyg = uyg
        self.kok_arsiv = kok_arsiv
        self.secili = secili_gruplar          # [(arşiv, girişler, önek)] ya da boş
        self.is_ = None
        self.sonuc = None
        p = self.p = tk.Toplevel(uyg.kok)
        p.withdraw()
        p.title("Klasöre çıkar — %s" % kok_arsiv.ad)
        p.transient(uyg.kok)
        p.resizable(False, False)
        g = ttk.Frame(p, padding=14)
        g.pack(fill="both", expand=True)
        dosya = [x for x in kok_arsiv.girisler if not x.klasor]
        ttk.Label(g, text=kok_arsiv.ad, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Label(g, text="%d dosya · %s" % (len(dosya), uyg._boyut_metni(sum(x.boyut for x in dosya))),
                  foreground="#666").grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 10))

        ttk.Label(g, text="Ne çıkarılsın:").grid(row=2, column=0, sticky="nw")
        self.kapsam = tk.StringVar(value="secili" if secili_gruplar else "tumu")
        ttk.Radiobutton(g, text="Tüm dosyalar (%d)" % len(dosya), value="tumu", variable=self.kapsam,
                        command=self._guncelle).grid(row=2, column=1, columnspan=2, sticky="w")
        r = ttk.Radiobutton(g, text="Seçilenler (%s)" % secili_ozet if secili_gruplar else "Seçilenler (listede seçim yok)",
                            value="secili", variable=self.kapsam, command=self._guncelle)
        r.grid(row=3, column=1, columnspan=2, sticky="w")
        if not secili_gruplar:
            r.state(["disabled"])

        ttk.Label(g, text="Hedef klasör:").grid(row=4, column=0, sticky="w", pady=(12, 0))
        # Varsayılan: arşivin bulunduğu klasör
        self.hedef = tk.StringVar(value=uyg._son_klasor or os.path.dirname(os.path.abspath(kok_arsiv.yol)))
        e = ttk.Entry(g, textvariable=self.hedef, width=52)
        e.grid(row=4, column=1, sticky="we", pady=(12, 0))
        e.bind("<KeyRelease>", lambda ev: self._guncelle())
        ttk.Button(g, text="Gözat…", command=self._gozat).grid(row=4, column=2, padx=(6, 0), pady=(12, 0))

        self.yeni = tk.BooleanVar(value=True)
        self.yeni_ad = tk.StringVar(value=os.path.splitext(kok_arsiv.ad)[0])
        satir = ttk.Frame(g)
        satir.grid(row=5, column=1, columnspan=2, sticky="we", pady=(6, 0))
        ttk.Checkbutton(satir, text="Yeni klasör oluştur:", variable=self.yeni, command=self._guncelle).pack(side="left")
        e2 = ttk.Entry(satir, textvariable=self.yeni_ad, width=30)
        e2.pack(side="left", padx=(4, 0), fill="x", expand=True)
        e2.bind("<KeyRelease>", lambda ev: self._guncelle())
        self.sonuc_yolu = ttk.Label(g, text="", foreground="#0f766e", wraplength=520)
        self.sonuc_yolu.grid(row=6, column=1, columnspan=2, sticky="w", pady=(4, 0))

        self.yapi = tk.BooleanVar(value=True)
        ttk.Checkbutton(g, text="Arşivdeki klasör yapısını koru (kapalıysa bütün dosyalar tek klasöre)",
                        variable=self.yapi).grid(row=7, column=1, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Label(g, text="Aynı adlı dosya varsa:").grid(row=8, column=0, sticky="w", pady=(10, 0))
        self.cakisma = tk.StringVar(value="yeniden_adlandir")
        satir = ttk.Frame(g)
        satir.grid(row=8, column=1, columnspan=2, sticky="w", pady=(10, 0))
        for deger, metin in (("yeniden_adlandir", "Yeniden adlandır (dosya (2).pdf)"), ("uzerine_yaz", "Üzerine yaz"),
                             ("atla", "Atla")):
            ttk.Radiobutton(satir, text=metin, value=deger, variable=self.cakisma).pack(side="left", padx=(0, 10))
        self.ac = tk.BooleanVar(value=True)
        ttk.Checkbutton(g, text="Bitince klasörü aç", variable=self.ac).grid(row=9, column=1, columnspan=2, sticky="w",
                                                                           pady=(10, 0))
        self.cubuk = ttk.Progressbar(g, maximum=1000, length=520)
        self.cubuk.grid(row=10, column=0, columnspan=3, sticky="we", pady=(14, 0))
        self.bilgi = ttk.Label(g, text="", foreground="#666", wraplength=560)
        self.bilgi.grid(row=11, column=0, columnspan=3, sticky="w", pady=(4, 0))
        alt = ttk.Frame(g)
        alt.grid(row=12, column=0, columnspan=3, sticky="e", pady=(12, 0))
        self.vazgec = ttk.Button(alt, text="Vazgeç", command=self._vazgec)
        self.vazgec.pack(side="left")
        self.cikar_d = ttk.Button(alt, text="Çıkar", command=self.baslat)
        self.cikar_d.pack(side="left", padx=(6, 0))
        g.columnconfigure(1, weight=1)
        p.bind("<Escape>", lambda ev: self._vazgec())
        p.bind("<Return>", lambda ev: self.baslat())
        p.protocol("WM_DELETE_WINDOW", self._vazgec)
        self._guncelle()
        p.update_idletasks()
        x = uyg.kok.winfo_rootx() + (uyg.kok.winfo_width() - p.winfo_reqwidth()) // 2
        y = uyg.kok.winfo_rooty() + (uyg.kok.winfo_height() - p.winfo_reqheight()) // 3
        p.geometry("+%d+%d" % (max(0, x), max(0, y)))
        p.deiconify()
        p.grab_set()

    def hedef_klasor(self):
        kok = self.hedef.get().strip()
        if self.yeni.get():
            ad = " ".join(guvenli_parcalar(self.yeni_ad.get().strip())) or "Arşiv"
            return os.path.join(kok, ad)
        return kok

    def _gruplar(self):
        if self.kapsam.get() == "secili" and self.secili:
            return self.secili
        return [(self.kok_arsiv, None, "")]

    def _guncelle(self):
        hedef = self.hedef_klasor()
        metin = "Çıkarılacak yer: %s" % hedef
        if self.yeni.get() and os.path.isdir(hedef):
            metin += "  (klasör zaten var; içine çıkarılır)"
        self.sonuc_yolu.configure(text=metin)

    def _gozat(self):
        from tkinter import filedialog
        y = filedialog.askdirectory(parent=self.p, title="Hedef klasörü seçin", initialdir=self.hedef.get() or None,
                                    mustexist=False)
        if y:
            self.hedef.set(os.path.normpath(y))
            self._guncelle()

    def baslat(self):
        from tkinter import messagebox
        if self.is_ is not None:
            return
        kok = self.hedef.get().strip()
        if not kok:
            messagebox.showwarning("Klasöre çıkar", "Hedef klasörü seçin.", parent=self.p)
            return
        hedef = self.hedef_klasor()
        gruplar = self._gruplar()
        # Şifreli girişler var, şifre bilinmiyorsa önce sor
        for a, girisler, _o in gruplar:
            if a.sifre is None and any(g.sifreli for g in (a.girisler if girisler is None else girisler)):
                s = self.uyg._sifre_sor("“%s” şifreli. Arşivin şifresini yazın:" % a.ad, False)
                if s is None:
                    return
                a.sifre = s
        try:
            os.makedirs(hedef, exist_ok=True)
        except OSError as e:
            messagebox.showerror("Klasöre çıkar", "Klasör oluşturulamadı.\n\n%s" % e, parent=self.p)
            return
        is_ = CikarmaIsi(gruplar, hedef, self.yapi.get(), self.cakisma.get())
        try:
            bos = shutil.disk_usage(hedef).free
            if bos < is_.toplam_bayt:
                if not messagebox.askyesno("Klasöre çıkar", "Diskte %s boş yer var, çıkarılacak dosyalar %s.\n\nYine de devam edilsin mi?"
                                           % (self.uyg._boyut_metni(bos), self.uyg._boyut_metni(is_.toplam_bayt)),
                                           icon="warning", parent=self.p):
                    return
        except OSError:
            pass
        self.is_ = is_
        self.cikar_d.state(["disabled"])
        self.vazgec.configure(text="İptal")
        self.bilgi.configure(text="Çıkarılıyor…", foreground="#666")
        is_.baslat()
        self._izle()

    def _izle(self):
        d = self.is_.durum
        self.cubuk["value"] = int(d["oran"] * 1000)
        self.bilgi.configure(text="%s  ·  %s / %s" % (d["metin"] or "Hazırlanıyor…", self.uyg._boyut_metni(d["bayt"]),
                                                      self.uyg._boyut_metni(self.is_.toplam_bayt)))
        if not d["bitti"]:
            self.p.after(120, self._izle)
            return
        self._bitti()

    def _bitti(self):
        from tkinter import messagebox
        d = self.is_.durum
        hedef = self.is_.hedef
        if d["hata"]:
            sifre = d["sifre_hatasi"]
            self.is_ = None
            self.cikar_d.state(["!disabled"])
            self.vazgec.configure(text="Kapat")
            self.cubuk["value"] = 0
            self.bilgi.configure(text=d["hata"], foreground="#b00020")
            if sifre:
                for a, _g, _o in self._gruplar():
                    a.sifre = None      # bir dahaki denemede yeniden sorulsun
            return
        self.cubuk["value"] = 1000
        ozet = "%d dosya çıkarıldı%s → %s" % (d["yazilan"], (", %d dosya atlandı" % d["atlanan"]) if d["atlanan"] else "", hedef)
        self.sonuc = (d["yazilan"], d["atlanan"], hedef)
        self.uyg.durum.configure(text=ozet)
        self.uyg._son_klasor = os.path.dirname(hedef) if self.yeni.get() else hedef
        if self.ac.get():
            klasoru_ac(hedef)
        self.p.grab_release()
        self.p.destroy()
        if not self.ac.get():
            messagebox.showinfo("Klasöre çıkar", ozet, parent=self.uyg.kok)

    def _vazgec(self):
        if self.is_ is not None and not self.is_.durum["bitti"]:
            self.is_.iptal()
            self.bilgi.configure(text="İptal ediliyor…")
            return
        try:
            self.p.grab_release()
        except Exception:
            pass
        self.p.destroy()
