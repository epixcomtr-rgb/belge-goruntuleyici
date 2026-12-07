# -*- coding: utf-8 -*-
"""Metin tanıma (OCR), internetsiz: programla birlikte gelen Tesseract 5 (Türkçe + İngilizce).

- Herhangi bir açık belgenin (taranmış PDF, TIFF, JPG… hatta kırpılmış alan) sayfaları
  görüntüye çevrilip Tesseract'a verilir; metin, kelime kutuları (TSV) ve istenirse
  aranabilir PDF sayfası alınır.
- Tanınan metin belgeye eklenir: taranmış sayfalarda da Ctrl+F ile arama ve vurgu çalışır.
- Sayfa görüntüleri ana iş parçacığında çizilir (PDFium iş parçacığı güvenli değil);
  yalnızca Tesseract arka planda çalışır.
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import threading

DILLER = [("tur+eng", "Türkçe + İngilizce"), ("tur", "Türkçe"), ("eng", "İngilizce")]
OCR_DPI = 300


class OcrHatasi(Exception):
    pass


def tesseract_yolu():
    adaylar = []
    if getattr(sys, "frozen", False):
        taban = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        adaylar += [os.path.join(taban, "tesseract", "tesseract.exe"),
                    os.path.join(os.path.dirname(sys.executable), "tesseract", "tesseract.exe")]
    adaylar.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tesseract", "tesseract.exe"))
    for a in adaylar:
        if os.path.isfile(a):
            return a
    y = shutil.which("tesseract")
    if y:
        return y
    for kok in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if kok and os.path.isfile(os.path.join(kok, "Tesseract-OCR", "tesseract.exe")):
            return os.path.join(kok, "Tesseract-OCR", "tesseract.exe")
    return None


def _tessdata(exe):
    d = os.path.join(os.path.dirname(exe), "tessdata")
    return d if os.path.isdir(d) and os.path.isfile(os.path.join(d, "configs", "tsv")) else None


def _bayrak():
    return 0x08000000 if sys.platform == "win32" else 0     # CREATE_NO_WINDOW


def mevcut_diller():
    exe = tesseract_yolu()
    if not exe:
        return []
    komut = [exe, "--list-langs"]
    td = _tessdata(exe)
    if td:
        komut += ["--tessdata-dir", td]
    try:
        p = subprocess.run(komut, capture_output=True, timeout=30, creationflags=_bayrak())
    except Exception:
        return []
    satirlar = (p.stdout + p.stderr).decode("utf-8", "replace").splitlines()
    return [s.strip() for s in satirlar[1:] if s.strip() and " " not in s.strip()]


def kullanilabilir_diller():
    var = set(mevcut_diller())
    return [(k, ad) for k, ad in DILLER if all(p in var for p in k.split("+"))]


# ---------------------------------------------------------------------------------- görüntü
def sayfa_goruntusu(belge, i):
    """OCR için sayfa görüntüsü (yaklaşık 300 dpi). Ana iş parçacığında çağrılmalı."""
    import goruntu_araclari as araclar
    olcek = araclar.dogal_olcek(belge, i)
    dpi = olcek * 72.0
    if dpi < 250 or dpi > 450:
        olcek = OCR_DPI / 72.0
    return belge.goruntu(i, olcek), olcek


def _kaydet_tesseract_icin(im, klasor):
    """Siyah-beyaz ise 1 bit PNG (PDF'e G4 gömülür), değilse JPEG (PDF'e olduğu gibi gömülür)."""
    from PIL import Image
    if im.mode == "1":
        yol = os.path.join(klasor, "sayfa.png")
        im.save(yol, dpi=im.info.get("dpi", (300, 300)))
        return yol
    if im.mode not in ("L", "RGB"):
        im = im.convert("RGB")
    if im.mode == "L" or (im.mode == "RGB" and _gri_mi(im)):
        im = im.convert("L")
        renkler = im.getcolors(2)
        if renkler and {r for _, r in renkler} <= {0, 255}:
            yol = os.path.join(klasor, "sayfa.png")
            im.convert("1", dither=Image.NONE).save(yol, dpi=im.info.get("dpi", (300, 300)))
            return yol
    yol = os.path.join(klasor, "sayfa.jpg")
    im.save(yol, "JPEG", quality=90, dpi=im.info.get("dpi", (300, 300)))
    return yol


def _gri_mi(im):
    kucuk = im.resize((64, 64))
    r, g, b = kucuk.split()
    from PIL import ImageChops
    return max(ImageChops.difference(r, g).getextrema()[1], ImageChops.difference(g, b).getextrema()[1]) < 12


# ---------------------------------------------------------------------------------- tanıma
class SayfaSonucu:
    def __init__(self, metin, kelimeler, olcek, pdf=None, guven=None):
        self.metin = metin              # satırlar \n ile
        self.kelimeler = kelimeler      # [(kelime, x0, y0, x1, y1, satır anahtarı)] OCR görüntüsü pikseli
        self.olcek = olcek              # OCR görüntüsünün punto başına pikseli
        self.pdf = pdf                  # aranabilir PDF sayfası (bayt) ya da None
        self.guven = guven              # ortalama güven (0-100)

    def arama_metni(self):
        """Arama için metin ve her karakterin kutusu (görüntü pikseli; boşluklar None)."""
        parcalar, kutular = [], []
        onceki_satir = None
        for kelime, x0, y0, x1, y1, satir in self.kelimeler:
            if parcalar:
                parcalar.append("\n" if satir != onceki_satir else " ")
                kutular.append(None)
            n = max(1, len(kelime))
            for k, c in enumerate(kelime):
                parcalar.append(c)
                kutular.append((x0 + (x1 - x0) * k / n, y0, x0 + (x1 - x0) * (k + 1) / n, y1))
            onceki_satir = satir
        return "".join(parcalar), kutular


def _tsv_coz(tsv):
    kelimeler, guvenler = [], []
    satirlar = tsv.splitlines()
    for satir in satirlar[1:]:
        p = satir.split("\t")
        if len(p) < 12 or p[0] != "5":
            continue
        metin = p[11].strip()
        if not metin:
            continue
        try:
            sol, ust, gen, yuk, guven = int(p[6]), int(p[7]), int(p[8]), int(p[9]), float(p[10])
        except ValueError:
            continue
        satir_anahtari = (p[2], p[3], p[4])        # blok, paragraf, satır
        kelimeler.append((metin, sol, ust, sol + gen, ust + yuk, satir_anahtari))
        if guven >= 0:
            guvenler.append(guven)
    return kelimeler, (sum(guvenler) / len(guvenler) if guvenler else None)


class Tanima:
    """Tek bir görüntüyü arka planda tanır. surec_baslat() -> bitti mi diye bitti'ye bakılır."""

    def __init__(self, im, olcek, dil="tur+eng", pdf=False):
        self.im, self.olcek, self.dil, self.pdf = im, olcek, dil, pdf
        self.sonuc = None
        self.hata = None
        self.bitti = False
        self._surec = None
        self._iptal = False
        exe = tesseract_yolu()
        if not exe:
            raise OcrHatasi("Metin tanıma bileşeni (Tesseract) bulunamadı.")
        self.exe = exe
        self.klasor = tempfile.mkdtemp(prefix="bg_ocr_")
        # Görüntü dosyası ana iş parçacığında yazılır (PIL nesnesi paylaşılmasın)
        self.girdi = _kaydet_tesseract_icin(im, self.klasor)

    def baslat(self):
        threading.Thread(target=self._calistir, daemon=True).start()
        return self

    def iptal(self):
        self._iptal = True
        if self._surec is not None:
            try:
                self._surec.terminate()
            except Exception:
                pass

    def _calistir(self):
        try:
            cikti = os.path.join(self.klasor, "cikti")
            komut = [self.exe, self.girdi, cikti, "-l", self.dil, "--psm", "3"]
            td = _tessdata(self.exe)
            if td:
                komut += ["--tessdata-dir", td]
            komut += ["-c", "preserve_interword_spaces=1", "txt", "tsv"] + (["pdf"] if self.pdf else [])
            ortam = dict(os.environ)
            ortam.setdefault("OMP_THREAD_LIMIT", "2")
            self._surec = subprocess.Popen(komut, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                           stderr=subprocess.PIPE, creationflags=_bayrak(), env=ortam)
            _out, err = self._surec.communicate(timeout=600)
            if self._iptal:
                raise OcrHatasi("İptal edildi.")
            if self._surec.returncode != 0:
                raise OcrHatasi("Tesseract hata verdi: %s" % err.decode("utf-8", "replace").strip()[-300:])
            with open(cikti + ".txt", encoding="utf-8", errors="replace") as f:
                metin = f.read().replace("\f", "").rstrip()
            with open(cikti + ".tsv", encoding="utf-8", errors="replace") as f:
                kelimeler, guven = _tsv_coz(f.read())
            pdf = None
            if self.pdf and os.path.isfile(cikti + ".pdf"):
                with open(cikti + ".pdf", "rb") as f:
                    pdf = f.read()
            self.sonuc = SayfaSonucu(metin, kelimeler, self.olcek, pdf, guven)
        except subprocess.TimeoutExpired:
            self.hata = "Tesseract zaman aşımına uğradı."
        except Exception as e:
            self.hata = str(e)
        finally:
            self.bitti = True
            shutil.rmtree(self.klasor, ignore_errors=True)


def esli_tani(im, olcek=OCR_DPI / 72.0, dil="tur+eng", pdf=False):
    """Bekleyerek tanır (komut satırı ve sınama için)."""
    t = Tanima(im, olcek, dil, pdf)
    t._calistir()
    if t.hata:
        raise OcrHatasi(t.hata)
    return t.sonuc


def pdfleri_birlestir(pdf_baytlari, hedef):
    import pypdfium2 as pdfium
    yeni = pdfium.PdfDocument.new()
    for b in pdf_baytlari:
        kaynak = pdfium.PdfDocument(b)
        yeni.import_pages(kaynak)
        kaynak.close()
    gecici = hedef + ".yaziliyor"
    with open(gecici, "wb") as f:
        yeni.save(f)
    yeni.close()
    os.replace(gecici, hedef)
    return hedef


def belgeye_isle(belge, i, sonuc):
    """Tanınan metni belgeye ekler: o sayfada arama ve vurgu çalışsın."""
    if not hasattr(belge, "_ocr"):
        belge._ocr = {}
    belge._ocr[i] = sonuc
    for onbellek in ("_metinler", "_ocr_onbellek"):
        if hasattr(belge, onbellek):
            getattr(belge, onbellek).pop(i, None)


# ---------------------------------------------------------------------------------- pencere
class OcrPenceresi:
    """Sayfa seçimi, dil, ilerleme; sonuç düzenlenebilir metin. Kopyala / .txt / aranabilir PDF."""

    def __init__(self, uyg, goruntu=None, baslik=None):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.ttk = tk, ttk
        self.uyg = uyg
        self.tek_goruntu = goruntu          # kırpılmış alan gibi tek görüntü (belgeye işlenmez)
        self.sonuclar = {}                  # sayfa -> SayfaSonucu
        self._sira = []
        self._tanima = None
        self._calisiyor = False
        belge = uyg.belge
        p = self.p = tk.Toplevel(uyg.kok)
        p.withdraw()
        p.title(baslik or "Metin tanıma (OCR) — %s" % belge.ad)
        p.transient(uyg.kok)
        p.geometry("%dx%d" % (int(760 * min(uyg.olcek, 1.3)), int(600 * min(uyg.olcek, 1.3))))
        g = ttk.Frame(p, padding=12)
        g.pack(fill="both", expand=True)
        ust = ttk.Frame(g)
        ust.pack(fill="x")
        self.secim = tk.StringVar(value="gecerli")
        n = belge.sayfa_sayisi()
        if goruntu is None:
            ttk.Label(ust, text="Sayfalar:").pack(side="left")
            ttk.Radiobutton(ust, text="Geçerli (%d)" % (uyg.gecerli_sayfa() + 1), value="gecerli",
                            variable=self.secim).pack(side="left", padx=(6, 0))
            ttk.Radiobutton(ust, text="Tümü (%d)" % n, value="tumu", variable=self.secim).pack(side="left", padx=(6, 0))
            ttk.Radiobutton(ust, text="Aralık:", value="aralik", variable=self.secim).pack(side="left", padx=(6, 0))
            self.aralik = tk.StringVar()
            e = ttk.Entry(ust, textvariable=self.aralik, width=10)
            e.pack(side="left", padx=(2, 0))
            e.bind("<KeyRelease>", lambda ev: self.secim.set("aralik"))
        diller = kullanilabilir_diller() or [("tur+eng", "Türkçe + İngilizce")]
        self.dil_adlari = {ad: k for k, ad in diller}
        self.dil = tk.StringVar(value=diller[0][1])
        ttk.Combobox(ust, textvariable=self.dil, values=[ad for _k, ad in diller], state="readonly",
                     width=20).pack(side="right")
        ttk.Label(ust, text="Dil:").pack(side="right", padx=(10, 4))
        satir = ttk.Frame(g)
        satir.pack(fill="x", pady=(10, 0))
        self.tani_d = ttk.Button(satir, text="Metni tanı", command=self.baslat)
        self.tani_d.pack(side="left")
        self.iptal_d = ttk.Button(satir, text="İptal", command=self.iptal)
        self.iptal_d.pack(side="left", padx=(6, 0))
        self.iptal_d.state(["disabled"])
        self.cubuk = ttk.Progressbar(satir, maximum=1000)
        self.cubuk.pack(side="left", fill="x", expand=True, padx=(12, 0))
        self.bilgi = ttk.Label(g, text="İnternet gerekmez; tanıma bu bilgisayarda yapılır.", foreground="#666")
        self.bilgi.pack(anchor="w", pady=(6, 6))
        govde = ttk.Frame(g)
        govde.pack(fill="both", expand=True)
        self.metin = tk.Text(govde, wrap="word", undo=True, font=("Segoe UI", 10), padx=8, pady=6)
        kay = ttk.Scrollbar(govde, orient="vertical", command=self.metin.yview)
        self.metin.configure(yscrollcommand=kay.set)
        self.metin.pack(side="left", fill="both", expand=True)
        kay.pack(side="right", fill="y")
        self.metin.tag_configure("baslik", foreground="#0f766e", font=("Segoe UI", 9, "bold"))
        alt = ttk.Frame(g)
        alt.pack(fill="x", pady=(10, 0))
        ttk.Button(alt, text="Panoya kopyala", command=self.kopyala).pack(side="left")
        ttk.Button(alt, text="Metin olarak kaydet…", command=self.txt_kaydet).pack(side="left", padx=6)
        self.pdf_d = ttk.Button(alt, text="Aranabilir PDF kaydet…", command=self.pdf_kaydet)
        self.pdf_d.pack(side="left")
        if goruntu is not None:
            self.pdf_d.state(["disabled"])
        ttk.Button(alt, text="Kapat", command=self.kapat).pack(side="right")
        p.protocol("WM_DELETE_WINDOW", self.kapat)
        p.bind("<Escape>", lambda ev: self.kapat())
        p.update_idletasks()
        x = uyg.kok.winfo_rootx() + (uyg.kok.winfo_width() - p.winfo_reqwidth()) // 2
        y = uyg.kok.winfo_rooty() + (uyg.kok.winfo_height() - p.winfo_reqheight()) // 4
        p.geometry("+%d+%d" % (max(0, x), max(0, y)))
        p.deiconify()
        if not tesseract_yolu():
            self.bilgi.configure(text="Metin tanıma bileşeni (Tesseract) bulunamadı.", foreground="#b00020")
            self.tani_d.state(["disabled"])
        elif goruntu is not None:
            self.p.after(100, self.baslat)       # kırpılmış alan: hemen tanı

    # -------------------------------------------------------------- işlem
    def _sayfalar(self):
        n = self.uyg.belge.sayfa_sayisi()
        if self.tek_goruntu is not None:
            return [0]
        s = self.secim.get()
        if s == "tumu":
            return list(range(n))
        if s == "aralik":
            import baski
            return baski.sayfa_araligi_coz(self.aralik.get(), n)
        return [self.uyg.gecerli_sayfa()]

    def baslat(self):
        if self._calisiyor:
            return
        try:
            self._sira = self._sayfalar()
        except ValueError as e:
            self.bilgi.configure(text=str(e), foreground="#b00020")
            return
        self._toplam = len(self._sira)
        self._yapilan = 0
        self._calisiyor = True
        self.sonuclar = {}
        self.metin.delete("1.0", "end")
        self.tani_d.state(["disabled"])
        self.iptal_d.state(["!disabled"])
        self._sonraki()

    def _sonraki(self):
        if not self._calisiyor:
            return
        if not self._sira:
            return self._bitti()
        i = self._sira.pop(0)
        self.bilgi.configure(text="Sayfa %d tanınıyor… (%d / %d)" % (i + 1, self._yapilan + 1, self._toplam),
                             foreground="#666")
        self.p.update_idletasks()
        try:
            if self.tek_goruntu is not None:
                im, olcek = self.tek_goruntu, OCR_DPI / 72.0
            else:
                im, olcek = sayfa_goruntusu(self.uyg.belge, i)
            pdf = self.tek_goruntu is None
            self._tanima = Tanima(im, olcek, self.dil_adlari.get(self.dil.get(), "tur+eng"), pdf=pdf).baslat()
        except Exception as e:
            self.bilgi.configure(text=str(e), foreground="#b00020")
            return self._bitti(hata=True)
        self._izle(i)

    def _izle(self, i):
        t = self._tanima
        if not t.bitti:
            self.p.after(150, lambda: self._izle(i))
            return
        if t.hata:
            self.bilgi.configure(text="Sayfa %d: %s" % (i + 1, t.hata), foreground="#b00020")
            return self._bitti(hata=True)
        self.sonuclar[i] = t.sonuc
        if self.tek_goruntu is None:
            belgeye_isle(self.uyg.belge, i, t.sonuc)
        if self._toplam > 1:
            self.metin.insert("end", "— Sayfa %d —\n" % (i + 1), "baslik")
        self.metin.insert("end", (t.sonuc.metin or "(bu sayfada metin bulunamadı)") + "\n\n")
        self._yapilan += 1
        self.cubuk["value"] = int(1000 * self._yapilan / max(1, self._toplam))
        self.p.after(10, self._sonraki)

    def _bitti(self, hata=False):
        self._calisiyor = False
        self.tani_d.state(["!disabled"])
        self.iptal_d.state(["disabled"])
        if hata:
            return
        guvenler = [s.guven for s in self.sonuclar.values() if s.guven is not None]
        kelime = sum(len(s.kelimeler) for s in self.sonuclar.values())
        metin = "%d sayfa tanındı, %d kelime%s." % (len(self.sonuclar), kelime,
                                                   (", ortalama güven %%%d" % round(sum(guvenler) / len(guvenler))) if guvenler else "")
        if self.tek_goruntu is None and kelime:
            metin += " Artık bu sayfalarda Ctrl+F ile arayabilirsiniz."
            self.uyg.durum.configure(text="Metin tanındı: %d sayfa. Ctrl+F ile arayabilirsiniz." % len(self.sonuclar))
            self.uyg._vurgulari_ciz() if getattr(self.uyg, "_arama", None) else None
        self.bilgi.configure(text=metin, foreground="#0f766e")

    def iptal(self):
        self._calisiyor = False
        if self._tanima is not None:
            self._tanima.iptal()
        self.bilgi.configure(text="İptal edildi.", foreground="#b00020")
        self.tani_d.state(["!disabled"])
        self.iptal_d.state(["disabled"])

    # -------------------------------------------------------------- çıktı
    def _tum_metin(self):
        return self.metin.get("1.0", "end").strip() + "\n"

    def kopyala(self):
        self.p.clipboard_clear()
        self.p.clipboard_append(self._tum_metin())
        self.bilgi.configure(text="Metin panoya kopyalandı.", foreground="#0f766e")

    def txt_kaydet(self):
        from tkinter import filedialog
        hedef = filedialog.asksaveasfilename(parent=self.p, title="Metin olarak kaydet", defaultextension=".txt",
                                             initialdir=self.uyg._son_klasor,
                                             initialfile=os.path.splitext(self.uyg.belge.ad)[0] + "-metin.txt",
                                             filetypes=[("Metin", "*.txt")])
        if hedef:
            with open(hedef, "w", encoding="utf-8-sig") as f:      # BOM: Not Defteri Türkçeyi doğru açsın
                f.write(self._tum_metin())
            self.bilgi.configure(text="Kaydedildi: %s" % hedef, foreground="#0f766e")

    def pdf_kaydet(self):
        from tkinter import filedialog, messagebox
        pdfler = [self.sonuclar[i].pdf for i in sorted(self.sonuclar) if self.sonuclar[i].pdf]
        if not pdfler:
            messagebox.showinfo("OCR", "Önce “Metni tanı” ile sayfaları tanıyın.", parent=self.p)
            return
        hedef = filedialog.asksaveasfilename(parent=self.p, title="Aranabilir PDF kaydet", defaultextension=".pdf",
                                             initialdir=self.uyg._son_klasor,
                                             initialfile=os.path.splitext(self.uyg.belge.ad)[0] + "-aranabilir.pdf",
                                             filetypes=[("PDF", "*.pdf")])
        if not hedef:
            return
        try:
            pdfleri_birlestir(pdfler, hedef)
            self.bilgi.configure(text="Aranabilir PDF kaydedildi (%d sayfa): %s" % (len(pdfler), hedef),
                                 foreground="#0f766e")
        except Exception as e:
            messagebox.showerror("OCR", "PDF kaydedilemedi.\n\n%s" % e, parent=self.p)

    def kapat(self):
        if self._calisiyor:
            self.iptal()
        self.p.destroy()


def metin_tanima_cli(argv):
    """--ocr <dosya> [--dil tur+eng] [--cikti metin.txt] [--pdf aranabilir.pdf] [--sayfa 1-3]"""
    import belgeler
    import baski

    def secenek(ad, varsayilan=None):
        if ad in argv:
            k = argv.index(ad)
            return argv[k + 1] if k + 1 < len(argv) else varsayilan
        return varsayilan
    dosya = argv[0]
    dil = secenek("--dil", "tur+eng")
    b = belgeler.ac(dosya)
    try:
        sayfalar = baski.sayfa_araligi_coz(secenek("--sayfa", ""), b.sayfa_sayisi()) if secenek("--sayfa") \
            else list(range(b.sayfa_sayisi()))
        metinler, pdfler = [], []
        for i in sayfalar:
            im, olcek = sayfa_goruntusu(b, i)
            s = esli_tani(im, olcek, dil, pdf=bool(secenek("--pdf")))
            metinler.append(s.metin)
            if s.pdf:
                pdfler.append(s.pdf)
        metin = "\n\n".join(metinler) + "\n"
        cikti = secenek("--cikti", os.path.splitext(dosya)[0] + "-metin.txt")
        with open(cikti, "w", encoding="utf-8-sig") as f:
            f.write(metin)
        if secenek("--pdf") and pdfler:
            pdfleri_birlestir(pdfler, secenek("--pdf"))
        belgeler._yaz("OCR: %d sayfa -> %s" % (len(sayfalar), cikti))
        return 0
    finally:
        b.kapat()
