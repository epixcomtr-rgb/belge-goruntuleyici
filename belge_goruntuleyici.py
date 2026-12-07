# -*- coding: utf-8 -*-
"""Belge Görüntüleyici - PDF, UYAP UDF, TIFF ve resimler için çevrimdışı,
kurulum gerektirmeyen görüntüleyici.

Kullanım:
  BelgeGoruntuleyici.exe [dosya]
  BelgeGoruntuleyici.exe --check <klasör> [--sifre X]   -> kontrol_raporu.txt
  BelgeGoruntuleyici.exe --pdf <giriş> [çıkış]
  BelgeGoruntuleyici.exe --selftest <dosyalar...>       -> selftest_raporu.txt
"""
import os
import sys
import tempfile
import time
import traceback

import belgeler

PROGRAM = "Belge Görüntüleyici"
BOSLUK = 14           # sayfalar arası boşluk (piksel)
ZOOM_ADIMLARI = [0.10, 0.25, 0.33, 0.50, 0.67, 0.75, 0.90, 1.00, 1.10, 1.25, 1.50,
                 1.75, 2.00, 2.50, 3.00, 4.00, 5.00, 6.00, 8.00]
ZEMIN = "#5b6270"


def kaynak_yolu(ad):
    taban = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(taban, ad)


def dpi_farkindaligi():
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


class Uygulama:
    def __init__(self, kok):
        import tkinter as tk
        from tkinter import ttk
        self.tk = tk
        self.ttk = ttk
        self.kok = kok
        self.belge = None
        self.zoom = 1.0
        self.sigdirma = "genislik"      # "genislik", "sayfa" ya da None
        self.donus = 0                  # 0, 90, 180, 270
        self.yerlesim = []              # her sayfa için (x, y, gen, yuk) piksel
        self.cizilen = {}               # sayfa -> (PhotoImage, canvas id, anahtar)
        self.tuval_gen = 1
        self.tuval_yuk = 1
        self._zamanlayici = None
        self._son_klasor = os.path.expanduser("~")
        self.ekran_dpi = max(72.0, float(kok.winfo_fpixels("1i")))
        self.hatalar = []

        kok.title(PROGRAM)
        kok.geometry("1100x800")
        kok.minsize(560, 400)
        try:
            ikon = kaynak_yolu("ikon.ico")
            if sys.platform == "win32" and os.path.isfile(ikon):
                kok.iconbitmap(default=ikon)
        except Exception:
            pass
        stil = ttk.Style()
        if "vista" in stil.theme_names():
            stil.theme_use("vista")
        stil.configure("Arac.TButton", padding=(4, 3))
        self._arac_cubugu()
        self._tuval()
        self._durum_cubugu()
        self._kisayollar()
        self._durumu_guncelle()

    # ------------------------------------------------------------------ arayüz
    def _arac_cubugu(self):
        tk, ttk = self.tk, self.ttk
        cubuk = ttk.Frame(self.kok, padding=(6, 4))
        cubuk.pack(side="top", fill="x")
        self.dugmeler = {}

        def dugme(metin, komut, ipucu=None, anahtar=None, gen=None):
            d = ttk.Button(cubuk, text=metin, command=komut, style="Arac.TButton",
                           width=gen if gen else len(metin) + 1)
            d.pack(side="left", padx=2)
            if anahtar:
                self.dugmeler[anahtar] = d
            return d

        def ayirac():
            ttk.Separator(cubuk, orient="vertical").pack(side="left", fill="y", padx=6, pady=2)

        dugme("Aç…", self.dosya_ac, gen=5)
        dugme("PDF kaydet", self.pdf_kaydet, anahtar="pdf")
        dugme("Resim kaydet", self.sayfa_kaydet, anahtar="resim")
        dugme("Yazdır", self.yazdir, anahtar="yazdir")
        ayirac()
        dugme("◀", self.onceki_sayfa, anahtar="onceki", gen=3)
        self.sayfa_degiskeni = tk.StringVar(value="")
        giris = ttk.Entry(cubuk, textvariable=self.sayfa_degiskeni, width=5, justify="center")
        giris.pack(side="left", padx=2)
        giris.bind("<Return>", self._sayfa_girildi)
        self.sayfa_girisi = giris
        self.toplam_etiketi = ttk.Label(cubuk, text="/ 0")
        self.toplam_etiketi.pack(side="left", padx=(2, 4))
        dugme("▶", self.sonraki_sayfa, anahtar="sonraki", gen=3)
        ayirac()
        dugme("−", self.uzaklastir, anahtar="eksi", gen=3)
        self.zoom_degiskeni = tk.StringVar(value="100%")
        kutu = ttk.Combobox(cubuk, textvariable=self.zoom_degiskeni, width=7, justify="center",
                            values=["%d%%" % round(z * 100) for z in ZOOM_ADIMLARI])
        kutu.pack(side="left", padx=2)
        kutu.bind("<<ComboboxSelected>>", self._zoom_girildi)
        kutu.bind("<Return>", self._zoom_girildi)
        dugme("+", self.yakinlastir, anahtar="arti", gen=3)
        dugme("Genişlik", lambda: self.sigdir("genislik"), anahtar="sg")
        dugme("Tam sayfa", lambda: self.sigdir("sayfa"), anahtar="ss")
        ayirac()
        dugme("⟲", lambda: self.dondur(-90), anahtar="sol", gen=3)
        dugme("⟳", lambda: self.dondur(90), anahtar="sag", gen=3)

    def _tuval(self):
        tk, ttk = self.tk, self.ttk
        govde = ttk.Frame(self.kok)
        govde.pack(side="top", fill="both", expand=True)
        self.tuval = tk.Canvas(govde, background=ZEMIN, highlightthickness=0, borderwidth=0)
        dikey = ttk.Scrollbar(govde, orient="vertical", command=self._dikey_kaydir)
        yatay = ttk.Scrollbar(govde, orient="horizontal", command=self._yatay_kaydir)
        self.tuval.configure(yscrollcommand=dikey.set, xscrollcommand=yatay.set)
        self.tuval.grid(row=0, column=0, sticky="nsew")
        dikey.grid(row=0, column=1, sticky="ns")
        yatay.grid(row=1, column=0, sticky="ew")
        govde.rowconfigure(0, weight=1)
        govde.columnconfigure(0, weight=1)
        self.tuval.bind("<Configure>", self._boyut_degisti)
        self.tuval.bind("<ButtonPress-1>", self._surukle_basla)
        self.tuval.bind("<B1-Motion>", self._surukle)
        self.tuval.bind("<MouseWheel>", self._tekerlek)
        self.tuval.bind("<Shift-MouseWheel>", self._tekerlek_yatay)
        self.tuval.bind("<Control-MouseWheel>", self._tekerlek_zoom)
        self.tuval.bind("<Button-4>", lambda e: self._kaydir_birim(-3))
        self.tuval.bind("<Button-5>", lambda e: self._kaydir_birim(3))
        self.tuval.bind("<Control-Button-4>", lambda e: self.yakinlastir())
        self.tuval.bind("<Control-Button-5>", lambda e: self.uzaklastir())
        self._karsilama()

    def _durum_cubugu(self):
        ttk = self.ttk
        cubuk = ttk.Frame(self.kok, padding=(8, 2))
        cubuk.pack(side="bottom", fill="x")
        self.durum = ttk.Label(cubuk, text="")
        self.durum.pack(side="left")
        ttk.Label(cubuk, text="Sürüm %s" % belgeler.SURUM, foreground="#777").pack(side="right")

    def _kisayollar(self):
        k = self.kok
        k.bind_all("<Control-o>", lambda e: self.dosya_ac())
        k.bind_all("<Control-O>", lambda e: self.dosya_ac())
        k.bind_all("<Control-s>", lambda e: self.pdf_kaydet())
        k.bind_all("<Control-p>", lambda e: self.yazdir())
        k.bind_all("<Control-plus>", lambda e: self.yakinlastir())
        k.bind_all("<Control-equal>", lambda e: self.yakinlastir())
        k.bind_all("<Control-KP_Add>", lambda e: self.yakinlastir())
        k.bind_all("<Control-minus>", lambda e: self.uzaklastir())
        k.bind_all("<Control-KP_Subtract>", lambda e: self.uzaklastir())
        k.bind_all("<Control-Key-0>", lambda e: self.sigdir("genislik"))
        k.bind_all("<Control-r>", lambda e: self.dondur(90))
        k.bind_all("<Control-l>", lambda e: self.dondur(-90))
        k.bind_all("<Prior>", lambda e: self._odak_disinda(e, self.onceki_sayfa))
        k.bind_all("<Next>", lambda e: self._odak_disinda(e, self.sonraki_sayfa))
        k.bind_all("<Home>", lambda e: self._odak_disinda(e, lambda: self.sayfaya_git(0)))
        k.bind_all("<End>", lambda e: self._odak_disinda(e, lambda: self.sayfaya_git(10 ** 9)))
        k.bind_all("<Up>", lambda e: self._odak_disinda(e, lambda: self._kaydir_birim(-2)))
        k.bind_all("<Down>", lambda e: self._odak_disinda(e, lambda: self._kaydir_birim(2)))
        k.bind_all("<Left>", lambda e: self._odak_disinda(e, lambda: self.tuval.xview_scroll(-2, "units")))
        k.bind_all("<Right>", lambda e: self._odak_disinda(e, lambda: self.tuval.xview_scroll(2, "units")))
        k.bind_all("<F11>", lambda e: self._tam_ekran())
        k.bind_all("<Escape>", lambda e: self.kok.attributes("-fullscreen", False))

    def _odak_disinda(self, olay, islem):
        w = olay.widget
        sinif = w.winfo_class() if hasattr(w, "winfo_class") else ""
        if sinif in ("TEntry", "Entry", "TCombobox"):
            return
        islem()

    def _tam_ekran(self):
        self.kok.attributes("-fullscreen", not self.kok.attributes("-fullscreen"))

    def _karsilama(self):
        self.tuval.delete("all")
        g = max(self.tuval.winfo_width(), 400)
        y = max(self.tuval.winfo_height(), 300)
        self.tuval.create_text(g // 2, y // 2 - 20, text="Bir belge açmak için “Aç…” düğmesine basın",
                               fill="#e8ebf0", font=("Segoe UI", 15), tags="karsilama")
        self.tuval.create_text(g // 2, y // 2 + 14,
                               text="PDF · UYAP UDF · TIFF · JPG · PNG · BMP · GIF · WebP",
                               fill="#b9c0cc", font=("Segoe UI", 10), tags="karsilama")
        self.tuval.configure(scrollregion=(0, 0, g, y))

    # ------------------------------------------------------------------ dosya
    def dosya_ac(self, yol=None):
        from tkinter import filedialog
        if yol is None:
            yol = filedialog.askopenfilename(parent=self.kok, title="Belge aç",
                                             initialdir=self._son_klasor,
                                             filetypes=belgeler.DOSYA_TURLERI)
            if not yol:
                return False
        return self.yukle(yol)

    def yukle(self, yol, sifre=None, sessiz=False):
        from tkinter import messagebox, simpledialog
        self.durum.configure(text="Açılıyor: %s" % os.path.basename(yol))
        self.kok.update_idletasks()
        yanlis = False
        while True:
            try:
                yeni = belgeler.ac(yol, sifre=sifre)
                break
            except belgeler.SifreGerekli as e:
                if sessiz:
                    raise
                soru = "Şifre yanlış. Lütfen tekrar deneyin:" if (e.yanlis or yanlis) else \
                    "Bu belge şifreli. Şifreyi yazın:"
                sifre = simpledialog.askstring("Şifre", soru, show="•", parent=self.kok)
                if sifre is None:
                    self._durumu_guncelle()
                    return False
                yanlis = True
            except Exception as e:
                if sessiz:
                    raise
                messagebox.showerror(PROGRAM, "Belge açılamadı.\n\n%s\n\n%s" % (os.path.basename(yol), e),
                                     parent=self.kok)
                self._durumu_guncelle()
                return False
        if self.belge is not None:
            self.belge.kapat()
        self.belge = yeni
        self._son_klasor = os.path.dirname(os.path.abspath(yol))
        self.donus = 0
        self.sigdirma = "genislik"
        self.kok.title("%s — %s" % (self.belge.ad, PROGRAM))
        self.tuval.delete("all")
        self.cizilen.clear()
        self._yerlesimi_kur(koru=False)
        self.tuval.yview_moveto(0)
        self.tuval.xview_moveto(0)
        self._gorunenleri_ciz()
        self._durumu_guncelle()
        if self.belge.uyari and not sessiz:
            self.kok.after(50, lambda u=self.belge.uyari: messagebox.showwarning(
                PROGRAM, "Belgenin bir kısmı okunamadı.\n\n%s" % u, parent=self.kok))
        return True

    def _hedef_sor(self, baslik, uzanti, turler, ek=""):
        from tkinter import filedialog
        taban = os.path.splitext(self.belge.ad)[0] + ek
        return filedialog.asksaveasfilename(parent=self.kok, title=baslik, defaultextension=uzanti,
                                            initialdir=self._son_klasor, initialfile=taban + uzanti,
                                            filetypes=turler)

    def pdf_kaydet(self):
        from tkinter import messagebox
        if not self.belge:
            return
        hedef = self._hedef_sor("PDF olarak kaydet", ".pdf", [("PDF", "*.pdf")])
        if not hedef:
            return
        if os.path.abspath(hedef) == os.path.abspath(self.belge.yol):
            messagebox.showwarning(PROGRAM, "Açık belgenin üzerine yazılamaz. Başka bir ad seçin.",
                                   parent=self.kok)
            return
        try:
            self.kok.configure(cursor="watch")
            self.kok.update_idletasks()
            belgeler.pdf_olarak_kaydet(self.belge, hedef)
            self.durum.configure(text="Kaydedildi: %s" % hedef)
        except Exception as e:
            messagebox.showerror(PROGRAM, "PDF kaydedilemedi.\n\n%s" % e, parent=self.kok)
        finally:
            self.kok.configure(cursor="")

    def sayfa_kaydet(self):
        from tkinter import messagebox
        if not self.belge:
            return
        i = self.gecerli_sayfa()
        hedef = self._hedef_sor("Sayfayı resim olarak kaydet", ".png",
                                [("PNG", "*.png"), ("JPEG", "*.jpg"), ("TIFF", "*.tif")],
                                ek="-sayfa%d" % (i + 1))
        if not hedef:
            return
        try:
            belgeler.sayfa_resmi_kaydet(self.belge, i, hedef)
            self.durum.configure(text="Kaydedildi: %s" % hedef)
        except Exception as e:
            messagebox.showerror(PROGRAM, "Sayfa kaydedilemedi.\n\n%s" % e, parent=self.kok)

    def yazdir(self):
        from tkinter import messagebox
        if not self.belge:
            return
        try:
            klasor = os.path.join(tempfile.gettempdir(), "BelgeGoruntuleyici")
            os.makedirs(klasor, exist_ok=True)
            hedef = os.path.join(klasor, os.path.splitext(self.belge.ad)[0] + "-yazdir.pdf")
            belgeler.pdf_olarak_kaydet(self.belge, hedef)
        except Exception as e:
            messagebox.showerror(PROGRAM, "Yazdırma hazırlanamadı.\n\n%s" % e, parent=self.kok)
            return
        if sys.platform == "win32":
            try:
                os.startfile(hedef, "print")
                self.durum.configure(text="Yazıcıya gönderildi.")
                return
            except OSError:
                try:
                    os.startfile(hedef)
                    messagebox.showinfo(PROGRAM, "Belge PDF olarak açıldı. Oradan yazdırabilirsiniz.",
                                        parent=self.kok)
                    return
                except OSError:
                    pass
        messagebox.showinfo(PROGRAM, "Bilgisayarda PDF açan bir program bulunamadı.\n"
                            "Belge şuraya PDF olarak kaydedildi:\n\n%s" % hedef, parent=self.kok)

    # ------------------------------------------------------------------ yerleşim
    def _sayfa_px(self, i):
        g, y = self.belge.sayfa_boyutu(i)
        if self.donus in (90, 270):
            g, y = y, g
        o = self.zoom * self.ekran_dpi / 72.0
        return max(1, int(round(g * o))), max(1, int(round(y * o)))

    def _sigdirma_zoomu(self):
        if not self.belge or not self.sigdirma:
            return self.zoom
        alan_g = max(100, self.tuval.winfo_width() - 2 * BOSLUK)
        alan_y = max(100, self.tuval.winfo_height() - 2 * BOSLUK)
        n = self.belge.sayfa_sayisi()
        # Genişlik için ilk birkaç sayfanın en genişini, sayfa için ilk sayfayı esas al
        en_genis = 1.0
        for i in range(min(n, 20)):
            g, y = self.belge.sayfa_boyutu(i)
            if self.donus in (90, 270):
                g, y = y, g
            en_genis = max(en_genis, g)
        g0, y0 = self.belge.sayfa_boyutu(self.gecerli_sayfa() if self.yerlesim else 0)
        if self.donus in (90, 270):
            g0, y0 = y0, g0
        nokta = self.ekran_dpi / 72.0
        if self.sigdirma == "genislik":
            z = alan_g / (en_genis * nokta)
        else:
            z = min(alan_g / (g0 * nokta), alan_y / (y0 * nokta))
        return max(0.05, min(z, 8.0))

    def _yerlesimi_kur(self, koru=True):
        if not self.belge:
            return
        oran = None
        if koru and self.yerlesim:
            ust = self.tuval.canvasy(0)
            i = self.gecerli_sayfa()
            x, y, g, h = self.yerlesim[i]
            oran = (i, (ust - y) / float(h))
        if self.sigdirma:
            self.zoom = self._sigdirma_zoomu()
        boyutlar = [self._sayfa_px(i) for i in range(self.belge.sayfa_sayisi())]
        en_genis = max(g for g, _ in boyutlar)
        self.tuval_gen = max(en_genis + 2 * BOSLUK, self.tuval.winfo_width())
        y = BOSLUK
        self.yerlesim = []
        for g, h in boyutlar:
            x = (self.tuval_gen - g) // 2
            self.yerlesim.append((x, y, g, h))
            y += h + BOSLUK
        self.tuval_yuk = max(y, self.tuval.winfo_height())
        self.tuval.delete("all")
        self.cizilen.clear()
        for i, (x, y0, g, h) in enumerate(self.yerlesim):
            self.tuval.create_rectangle(x + 3, y0 + 3, x + g + 3, y0 + h + 3, fill="#3f4550", outline="",
                                        tags=("golge",))
            self.tuval.create_rectangle(x, y0, x + g, y0 + h, fill="white", outline="#2b2f36",
                                        tags=("kagit", "k%d" % i))
        self.tuval.configure(scrollregion=(0, 0, self.tuval_gen, self.tuval_yuk))
        if oran is not None:
            i, o = oran
            x, y, g, h = self.yerlesim[i]
            self.tuval.yview_moveto(max(0.0, (y + o * h) / float(self.tuval_yuk)))
        self.zoom_degiskeni.set("%d%%" % round(self.zoom * 100))

    def _boyut_degisti(self, _olay=None):
        if not self.belge:
            self._karsilama()
            return
        self._ertele(self._yeniden_yerlestir, 80)

    def _yeniden_yerlestir(self):
        self._yerlesimi_kur(koru=True)
        self._gorunenleri_ciz()
        self._durumu_guncelle()

    def _ertele(self, islem, ms=30):
        if self._zamanlayici is not None:
            try:
                self.kok.after_cancel(self._zamanlayici)
            except Exception:
                pass
        self._zamanlayici = self.kok.after(ms, islem)

    # ------------------------------------------------------------------ çizim
    def _gorunur_sayfalar(self):
        if not self.yerlesim:
            return []
        ust = self.tuval.canvasy(0)
        alt = ust + self.tuval.winfo_height()
        pay = self.tuval.winfo_height() * 0.5
        sonuc = []
        for i, (x, y, g, h) in enumerate(self.yerlesim):
            if y + h >= ust - pay and y <= alt + pay:
                sonuc.append(i)
            elif y > alt + pay:
                break
        return sonuc

    def _gorunenleri_ciz(self):
        from PIL import ImageTk
        if not self.belge:
            return
        gorunen = self._gorunur_sayfalar()
        # Uzaktaki sayfaların görüntüsünü bırak (bellek)
        for i in list(self.cizilen):
            if i not in gorunen:
                _foto, kimlik, _a = self.cizilen.pop(i)
                self.tuval.delete(kimlik)
        olcek = self.zoom * self.ekran_dpi / 72.0
        for i in gorunen:
            anahtar = (self.zoom, self.donus)
            if i in self.cizilen and self.cizilen[i][2] == anahtar:
                continue
            x, y, g, h = self.yerlesim[i]
            try:
                im = self.belge.goruntu(i, olcek)
                if self.donus:
                    im = im.rotate(-self.donus, expand=True)
                if im.size != (g, h):
                    im = im.resize((g, h))
                foto = ImageTk.PhotoImage(im)
            except Exception as e:
                self.hatalar.append("Sayfa %d çizilemedi: %s" % (i + 1, e))
                self.tuval.create_text(x + g // 2, y + h // 2, text="Sayfa %d gösterilemedi\n%s" % (i + 1, e),
                                       fill="#b00020", width=max(100, g - 40), justify="center")
                self.cizilen[i] = (None, self.tuval.create_text(0, 0, text=""), anahtar)
                continue
            if i in self.cizilen:
                self.tuval.delete(self.cizilen[i][1])
            kimlik = self.tuval.create_image(x, y, image=foto, anchor="nw")
            self.cizilen[i] = (foto, kimlik, anahtar)
        if self.belge.uyari != getattr(self, "_son_uyari", None):
            self._son_uyari = self.belge.uyari
            self._durumu_guncelle()

    # ------------------------------------------------------------------ gezinme
    def gecerli_sayfa(self):
        if not self.yerlesim:
            return 0
        orta = self.tuval.canvasy(0) + self.tuval.winfo_height() * 0.35
        for i, (x, y, g, h) in enumerate(self.yerlesim):
            if orta < y + h + BOSLUK:
                return i
        return len(self.yerlesim) - 1

    def sayfaya_git(self, i):
        if not self.yerlesim:
            return
        i = max(0, min(i, len(self.yerlesim) - 1))
        x, y, g, h = self.yerlesim[i]
        self.tuval.yview_moveto(max(0.0, (y - BOSLUK / 2.0) / float(self.tuval_yuk)))
        self._kaydirma_sonrasi()

    def onceki_sayfa(self):
        self.sayfaya_git(self.gecerli_sayfa() - 1)

    def sonraki_sayfa(self):
        self.sayfaya_git(self.gecerli_sayfa() + 1)

    def _sayfa_girildi(self, _olay=None):
        try:
            self.sayfaya_git(int(self.sayfa_degiskeni.get().strip()) - 1)
        except ValueError:
            self._durumu_guncelle()
        self.tuval.focus_set()

    def _dikey_kaydir(self, *a):
        self.tuval.yview(*a)
        self._kaydirma_sonrasi()

    def _yatay_kaydir(self, *a):
        self.tuval.xview(*a)

    def _kaydir_birim(self, n):
        self.tuval.yview_scroll(n, "units")
        self._kaydirma_sonrasi()

    def _tekerlek(self, olay):
        adim = -1 * int(olay.delta / 120) if abs(olay.delta) >= 120 else (-1 if olay.delta > 0 else 1)
        self._kaydir_birim(adim * 3)

    def _tekerlek_yatay(self, olay):
        self.tuval.xview_scroll(-1 if olay.delta > 0 else 1, "units")

    def _tekerlek_zoom(self, olay):
        if olay.delta > 0:
            self.yakinlastir()
        else:
            self.uzaklastir()

    def _surukle_basla(self, olay):
        self.tuval.focus_set()
        self.tuval.scan_mark(olay.x, olay.y)

    def _surukle(self, olay):
        self.tuval.scan_dragto(olay.x, olay.y, gain=1)
        self._kaydirma_sonrasi()

    def _kaydirma_sonrasi(self):
        self._durumu_guncelle()
        self._ertele(self._gorunenleri_ciz, 15)

    # ------------------------------------------------------------------ yakınlaştırma
    def zoom_ayarla(self, z):
        if not self.belge:
            return
        self.sigdirma = None
        self.zoom = max(0.05, min(float(z), 8.0))
        self._yerlesimi_kur(koru=True)
        self._gorunenleri_ciz()
        self._durumu_guncelle()

    def yakinlastir(self):
        for z in ZOOM_ADIMLARI:
            if z > self.zoom + 0.005:
                return self.zoom_ayarla(z)

    def uzaklastir(self):
        for z in reversed(ZOOM_ADIMLARI):
            if z < self.zoom - 0.005:
                return self.zoom_ayarla(z)

    def _zoom_girildi(self, _olay=None):
        metin = self.zoom_degiskeni.get().replace("%", "").replace(",", ".").strip()
        try:
            self.zoom_ayarla(float(metin) / 100.0)
        except ValueError:
            self.zoom_degiskeni.set("%d%%" % round(self.zoom * 100))
        self.tuval.focus_set()

    def sigdir(self, kip):
        if not self.belge:
            return
        self.sigdirma = kip
        self._yerlesimi_kur(koru=True)
        self._gorunenleri_ciz()
        self._durumu_guncelle()

    def dondur(self, derece):
        if not self.belge:
            return
        self.donus = (self.donus + derece) % 360
        self._yerlesimi_kur(koru=True)
        self._gorunenleri_ciz()
        self._durumu_guncelle()

    # ------------------------------------------------------------------ durum
    def _durumu_guncelle(self):
        var = self.belge is not None
        for d in self.dugmeler.values():
            d.state(["!disabled"] if var else ["disabled"])
        if not var:
            self.sayfa_degiskeni.set("")
            self.toplam_etiketi.configure(text="/ 0")
            self.durum.configure(text="Belge açık değil")
            return
        n = self.belge.sayfa_sayisi()
        i = self.gecerli_sayfa()
        if self.kok.focus_get() is not self.sayfa_girisi:
            self.sayfa_degiskeni.set(str(i + 1))
        self.toplam_etiketi.configure(text="/ %d" % n)
        g, y = self.belge.sayfa_boyutu(i)
        self.durum.configure(text="%s  ·  %s  ·  %d sayfa  ·  sayfa %d: %.0f × %.0f mm  ·  %%%d%s%s" % (
            self.belge.ad, self.belge.tur, n, i + 1, g * 25.4 / 72, y * 25.4 / 72,
            round(self.zoom * 100), ("  ·  döndürme %d°" % self.donus) if self.donus else "",
            ("  ·  ⚠ %s" % self.belge.uyari) if self.belge.uyari else ""))


# ---------------------------------------------------------------------- kendi kendini sınama
def selftest(kok, uyg, dosyalar, rapor="selftest_raporu.txt"):
    """Pencereyi gerçekten kullanır: her dosyayı yükler, gezinir, yakınlaştırır,
    döndürür, PDF'e kaydeder. Sonunda rapor yazar ve pencereyi kapatır."""
    satirlar = ["%s %s - selftest" % (PROGRAM, belgeler.SURUM),
                "Tarih: %s" % time.strftime("%Y-%m-%d %H:%M:%S"),
                "Python: %s" % sys.version.split()[0],
                "Ekran dpi: %.1f" % uyg.ekran_dpi, ""]
    hatalar = 0
    gecici = tempfile.mkdtemp(prefix="bg_selftest_")

    def bekle():
        kok.update()
        kok.update_idletasks()

    for yol in dosyalar:
        ad = os.path.basename(yol)
        uyg.hatalar = []
        try:
            bas = time.time()
            if not uyg.yukle(yol, sessiz=True):
                raise RuntimeError("yüklenemedi")
            bekle()
            n = uyg.belge.sayfa_sayisi()
            if len(uyg.cizilen) == 0:
                raise RuntimeError("hiç sayfa çizilmedi")
            uyg.sayfaya_git(n - 1)
            bekle()
            uyg._gorunenleri_ciz()
            if (n - 1) not in uyg.cizilen:
                raise RuntimeError("son sayfa çizilmedi")
            uyg.yakinlastir(); bekle()
            uyg.uzaklastir(); bekle()
            uyg.zoom_ayarla(2.0); bekle()
            uyg.sigdir("sayfa"); bekle()
            uyg.dondur(90); bekle()
            uyg.dondur(-90); bekle()
            uyg.sigdir("genislik"); bekle()
            uyg.sayfaya_git(0); bekle()
            hedef = os.path.join(gecici, os.path.splitext(ad)[0] + ".pdf")
            belgeler.pdf_olarak_kaydet(uyg.belge, hedef)
            kontrol = belgeler.ac(hedef)
            m = kontrol.sayfa_sayisi()
            kontrol.kapat()
            if m != n:
                raise RuntimeError("PDF'e çevirince sayfa sayısı değişti: %d -> %d" % (n, m))
            png = os.path.join(gecici, os.path.splitext(ad)[0] + ".png")
            belgeler.sayfa_resmi_kaydet(uyg.belge, 0, png, dpi=100)
            if uyg.hatalar:
                raise RuntimeError("; ".join(uyg.hatalar))
            satirlar.append("TAMAM  %-34s %-5s %3d sayfa  %5.2f sn" % (ad, uyg.belge.tur, n, time.time() - bas))
        except Exception as e:
            hatalar += 1
            satirlar.append("HATA   %-34s %s" % (ad, e))
            satirlar.append("       " + traceback.format_exc().strip().replace("\n", "\n       "))
    satirlar += ["", "Dosya: %d" % len(dosyalar), "HATALAR: %d" % hatalar]
    with open(rapor, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")
    belgeler._yaz("\n".join(satirlar))
    kok.after(50, kok.destroy)
    return hatalar


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    kod = belgeler.cli(argv)
    if kod is not None:
        return kod

    dpi_farkindaligi()
    import tkinter as tk
    kok = tk.Tk()
    uyg = Uygulama(kok)

    if argv and argv[0] == "--selftest":
        dosyalar = argv[1:]
        sonuc = {"hata": 0}

        def calistir():
            try:
                sonuc["hata"] = selftest(kok, uyg, dosyalar)
            except Exception:
                with open("selftest_raporu.txt", "w", encoding="utf-8") as f:
                    f.write(traceback.format_exc() + "\nHATALAR: 1\n")
                sonuc["hata"] = 1
                kok.destroy()

        kok.after(300, calistir)
        kok.mainloop()
        return 0 if sonuc["hata"] == 0 else 1

    dosya = next((a for a in argv if not a.startswith("--")), None)
    if dosya:
        kok.after(100, lambda: uyg.yukle(dosya))
    kok.mainloop()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        hata = traceback.format_exc()
        try:
            yol = os.path.join(tempfile.gettempdir(), "BelgeGoruntuleyici-hata.txt")
            with open(yol, "w", encoding="utf-8") as f:
                f.write(hata)
            import tkinter as tk
            from tkinter import messagebox
            r = tk.Tk()
            r.withdraw()
            messagebox.showerror(PROGRAM, "Beklenmeyen bir hata oluştu.\nAyrıntılar: %s\n\n%s" % (yol, hata[-800:]))
        except Exception:
            pass
        sys.exit(1)
