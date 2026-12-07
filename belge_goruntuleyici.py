# -*- coding: utf-8 -*-
"""Belge Görüntüleyici - PDF, UYAP UDF, TIFF, resimler ve ZIP/RAR arşivleri için
çevrimdışı, kurulum gerektirmeyen görüntüleyici.

Kullanım:
  BelgeGoruntuleyici.exe [dosya]
  BelgeGoruntuleyici.exe --check <klasör> [--sifre X]   -> kontrol_raporu.txt
  BelgeGoruntuleyici.exe --pdf <giriş> [çıkış]
  BelgeGoruntuleyici.exe --selftest <dosyalar...> [--sifre X] -> selftest_raporu.txt
  BelgeGoruntuleyici.exe --yazdir-test <dosya> <yazıcı> <çıktı> -> yazdir_raporu.txt
  BelgeGoruntuleyici.exe --yazdir-toplu-test <arşiv> <yazıcı> <klasör> [--sifre X] -> toplu_yazdir_raporu.txt
  BelgeGoruntuleyici.exe --yazdir <dosyalar…>          (sağ tık: önizlemeli yazdırma penceresi)
  BelgeGoruntuleyici.exe --ilisklendir | --ilisklendirmeyi-kaldir [--sessiz]
  BelgeGoruntuleyici.exe --duzen-test <yazıcı|PDF> <kâğıt başına> <çıktı> <dosyalar…> -> duzen_raporu.txt
  BelgeGoruntuleyici.exe --ocr <dosya> [--dil tur+eng] [--cikti metin.txt] [--pdf aranabilir.pdf] [--sayfa 1-3]
"""
import os
import sys
import tempfile
import time
import traceback

import arama
import arsiv
import baski
import belgeler
import cikar
import goruntu_araclari as araclar
import ocr
import yazici

KUYRUK = os.path.join(tempfile.gettempdir(), "BelgeGoruntuleyici", "yazdir_kuyrugu")
_KILIT = None

PROGRAM = "Belge Görüntüleyici"
EPIX_ADRES = "https://www.epix.tr/"
BOSLUK = 14           # sayfalar arası boşluk (piksel)
ZOOM_ADIMLARI = [0.10, 0.25, 0.33, 0.50, 0.67, 0.75, 0.90, 1.00, 1.10, 1.25, 1.50,
                 1.75, 2.00, 2.50, 3.00, 4.00, 5.00, 6.00, 8.00]
ZEMIN = "#5b6270"
SIGDIR_GENISLIK = "Genişliğe sığdır"
SIGDIR_SAYFA = "Sayfaya sığdır"


def kaynak_yolu(ad):
    taban = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(taban, ad)


def Image_LANCZOS():
    from PIL import Image
    return Image.LANCZOS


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
        self.olcek = self.ekran_dpi / 96.0
        self._arsivler = []             # açık arşivler (iç içe olanlar dahil)
        self.dugumler = {}              # ağaç düğümü -> (arşiv, Giris, tür)
        self._cikarilan = {}            # ağaç düğümü -> geçici dosya yolu
        self._belge_arsivden = False
        self.panel = None
        self._panel_gorunur = False
        self._secim_zamanlayici = None
        self._isaretli = set()          # toplu yazdırma için işaretli belge düğümleri
        self._yazdiriyor = False
        self._baski_penceresi = None
        self._baski_arsivleri = []      # sağ tık yazdırmada açılan arşivler
        self._toplanan = []
        self._toplama_bitti = True
        self._kirp_modu = False
        self._arsiv_onekleri = {}       # iç arşiv -> çıkarırken hedefteki alt klasör (ör. "ic/ekler")
        self._secim_bas = None          # kırpma seçiminin başladığı tuval noktası
        self._secim_sayfa = None

        kok.title(PROGRAM)
        kok.geometry("%dx%d" % (int(1220 * min(self.olcek, 1.25)), int(820 * min(self.olcek, 1.25))))
        kok.protocol("WM_DELETE_WINDOW", self.kapat)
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
        self._logolari_hazirla()
        self._arac_cubugu()
        self._durum_cubugu()
        self._tuval()
        self._kisayollar()
        self._durumu_guncelle()

    # ------------------------------------------------------------------ arayüz
    def _arac_cubugu(self):
        tk, ttk = self.tk, self.ttk
        cubuk = ttk.Frame(self.kok, padding=(6, 4))
        cubuk.pack(side="top", fill="x")
        self.dugmeler = {}
        if self._logo_kucuk is not None:
            logo = ttk.Label(cubuk, image=self._logo_kucuk, cursor="hand2")
            logo.pack(side="right", padx=(10, 4))
            logo.bind("<Button-1>", lambda e: self.epix_ac())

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
        menu_d = ttk.Menubutton(cubuk, text="Kaydet ▾", style="Arac.TButton", width=9)
        menu = tk.Menu(menu_d, tearoff=False)
        menu.add_command(label="PDF olarak kaydet…", accelerator="Ctrl+S", command=self.pdf_kaydet)
        menu.add_command(label="Sayfayı resim olarak kaydet…", command=self.sayfa_kaydet)
        menu.add_separator()
        menu.add_command(label="Alan kırp…", accelerator="Ctrl+K", command=lambda: self.kirp_modu_degistir(True))
        menu.add_command(label="Ekran görüntüsü al…", accelerator="Ctrl+G", command=self.ekran_goruntusu)
        menu.add_separator()
        menu.add_command(label="Metni tanı (OCR)…", accelerator="Ctrl+T", command=self.ocr_ac)
        menu_d["menu"] = menu
        menu_d.pack(side="left", padx=2)
        self.dugmeler["kaydet"] = menu_d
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
                            values=[SIGDIR_GENISLIK, SIGDIR_SAYFA] + ["%d%%" % round(z * 100) for z in ZOOM_ADIMLARI])
        kutu.configure(width=10)
        kutu.pack(side="left", padx=2)
        kutu.bind("<<ComboboxSelected>>", self._zoom_girildi)
        kutu.bind("<Return>", self._zoom_girildi)
        dugme("+", self.yakinlastir, anahtar="arti", gen=3)
        ayirac()
        dugme("⟲", lambda: self.dondur(-90), anahtar="sol", gen=3)
        dugme("⟳", lambda: self.dondur(90), anahtar="sag", gen=3)
        ayirac()
        dugme("Bul", self.bul_ac, anahtar="bul", gen=5)
        dugme("OCR", self.ocr_ac, anahtar="ocr", gen=5)
        dugme("Kırp", self.kirp_modu_degistir, anahtar="kirp", gen=5)
        dugme("Ekran görüntüsü", self.ekran_goruntusu, anahtar="ekran")

    def _tuval(self):
        tk, ttk = self.tk, self.ttk
        self.bolme = ttk.PanedWindow(self.kok, orient="horizontal")
        self.bolme.pack(side="top", fill="both", expand=True)
        govde = ttk.Frame(self.bolme)
        self.bolme.add(govde, weight=1)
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
        self.tuval.bind("<ButtonRelease-1>", self._secim_bitti)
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
        import tkinter.font as tkfont
        bag_font = tkfont.nametofont("TkDefaultFont").copy()
        bag_font.configure(underline=True)
        bag = ttk.Label(cubuk, text="epix.tr tarafından yapıldı", foreground="#0f6cbd", cursor="hand2",
                        font=bag_font)
        bag.pack(side="right")
        bag.bind("<Button-1>", lambda e: self.epix_ac())
        ttk.Label(cubuk, text="Sürüm %s  ·  " % belgeler.SURUM, foreground="#777").pack(side="right")
        ttk.Label(cubuk, text="  ·  ", foreground="#777").pack(side="right")
        hk = ttk.Label(cubuk, text="Hakkımızda", foreground="#0f6cbd", cursor="hand2", font=bag_font)
        hk.pack(side="right")
        hk.bind("<Button-1>", lambda e: self.hakkimizda())
        self.durum = ttk.Label(cubuk, text="")
        self.durum.pack(side="left", fill="x", expand=True)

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
        k.bind_all("<Escape>", lambda e: self._esc())
        k.bind_all("<Control-k>", lambda e: self.kirp_modu_degistir())
        k.bind_all("<Control-f>", lambda e: self.bul_ac())
        k.bind_all("<Control-t>", lambda e: self.ocr_ac())
        k.bind_all("<F3>", lambda e: self.bul_sonraki())
        k.bind_all("<Shift-F3>", lambda e: self.bul_onceki())
        k.bind_all("<Control-g>", lambda e: self.ekran_goruntusu())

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
        if self._logo_buyuk is not None:
            self.tuval.create_image(g // 2, y // 2 - 50, image=self._logo_buyuk, anchor="s", tags="karsilama")
        self.tuval.create_text(g // 2, y // 2 - 10, text="Bir belge açmak için “Aç…” düğmesine basın",
                               fill="#e8ebf0", font=("Segoe UI", 15), tags="karsilama")
        self.tuval.create_text(g // 2, y // 2 + 24,
                               text="PDF · UYAP UDF · TIFF · JPG · PNG · BMP · GIF · WebP · ZIP · RAR",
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
        if arsiv.arsiv_mi(yol):
            return self.arsiv_ac(yol)
        return self.yukle(yol)

    def yukle(self, yol, sifre=None, sessiz=False, gorunen_ad=None, arsivden=False):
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
        # Eski belgenin yerleşimi ve araması yeni belgeye taşınmasın (eski "geçerli sayfa"
        # yeni belgede olmayabilir: 6 sayfalıktan 1 sayfalığa geçince çöküyordu)
        self.yerlesim = []
        self._arama = None
        self._belge_arsivden = arsivden
        if not arsivden:
            self._son_klasor = os.path.dirname(os.path.abspath(yol))
            if self._panel_gorunur:
                self.agac.selection_remove(self.agac.selection())
        self.donus = 0
        self.sigdirma = "genislik"
        if self._kirp_modu:
            self.kirp_modu_degistir(False)
        self.kok.title("%s — %s" % (gorunen_ad or self.belge.ad, PROGRAM))
        self.tuval.delete("all")
        self.cizilen.clear()
        self._yerlesimi_kur(koru=False)
        self.tuval.yview_moveto(0)
        self.tuval.xview_moveto(0)
        self._gorunenleri_ciz()
        self._durumu_guncelle()
        if getattr(self, "_bul_gorunur", False):
            self.kok.after(20, self.aramayi_baslat)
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
        """Önizlemeli yazdırma penceresi: kâğıt başına 1/2/4/6/9 sayfa, yön, döndürme, sayfa aralığı."""
        if not self.belge:
            return
        b = self.belge
        k = baski.Kaynak(b.ad, lambda: b, kapat_gerek=False)
        self.yazdirma_penceresi([k], gecerli=self.gecerli_sayfa(), baslik="Yazdır — %s" % b.ad)

    def yazdirma_penceresi(self, kaynaklar, gecerli=None, baslik="Yazdır"):
        from tkinter import messagebox
        if not kaynaklar:
            return None
        if self._baski_penceresi is not None and self._baski_penceresi.p.winfo_exists():
            self._baski_penceresi.kaynak_ekle(kaynaklar)
            self._baski_penceresi.p.lift()
            return self._baski_penceresi
        try:
            self._baski_penceresi = baski.YazdirmaPenceresi(self.kok, kaynaklar, baslik=baslik, gecerli=gecerli,
                                                            olcek=self.olcek, durum=self.durum)
        except Exception as e:
            for k in kaynaklar:
                k.kapat()
            messagebox.showerror(PROGRAM, "Yazdırma penceresi açılamadı.\n\n%s" % e, parent=self.kok)
            return None
        return self._baski_penceresi

    def _dosyayi_ac(self, yol):
        """Sağ tık yazdırmada tek dosyayı açar; şifreli PDF'te şifre sorar."""
        sifre, yanlis = None, False
        while True:
            try:
                return belgeler.ac(yol, sifre=sifre)
            except belgeler.SifreGerekli as e:
                sifre = self._sifre_sor("“%s” şifreli. Şifreyi yazın:" % os.path.basename(yol), e.yanlis or yanlis)
                if sifre is None:
                    return None
                yanlis = True

    def dosya_kaynaklari(self, yollar):
        """Dosya yollarından yazdırma kaynakları. Arşivlerin içindeki belgeler tek tek eklenir."""
        kaynaklar = []
        for y in yollar:
            ad = os.path.basename(y)
            if arsiv.arsiv_mi(y):
                a, sifre, yanlis = None, None, False
                while a is None:
                    try:
                        a = arsiv.ac(y, sifre=sifre)
                    except arsiv.ArsivSifreGerekli as e:
                        sifre = self._sifre_sor("“%s” şifreli. Şifreyi yazın:" % ad, e.yanlis or yanlis)
                        if sifre is None:
                            break
                        yanlis = True
                    except Exception as e:
                        hata = e
                        kaynaklar.append(baski.Kaynak(ad, lambda hata=hata: (_ for _ in ()).throw(hata)))
                        break
                if a is None:
                    continue
                self._baski_arsivleri.append(a)
                girisler = [g for g in a.girisler if not g.klasor
                            and os.path.splitext(g.ad)[1].lower() in belgeler.UZANTILAR]
                for g in sorted(girisler, key=lambda g: dogal_anahtar(g.yol)):
                    kaynaklar.append(baski.Kaynak("%s › %s" % (ad, g.yol),
                                                  lambda a=a, g=g: belgeler.ac(a.cikar(g))))
            else:
                kaynaklar.append(baski.Kaynak(ad, lambda y=y: self._dosyayi_ac(y)))
        return kaynaklar

    def yazdir_toplama_baslat(self, dosyalar):
        """Explorer'da sağ tık → yazdır: diğer kopyaların kuyruğa yazdığı dosyaları da toplar."""
        self._toplanan = list(dosyalar)
        self._toplama_bitti = False
        self._kuyruk_bas = self._kuyruk_son = time.time()
        self.durum.configure(text="Yazdırılacak dosyalar toplanıyor…")
        self._kuyruk_dongu()

    def _kuyruk_dongu(self):
        yeni = kuyrugu_oku()
        simdi = time.time()
        if yeni:
            self._kuyruk_son = simdi
        if not self._toplama_bitti:
            self._toplanan += yeni
            if simdi - self._kuyruk_son < 1.5 or simdi - self._kuyruk_bas < 2.0:
                self.kok.after(150, self._kuyruk_dongu)
                return
            self._toplama_bitti = True
            dosyalar = sorted(tekil(self._toplanan), key=lambda y: dogal_anahtar(os.path.basename(y)))
            rapor = os.environ.get("BG_YAZDIR_TOPLA_RAPOR")
            if rapor:
                with open(rapor, "w", encoding="utf-8") as f:
                    f.write("\n".join(dosyalar) + "\n")
                self.kok.after(10, self.kapat)
                return
            ilk = next((d for d in dosyalar if not arsiv.arsiv_mi(d)), None)
            if ilk:
                try:
                    self.yukle(ilk, sessiz=True)
                except Exception:
                    pass
            self.yazdirma_penceresi(self.dosya_kaynaklari(dosyalar),
                                    baslik="Yazdır — %d dosya" % len(dosyalar) if len(dosyalar) > 1 else "Yazdır")
            self._durumu_guncelle()
        elif yeni:
            # Pencere açıkken ya da sonradan sağ tıkla gelen dosyalar
            self.yazdirma_penceresi(self.dosya_kaynaklari(sorted(tekil(yeni), key=lambda y: dogal_anahtar(os.path.basename(y)))),
                                    baslik="Yazdır")
        self.kok.after(500, self._kuyruk_dongu)

    # ------------------------------------------------------------------ logo ve bağlantı
    def _logolari_hazirla(self):
        self._logo_kucuk = self._logo_buyuk = None
        try:
            from PIL import Image, ImageTk
            ham = Image.open(kaynak_yolu("epix_logo.png")).convert("RGBA")

            from PIL import ImageDraw

            def boyutla(yuk):
                yuk = max(12, int(round(yuk * self.olcek)))
                return ham.resize((int(ham.width * yuk / ham.height), yuk), Image.LANCZOS)

            # Araç çubuğu açık renkli: limon yeşili logo sitedeki gibi koyu zemin üzerinde
            logo = boyutla(20)
            pay_x, pay_y = int(10 * self.olcek), int(4 * self.olcek)
            rozet = Image.new("RGBA", (logo.width + 2 * pay_x, logo.height + 2 * pay_y), (0, 0, 0, 0))
            ImageDraw.Draw(rozet).rounded_rectangle([0, 0, rozet.width - 1, rozet.height - 1],
                                                    radius=int(8 * self.olcek), fill=(22, 64, 75, 255))
            rozet.alpha_composite(logo, (pay_x, pay_y))
            self._logo_kucuk = ImageTk.PhotoImage(rozet)
            self._logo_buyuk = ImageTk.PhotoImage(boyutla(64))
        except Exception:
            pass

    def epix_ac(self):
        import webbrowser
        try:
            webbrowser.open(EPIX_ADRES)
        except Exception:
            pass

    def kapat(self):
        try:
            if self.belge is not None:
                self.belge.kapat()
                self.belge = None
            self._arsivleri_temizle()
            for a in self._baski_arsivleri:
                try:
                    a.kapat()
                except Exception:
                    pass
        finally:
            self.kok.destroy()

    # ------------------------------------------------------------------ arşiv (ZIP, RAR, 7z)
    def _arsiv_paneli_kur(self):
        if self.panel is not None:
            return
        ttk = self.ttk
        p = ttk.Frame(self.bolme, padding=(6, 6, 2, 6))
        ust = ttk.Frame(p)
        ust.pack(side="top", fill="x")
        self.panel_baslik = ttk.Label(ust, text="", font=("Segoe UI", 10, "bold"))
        self.panel_baslik.pack(side="left", fill="x", expand=True)
        ttk.Button(ust, text="✕", width=3, command=self.arsivi_kapat).pack(side="right")
        self._kutu_resimleri()
        yaz = ttk.Frame(p)
        yaz.pack(side="bottom", fill="x", pady=(6, 0))
        ust_yaz = ttk.Frame(yaz)
        ust_yaz.pack(side="top", fill="x")
        ttk.Label(ust_yaz, text="İşaretle:", foreground="#666").pack(side="left")
        ttk.Button(ust_yaz, text="Tümü", width=7, command=lambda: self.tumunu_isaretle(True)).pack(side="left", padx=(6, 2))
        ttk.Button(ust_yaz, text="Hiçbiri", width=8, command=lambda: self.tumunu_isaretle(False)).pack(side="left")
        self.toplu_dugme = ttk.Button(yaz, text="İşaretli belgeleri yazdır", command=self.isaretlileri_yazdir)
        self.toplu_dugme.pack(side="top", fill="x", pady=(6, 0))
        alt = ttk.Frame(p)
        alt.pack(side="bottom", fill="x", pady=(6, 0))
        ttk.Button(alt, text="Klasöre çıkar…", command=self.klasore_cikar).pack(side="left")
        ttk.Button(alt, text="Seçileni kaydet…", command=self.secileni_kaydet).pack(side="left", padx=(4, 0))
        self.panel_bilgi = ttk.Label(p, text="", foreground="#666")
        self.panel_bilgi.pack(side="bottom", anchor="e", padx=4)
        orta = ttk.Frame(p)
        orta.pack(side="top", fill="both", expand=True, pady=(6, 0))
        self.agac = ttk.Treeview(orta, columns=("boyut",), show="tree headings", selectmode="extended")
        self.agac.heading("#0", text="Ad", anchor="w")
        self.agac.heading("boyut", text="Boyut", anchor="e")
        self.agac.column("#0", width=int(230 * self.olcek), stretch=True)
        self.agac.column("boyut", width=int(70 * self.olcek), anchor="e", stretch=False)
        kay = ttk.Scrollbar(orta, orient="vertical", command=self.agac.yview)
        self.agac.configure(yscrollcommand=kay.set)
        self.agac.pack(side="left", fill="both", expand=True)
        kay.pack(side="right", fill="y")
        self.agac.tag_configure("desteksiz", foreground="#8a8f98")
        self.agac.tag_configure("arsiv", foreground="#0f766e")
        self.agac.tag_configure("klasor", foreground="#1f2937")
        self.agac.bind("<<TreeviewSelect>>", self._agac_secildi)
        self.agac.bind("<<TreeviewOpen>>", self._agac_acildi)
        self.agac.bind("<Double-1>", self._agac_cift)
        self.agac.bind("<Return>", self._agac_cift)
        self.agac.bind("<Button-1>", self._agac_tiklandi)
        self.agac.bind("<space>", self._bosluk_tusu)
        self.agac.bind("<Button-3>", self._agac_sag_tik)
        self.agac_menu = self.tk.Menu(self.agac, tearoff=False)
        self.agac_menu.add_command(label="Aç", command=lambda: self._agac_cift())
        self.agac_menu.add_command(label="Klasöre çıkar…", command=self.klasore_cikar)
        self.agac_menu.add_command(label="Seçileni kaydet…", command=self.secileni_kaydet)
        self.agac_menu.add_separator()
        self.agac_menu.add_command(label="Tümünü işaretle", command=lambda: self.tumunu_isaretle(True))
        self.agac_menu.add_command(label="İşaretlileri yazdır…", command=self.isaretlileri_yazdir)
        self.panel = p

    def _paneli_goster(self):
        self._arsiv_paneli_kur()
        if not self._panel_gorunur:
            self.bolme.insert(0, self.panel, weight=0)
            self._panel_gorunur = True
            self.kok.after(60, lambda: self._sash(int(330 * self.olcek)))

    def _sash(self, x):
        try:
            self.bolme.sashpos(0, x)
        except Exception:
            pass

    def _sifre_sor(self, soru, yanlis):
        from tkinter import simpledialog
        if yanlis:
            soru = "Şifre yanlış. Tekrar deneyin:"
        return simpledialog.askstring("Şifre", soru, show="•", parent=self.kok)

    def _arsivleri_temizle(self):
        for a in self._arsivler:
            try:
                a.kapat()
            except Exception:
                pass
        self._arsivler = []
        self.dugumler.clear()
        self._cikarilan.clear()
        self._isaretli.clear()
        self._arsiv_onekleri.clear()

    def arsivi_kapat(self):
        if self._belge_arsivden and self.belge is not None:
            # Belge arşivden çıkarılan geçici dosyadan açıldı; arşivle birlikte kapanır
            self.belge.kapat()
            self.belge = None
            self.yerlesim = []
            self.cizilen.clear()
            self.kok.title(PROGRAM)
            self._karsilama()
        self._arsivleri_temizle()
        if self._panel_gorunur:
            self.agac.delete(*self.agac.get_children())
            self.bolme.forget(self.panel)
            self._panel_gorunur = False
        self._durumu_guncelle()

    def arsiv_ac(self, yol, sifre=None, sessiz=False):
        from tkinter import messagebox
        self.durum.configure(text="Arşiv açılıyor: %s" % os.path.basename(yol))
        self.kok.update_idletasks()
        yanlis = False
        while True:
            try:
                a = arsiv.ac(yol, sifre=sifre)
                break
            except arsiv.ArsivSifreGerekli as e:
                if sessiz:
                    raise
                sifre = self._sifre_sor("Bu arşiv şifreli. Şifreyi yazın:", e.yanlis or yanlis)
                if sifre is None:
                    self._durumu_guncelle()
                    return False
                yanlis = True
            except Exception as e:
                if sessiz:
                    raise
                messagebox.showerror(PROGRAM, "Arşiv açılamadı.\n\n%s\n\n%s" % (os.path.basename(yol), e),
                                     parent=self.kok)
                self._durumu_guncelle()
                return False
        self.arsivi_kapat()
        self._arsivler = [a]
        self._paneli_goster()
        self.panel_baslik.configure(text=a.ad)
        dosya, belge_sayisi = self._agaca_ekle("", a)
        self.panel_bilgi.configure(text="%d dosya, %d belge" % (dosya, belge_sayisi))
        self._son_klasor = os.path.dirname(os.path.abspath(yol))
        self.kok.title("%s — %s" % (a.ad, PROGRAM))
        ilk = self._ilk_belge("")
        if ilk and not sessiz:
            self.agac.see(ilk)
            self.agac.selection_set(ilk)
            self.agac.focus(ilk)
        self._durumu_guncelle()
        if not belge_sayisi:
            self.durum.configure(text="Arşivde görüntülenebilecek belge yok. Dosyaları “Klasöre çıkar…” ile bilgisayara alabilirsiniz.")
        return True

    @staticmethod
    def _boyut_metni(n):
        if n < 1024:
            return "%d B" % n
        if n < 1024 ** 2:
            return "%.0f KB" % (n / 1024.0)
        if n < 1024 ** 3:
            return "%.1f MB" % (n / 1024.0 ** 2)
        return "%.1f GB" % (n / 1024.0 ** 3)

    def _agaca_ekle(self, ust, a):
        """Arşivin içeriğini ağaca ekler. Dönüş: (dosya sayısı, görüntülenebilir belge sayısı)."""
        agac = arsiv.agac(a.girisler)
        kucuk = len(a.girisler) <= 300
        sayac = [0, 0]

        def ekle(ebeveyn, dugumler, yol_oneki, derinlik):
            def sira(ad):
                return (0 if dugumler[ad][1] else 1, ad.casefold())
            for ad in sorted(dugumler, key=sira):
                giris, alt = dugumler[ad]
                tam = yol_oneki + ad
                if alt or (giris is not None and giris.klasor):
                    iid = self.agac.insert(ebeveyn, "end", text=ad, values=("",), tags=("klasor",),
                                           open=kucuk or derinlik == 0)
                    self.dugumler[iid] = (a, giris or arsiv.Giris(tam, klasor=True), "klasor")
                    ekle(iid, alt, tam + "/", derinlik + 1)
                    continue
                sayac[0] += 1
                uz = os.path.splitext(ad)[1].lower()
                if uz in belgeler.UZANTILAR:
                    tur, etiket = "belge", ()
                    sayac[1] += 1
                elif uz in arsiv.ARSIV_UZANTILARI:
                    tur, etiket = "arsiv", ("arsiv",)
                else:
                    tur, etiket = "diger", ("desteksiz",)
                metin = (" " if tur == "belge" else "") + ad + ("  🔒" if giris.sifreli else "")
                secenek = {"image": self._kutu_var} if tur == "belge" else {}
                iid = self.agac.insert(ebeveyn, "end", text=metin, values=(self._boyut_metni(giris.boyut),),
                                       tags=etiket, **secenek)
                self.dugumler[iid] = (a, giris, tur)
                if tur == "belge":
                    self._isaretli.add(iid)
                if tur == "arsiv":
                    # Açılınca içi okunacak: genişletme oku görünsün diye boş bir alt düğüm
                    self.agac.insert(iid, "end", text="…", tags=("yer_tutucu",))
        ekle(ust, agac, "", 0)
        self._yazdir_dugmesini_guncelle()
        return sayac[0], sayac[1]

    def _ilk_belge(self, ust):
        for iid in self.agac.get_children(ust):
            bilgi = self.dugumler.get(iid)
            if bilgi and bilgi[2] == "belge":
                return iid
            if bilgi and bilgi[2] == "klasor":
                bulunan = self._ilk_belge(iid)
                if bulunan:
                    return bulunan
        return None

    def _cikar(self, iid, sessiz=False):
        """Ağaçtaki dosyayı geçici klasöre çıkarır; şifre gerekirse sorar."""
        if iid in self._cikarilan and os.path.isfile(self._cikarilan[iid]):
            return self._cikarilan[iid]
        a, giris, _tur = self.dugumler[iid]
        yanlis = False
        while True:
            try:
                self.kok.configure(cursor="watch")
                self.kok.update_idletasks()
                yol = a.cikar(giris)
                break
            except arsiv.ArsivSifreGerekli as e:
                if sessiz:
                    raise
                self.kok.configure(cursor="")
                sifre = self._sifre_sor("“%s” şifreli. Arşivin şifresini yazın:" % giris.ad, e.yanlis or yanlis)
                if sifre is None:
                    return None
                a.sifre = sifre
                yanlis = True
            finally:
                self.kok.configure(cursor="")
        self._cikarilan[iid] = yol
        return yol

    def _agac_secildi(self, _olay=None):
        # Ok tuşlarıyla hızlı gezinirken her dosyayı tek tek açmamak için kısa bekle
        if self._secim_zamanlayici is not None:
            try:
                self.kok.after_cancel(self._secim_zamanlayici)
            except Exception:
                pass
        self._secim_zamanlayici = self.kok.after(120, self._secileni_goster)

    def _secileni_goster(self):
        self._secim_zamanlayici = None
        secim = self.agac.selection()
        if len(secim) != 1:         # çoklu seçim: çıkarmak ya da kaydetmek için; belge açılmaz
            return
        bilgi = self.dugumler.get(secim[0])
        if bilgi and bilgi[2] == "belge":
            self.girisi_ac(secim[0])

    def girisi_ac(self, iid, sessiz=False):
        from tkinter import messagebox
        a, giris, _tur = self.dugumler[iid]
        try:
            yol = self._cikar(iid, sessiz=sessiz)
        except Exception as e:
            if sessiz:
                raise
            messagebox.showerror(PROGRAM, "Dosya arşivden çıkarılamadı.\n\n%s\n\n%s" % (giris.yol, e),
                                 parent=self.kok)
            return False
        if not yol:
            return False
        return self.yukle(yol, sessiz=sessiz, gorunen_ad="%s › %s" % (a.ad, giris.yol), arsivden=True)

    def _agac_acildi(self, _olay=None):
        iid = self.agac.focus()
        bilgi = self.dugumler.get(iid)
        if bilgi and bilgi[2] == "arsiv":
            self.ic_arsivi_ac(iid)

    def ic_arsivi_ac(self, iid, sifre=None, sessiz=False):
        """Arşivin içindeki arşivi (zip içinde rar gibi) aynı ağaçta alt düğüm olarak açar."""
        from tkinter import messagebox
        cocuklar = self.agac.get_children(iid)
        if not (len(cocuklar) == 1 and "yer_tutucu" in self.agac.item(cocuklar[0], "tags")):
            return True     # zaten açılmış
        try:
            yol = self._cikar(iid, sessiz=sessiz)
            if not yol:
                return False
            yanlis = False
            while True:
                try:
                    alt = arsiv.ac(yol, sifre=sifre)
                    break
                except arsiv.ArsivSifreGerekli as e:
                    if sessiz:
                        raise
                    sifre = self._sifre_sor("İçteki arşiv şifreli. Şifreyi yazın:", e.yanlis or yanlis)
                    if sifre is None:
                        return False
                    yanlis = True
        except Exception as e:
            if sessiz:
                raise
            messagebox.showerror(PROGRAM, "İçteki arşiv açılamadı.\n\n%s" % e, parent=self.kok)
            return False
        self._arsivler.append(alt)
        ust_a, ust_g, _t = self.dugumler[iid]
        ust_onek = self._arsiv_onekleri.get(id(ust_a), "")
        self._arsiv_onekleri[id(alt)] = "/".join(p for p in (ust_onek, os.path.splitext(ust_g.yol)[0]) if p)
        self.agac.delete(*cocuklar)
        self._agaca_ekle(iid, alt)
        self.agac.item(iid, open=True)
        return True

    # ------------------------------------------------------------------ toplu yazdırma
    def _kutu_resimleri(self):
        from PIL import Image, ImageDraw, ImageTk
        b = max(14, int(round(16 * self.olcek)))
        k = 4
        resimler = []
        for isaretli in (True, False):
            im = Image.new("RGBA", (b * k, b * k), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            kenar = [k, k, b * k - k - 1, b * k - k - 1]
            if isaretli:
                d.rounded_rectangle(kenar, radius=3 * k, fill=(15, 118, 110, 255))
                d.line([(int(b * k * .27), int(b * k * .52)), (int(b * k * .43), int(b * k * .68)),
                        (int(b * k * .74), int(b * k * .34))], fill=(255, 255, 255, 255), width=int(2.2 * k), joint="curve")
            else:
                d.rounded_rectangle(kenar, radius=3 * k, fill=(255, 255, 255, 255), outline=(120, 128, 140, 255),
                                    width=int(1.5 * k))
            resimler.append(ImageTk.PhotoImage(im.resize((b, b), Image.LANCZOS)))
        self._kutu_var, self._kutu_yok = resimler

    def _isaret_ayarla(self, iid, isaretli):
        if self.dugumler.get(iid, (None, None, None))[2] != "belge":
            return
        if isaretli:
            self._isaretli.add(iid)
        else:
            self._isaretli.discard(iid)
        self.agac.item(iid, image=self._kutu_var if isaretli else self._kutu_yok)

    def _alt_belgeler(self, iid):
        """Düğüm ve altındaki bütün belge düğümleri (ağaç sırasıyla)."""
        sonuc = []
        if self.dugumler.get(iid, (None, None, None))[2] == "belge":
            sonuc.append(iid)
        for c in self.agac.get_children(iid):
            sonuc += self._alt_belgeler(c)
        return sonuc

    def _agac_tiklandi(self, olay):
        """İşaret kutusuna tıklanınca işareti değiştir; satırı seçme ve belgeyi açma."""
        if "image" not in str(self.agac.identify_element(olay.x, olay.y)):
            return None
        iid = self.agac.identify_row(olay.y)
        if iid and self.dugumler.get(iid, (None, None, None))[2] == "belge":
            self._isaret_ayarla(iid, iid not in self._isaretli)
            self._yazdir_dugmesini_guncelle()
            return "break"
        return None

    def _bosluk_tusu(self, _olay=None):
        secim = self.agac.selection()
        if not secim:
            return "break"
        hepsi = [b for i in secim for b in self._alt_belgeler(i)]
        if hepsi:
            yeni = not all(b in self._isaretli for b in hepsi)
            for b in hepsi:
                self._isaret_ayarla(b, yeni)
            self._yazdir_dugmesini_guncelle()
        return "break"

    def tumunu_isaretle(self, isaretli):
        if not self._panel_gorunur:
            return
        for b in self._alt_belgeler(""):
            self._isaret_ayarla(b, isaretli)
        self._yazdir_dugmesini_guncelle()

    def _acilmamis_mi(self, iid):
        try:
            cocuk = self.agac.get_children(iid)
        except Exception:
            return False
        return len(cocuk) == 1 and "yer_tutucu" in self.agac.item(cocuk[0], "tags")

    def _yazdir_dugmesini_guncelle(self):
        if self.panel is None:
            return
        n = len(self._isaretli)
        ic_arsiv = any(t == "arsiv" and self._acilmamis_mi(i) for i, (_a, _g, t) in self.dugumler.items())
        if n:
            metin = "İşaretli %d belgeyi yazdır%s" % (n, " (+ iç arşivler)" if ic_arsiv else "")
        elif ic_arsiv:
            metin = "İç arşivlerdeki belgeleri yazdır"
        else:
            metin = "Yazdırmak için belge işaretleyin"
        self.toplu_dugme.configure(text=metin)
        self.toplu_dugme.state(["!disabled"] if (n or ic_arsiv) and not self._yazdiriyor else ["disabled"])

    def isaretlileri_yazdir(self):
        """İşaretli bütün belgeleri tek yazdırma penceresiyle, her biri tüm sayfalarıyla yazdırır."""
        from tkinter import messagebox
        if self._yazdiriyor or not self._panel_gorunur:
            return
        # Açılmamış iç arşivleri aç ki içlerindeki belgeler de listeye girsin (işaretli gelirler)
        for iid, (_a, _g, tur) in list(self.dugumler.items()):
            if tur == "arsiv" and self._acilmamis_mi(iid):
                self.ic_arsivi_ac(iid)
        sira = [b for b in self._alt_belgeler("") if b in self._isaretli]
        self._yazdir_dugmesini_guncelle()
        if not sira:
            messagebox.showinfo(PROGRAM, "Yazdırılacak belge işaretli değil.", parent=self.kok)
            return
        kaynaklar = [baski.Kaynak(self.dugumler[iid][1].ad, (lambda iid=iid: self._toplu_icin_ac(iid)))
                     for iid in sira]
        self.yazdirma_penceresi(kaynaklar, baslik="Yazdır — %d belge" % len(kaynaklar))

    def _toplu_bas(self, is_, sira, sessiz=False, sifre=None, cikti_klasoru=None):
        """Belgeleri sırayla yazdırır; biri yazdırılamazsa diğerlerine devam eder.
        Dönüş: (yazdırılan belge, toplam sayfa, hata listesi)."""
        self._yazdiriyor = True
        self._yazdir_dugmesini_guncelle()
        self.kok.configure(cursor="watch")
        basarili, sayfa, hatalar = 0, 0, []
        try:
            for n, iid in enumerate(sira):
                _a, giris, _t = self.dugumler[iid]
                try:
                    belge = self._toplu_icin_ac(iid, sessiz=sessiz, sifre=sifre)
                    if belge is None:
                        hatalar.append("%s: şifre girilmedi" % giris.ad)
                        continue
                    try:
                        def ilerleme(s, toplam, n=n, ad=giris.ad):
                            self.durum.configure(text="Yazdırılıyor: belge %d / %d — %s (sayfa %d / %d)"
                                                 % (n + 1, len(sira), ad, min(s + 1, toplam), toplam))
                            self.kok.update()
                        cikti = None
                        if cikti_klasoru:
                            cikti = os.path.join(cikti_klasoru, "%02d_%s.pdf" % (n + 1, arsiv._guvenli_ad(giris.ad)))
                        sayfa += is_.bas(belge, giris.ad, cikti=cikti, ilerleme=ilerleme)
                        basarili += 1
                    finally:
                        belge.kapat()
                except Exception as e:
                    hatalar.append("%s: %s" % (giris.ad, e))
        finally:
            is_.kapat()
            self._yazdiriyor = False
            self.kok.configure(cursor="")
            self._yazdir_dugmesini_guncelle()
        return basarili, sayfa, hatalar

    def _toplu_icin_ac(self, iid, sessiz=False, sifre=None):
        """Arşivdeki belgeyi yazdırmak için ayrı bir belge nesnesi olarak açar (görüntülenen belge değişmez)."""
        yol = self._cikar(iid, sessiz=sessiz)
        if not yol:
            return None
        yanlis = False
        while True:
            try:
                return belgeler.ac(yol, sifre=sifre)
            except belgeler.SifreGerekli as e:
                if sessiz:
                    raise
                sifre = self._sifre_sor("“%s” şifreli. Şifreyi yazın:" % self.dugumler[iid][1].ad, e.yanlis or yanlis)
                if sifre is None:
                    return None
                yanlis = True

    def _agac_cift(self, _olay=None):
        from tkinter import messagebox
        # İşaret kutusuna hızlı iki tıklama Tk'de çift tıklama sayılır: yine işareti değiştir
        if _olay is not None and getattr(_olay, "x", None) is not None and getattr(_olay, "num", None) == 1:
            if self._agac_tiklandi(_olay) == "break":
                return "break"
        secim = self.agac.selection()
        if not secim:
            return
        bilgi = self.dugumler.get(secim[0])
        if not bilgi:
            return
        if bilgi[2] == "diger":
            if messagebox.askyesno(PROGRAM, "“%s” bu programda gösterilemiyor.\n\nBilgisayara kaydetmek ister misiniz?"
                                   % bilgi[1].ad, parent=self.kok):
                self.secileni_kaydet()
        elif bilgi[2] == "arsiv":
            self.ic_arsivi_ac(secim[0])
        elif bilgi[2] == "belge":
            self.girisi_ac(secim[0])

    # ------------------------------------------------------------------ klasöre çıkar
    def _agac_sag_tik(self, olay):
        iid = self.agac.identify_row(olay.y)
        if iid and iid not in self.agac.selection():
            self.agac.selection_set(iid)
            self.agac.focus(iid)
        try:
            self.agac_menu.tk_popup(olay.x_root, olay.y_root)
        finally:
            self.agac_menu.grab_release()

    def secili_gruplar(self):
        """Ağaçta seçili dosya ve klasörler: [(arşiv, girişler, önek)], dosya sayısı."""
        gruplar = {}
        for iid in self.agac.selection() if self._panel_gorunur else ():
            a, g, tur = self.dugumler.get(iid, (None, None, None))
            if a is None:
                continue
            kayit = gruplar.setdefault(id(a), [a, [], self._arsiv_onekleri.get(id(a), "")])
            if tur == "klasor":
                on = g.yol + "/"
                kayit[1].extend(x for x in a.girisler if not x.klasor and x.yol.startswith(on))
            else:
                kayit[1].append(g)
        sonuc, dosya = [], 0
        for a, liste, onek in gruplar.values():
            gorulen, tek = set(), []
            for x in liste:
                if id(x) not in gorulen:
                    gorulen.add(id(x))
                    tek.append(x)
            if tek:
                sonuc.append((a, tek, onek))
                dosya += len(tek)
        return sonuc, dosya

    def klasore_cikar(self):
        """Arşivin tamamını ya da seçilenleri (MP4 dahil her tür) klasöre çıkarır."""
        if not self._arsivler:
            return None
        gruplar, dosya = self.secili_gruplar()
        boyut = sum(g.boyut for _a, liste, _o in gruplar for g in liste)
        ozet = "%d dosya, %s" % (dosya, self._boyut_metni(boyut))
        return cikar.CikarmaPenceresi(self, self._arsivler[0], gruplar, ozet)

    def secileni_kaydet(self):
        import shutil
        from tkinter import filedialog, messagebox
        secim = self.agac.selection() if self._panel_gorunur else ()
        if not secim or self.dugumler.get(secim[0], (None, None, "klasor"))[2] == "klasor":
            messagebox.showinfo(PROGRAM, "Önce soldaki listeden bir dosya seçin.", parent=self.kok)
            return
        _a, giris, _tur = self.dugumler[secim[0]]
        try:
            kaynak = self._cikar(secim[0])
        except Exception as e:
            messagebox.showerror(PROGRAM, "Dosya arşivden çıkarılamadı.\n\n%s" % e, parent=self.kok)
            return
        if not kaynak:
            return
        uz = os.path.splitext(giris.ad)[1]
        hedef = filedialog.asksaveasfilename(parent=self.kok, title="Dosyayı kaydet", initialdir=self._son_klasor,
                                             initialfile=arsiv._guvenli_ad(giris.ad), defaultextension=uz,
                                             filetypes=[("Aynı tür", "*" + uz if uz else "*.*"), ("Tüm dosyalar", "*.*")])
        if not hedef:
            return
        try:
            shutil.copyfile(kaynak, hedef)
            self.durum.configure(text="Kaydedildi: %s" % hedef)
        except Exception as e:
            messagebox.showerror(PROGRAM, "Dosya kaydedilemedi.\n\n%s" % e, parent=self.kok)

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
        if getattr(self, "_arama", None) is not None:
            self._vurgulari_ciz()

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
        if self._kirp_modu:
            return self._secim_basla(olay)
        self.tuval.scan_mark(olay.x, olay.y)

    def _surukle(self, olay):
        if self._kirp_modu:
            return self._secim_surukle(olay)
        self.tuval.scan_dragto(olay.x, olay.y, gain=1)
        self._kaydirma_sonrasi()

    # ------------------------------------------------------------------ bul (Ctrl+F)
    def _bul_cubugu_kur(self):
        if getattr(self, "bul_cubugu", None) is not None:
            return
        tk, ttk = self.tk, self.ttk
        c = ttk.Frame(self.kok, padding=(8, 3))
        ttk.Label(c, text="Bul:").pack(side="left")
        self.bul_degiskeni = tk.StringVar()
        self.bul_girisi = ttk.Entry(c, textvariable=self.bul_degiskeni, width=32)
        self.bul_girisi.pack(side="left", padx=(6, 4))
        self.bul_girisi.bind("<KeyRelease>", self._bul_yazildi)
        self.bul_girisi.bind("<Return>", lambda e: (self.bul_sonraki(), "break")[1])
        self.bul_girisi.bind("<Shift-Return>", lambda e: (self.bul_onceki(), "break")[1])
        self.bul_girisi.bind("<Escape>", lambda e: (self.bul_kapat(), "break")[1])
        ttk.Button(c, text="▲ Önceki", command=self.bul_onceki).pack(side="left", padx=2)
        ttk.Button(c, text="▼ Sonraki", command=self.bul_sonraki).pack(side="left", padx=2)
        self.harf_duyarli = tk.BooleanVar(value=False)
        ttk.Checkbutton(c, text="Büyük/küçük harf duyarlı", variable=self.harf_duyarli,
                        command=self.aramayi_baslat).pack(side="left", padx=(10, 0))
        self.bul_bilgi = ttk.Label(c, text="", foreground="#666")
        self.bul_bilgi.pack(side="left", padx=(12, 0))
        ttk.Button(c, text="✕", width=3, command=self.bul_kapat).pack(side="right")
        self.bul_cubugu = c
        self._bul_gorunur = False
        self._arama = None
        self._arama_no = -1
        self._arama_sayfalari = {}
        self._bul_zaman = None

    def bul_ac(self):
        if not self.belge:
            return
        self._bul_cubugu_kur()
        if not self._bul_gorunur:
            self.bul_cubugu.pack(side="top", fill="x", before=self.bolme)
            self._bul_gorunur = True
        self.bul_girisi.focus_set()
        self.bul_girisi.select_range(0, "end")
        if not arama.aranabilir_mi(self.belge):
            self.bul_bilgi.configure(text="Bu belgede aranabilir metin yok (taranmış belge). Önce OCR ile metni tanıtın.", foreground="#b00020")

    def bul_kapat(self):
        if getattr(self, "_bul_gorunur", False):
            self.bul_cubugu.pack_forget()
            self._bul_gorunur = False
        self._arama = None
        self._arama_no = -1
        self.tuval.delete("vurgu")
        self.tuval.focus_set()

    def _bul_yazildi(self, olay=None):
        if olay is not None and olay.keysym in ("Return", "Escape", "Shift_L", "Shift_R", "F3"):
            return
        if self._bul_zaman is not None:
            try:
                self.kok.after_cancel(self._bul_zaman)
            except Exception:
                pass
        self._bul_zaman = self.kok.after(250, self.aramayi_baslat)

    def aramayi_baslat(self, senkron=False):
        self._bul_zaman = None
        self.tuval.delete("vurgu")
        if not self.belge or not getattr(self, "_bul_gorunur", False):
            return
        sorgu = self.bul_degiskeni.get()
        if not arama.aranabilir_mi(self.belge):
            self._arama = None
            self.bul_bilgi.configure(text="Bu belgede aranabilir metin yok (taranmış belge). Önce OCR ile metni tanıtın.", foreground="#b00020")
            return
        if not sorgu.strip():
            self._arama = None
            self.bul_bilgi.configure(text="")
            return
        self._arama = arama.Arama(self.belge, sorgu, harf_duyarli=self.harf_duyarli.get())
        self._arama_no = -1
        self._arama_sayfalari = {}
        self._arama_bas_sayfa = self.gecerli_sayfa()
        if senkron:
            self._arama.hepsi()
            self._arama_sonuclari_isle()
        else:
            self._arama_ilerle(self._arama)

    def _arama_ilerle(self, a):
        if a is not self._arama:
            return          # yeni arama başladı
        a.adim(8)
        self._arama_sonuclari_isle()
        if not a.bitti:
            self.kok.after(1, lambda: self._arama_ilerle(a))

    def _arama_sonuclari_isle(self):
        a = self._arama
        for no in range(sum(len(v) for v in self._arama_sayfalari.values()), len(a.sonuclar)):
            self._arama_sayfalari.setdefault(a.sonuclar[no][0], []).append(no)
        if self._arama_no < 0 and a.sonuclar:
            # Bulunduğunuz sayfadan sonraki ilk sonuca git (yoksa ilkine, arama bitince)
            sonraki = next((n for n, s in enumerate(a.sonuclar) if s[0] >= self._arama_bas_sayfa), None)
            if sonraki is not None or a.bitti:
                self._sonuca_git(sonraki if sonraki is not None else 0)
        self._bul_bilgisini_yaz()
        self._vurgulari_ciz()

    def _bul_bilgisini_yaz(self):
        a = self._arama
        if a is None:
            return
        n = len(a.sonuclar)
        if not a.bitti:
            metin, renk = "Aranıyor… sayfa %d / %d · %d sonuç" % (a.sayfa, self.belge.sayfa_sayisi(), n), "#666"
        elif n:
            metin, renk = "%d / %d" % (self._arama_no + 1, n), "#0f766e"
        elif not a.metin_var:
            metin, renk = "Bu belgede aranabilir metin yok (taranmış belge). Önce OCR ile metni tanıtın.", "#b00020"
        else:
            metin, renk = "Bulunamadı.", "#b00020"
        self.bul_bilgi.configure(text=metin, foreground=renk)

    def bul_sonraki(self):
        self._bul_adim(1)

    def bul_onceki(self):
        self._bul_adim(-1)

    def _bul_adim(self, yon):
        if not getattr(self, "_bul_gorunur", False):
            self.bul_ac()
            return
        a = self._arama
        if a is None or a.sorgu != arama.sorguyu_duzle(self.bul_degiskeni.get(), self.harf_duyarli.get()):
            self.aramayi_baslat()
            return
        if not a.sonuclar:
            return
        self._sonuca_git((self._arama_no + yon) % len(a.sonuclar))

    def _kutuyu_ekrana(self, i, kutu, olcek):
        """Döndürülmemiş sayfa görüntüsündeki kutuyu tuval koordinatına çevirir."""
        g, y = self.belge.sayfa_boyutu(i)
        wu, hu = int(round(g * olcek)), int(round(y * olcek))
        x0, y0, x1, y1 = kutu
        noktalar = [(x0, y0), (x1, y1)]
        d = self.donus
        if d == 90:
            noktalar = [(hu - py, px) for px, py in noktalar]
        elif d == 180:
            noktalar = [(wu - px, hu - py) for px, py in noktalar]
        elif d == 270:
            noktalar = [(py, wu - px) for px, py in noktalar]
        px, py, pg, ph = self.yerlesim[i]
        xs = [p[0] for p in noktalar]
        ys = [p[1] for p in noktalar]
        return (px + min(xs), py + min(ys), px + max(xs), py + max(ys))

    def _sonuca_git(self, no):
        a = self._arama
        if a is None or not (0 <= no < len(a.sonuclar)):
            return
        self._arama_no = no
        i = a.sonuclar[no][0]
        olcek = self.zoom * self.ekran_dpi / 72.0
        kutular = [self._kutuyu_ekrana(i, k, olcek) for k in a.kutular(no, olcek)]
        if kutular:
            x0 = min(k[0] for k in kutular)
            y0 = min(k[1] for k in kutular)
            gor_y = self.tuval.canvasy(0)
            yuk = self.tuval.winfo_height()
            if not (gor_y + 30 <= y0 <= gor_y + yuk - 60):
                self.tuval.yview_moveto(max(0.0, (y0 - yuk / 3.0) / float(self.tuval_yuk)))
            gor_x = self.tuval.canvasx(0)
            gen = self.tuval.winfo_width()
            if not (gor_x <= x0 <= gor_x + gen - 40):
                self.tuval.xview_moveto(max(0.0, (x0 - gen / 3.0) / float(self.tuval_gen)))
        else:
            self.sayfaya_git(i)
        self._kaydirma_sonrasi()
        self._bul_bilgisini_yaz()
        self._vurgulari_ciz()

    def _vurgulari_ciz(self):
        t = self.tuval
        t.delete("vurgu")
        a = getattr(self, "_arama", None)
        if a is None or not a.sonuclar or not self.belge:
            return
        olcek = self.zoom * self.ekran_dpi / 72.0
        for i in self._gorunur_sayfalar():
            for no in self._arama_sayfalari.get(i, []):
                for k in a.kutular(no, olcek):
                    x0, y0, x1, y1 = self._kutuyu_ekrana(i, k, olcek)
                    if no == self._arama_no:
                        t.create_rectangle(x0 - 2, y0 - 2, x1 + 2, y1 + 2, outline="#ff6d00", width=3, tags="vurgu")
                    else:
                        t.create_rectangle(x0, y0, x1, y1, fill="#ffd400", stipple="gray50", outline="#e0b000",
                                           tags="vurgu")

    # ------------------------------------------------------------------ OCR
    def ocr_ac(self, goruntu=None, baslik=None):
        """Metin tanıma penceresi: açık belgenin sayfaları ya da verilen (kırpılmış) görüntü."""
        if not self.belge:
            return None
        return ocr.OcrPenceresi(self, goruntu=goruntu, baslik=baslik)

    # ------------------------------------------------------------------ hakkımızda
    def hakkimizda(self):
        tk, ttk = self.tk, self.ttk
        import webbrowser
        p = tk.Toplevel(self.kok)
        p.withdraw()
        p.title("Hakkımızda")
        p.transient(self.kok)
        p.resizable(False, False)
        bas = tk.Frame(p, background="#0e2a31", padx=24, pady=18)
        bas.pack(fill="x")
        if self._logo_buyuk is not None:
            tk.Label(bas, image=self._logo_buyuk, background="#0e2a31").pack(side="left")
        sag = tk.Frame(bas, background="#0e2a31")
        sag.pack(side="left", padx=(18, 0))
        tk.Label(sag, text=PROGRAM, font=("Segoe UI", 15, "bold"), fg="#ffffff", bg="#0e2a31").pack(anchor="w")
        tk.Label(sag, text="Sürüm %s · ücretsiz, kurulumsuz, internetsiz" % belgeler.SURUM, fg="#b7cac6",
                 bg="#0e2a31", font=("Segoe UI", 9)).pack(anchor="w")
        g = ttk.Frame(p, padding=(24, 16, 24, 18))
        g.pack(fill="both", expand=True)
        ttk.Label(g, text="Epix kimdir?", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(g, wraplength=int(470 * min(self.olcek, 1.3)), justify="left", text=(
            "Epix, işletmeler için yazılım geliştiren bir yazılım evi. Web, mobil ve yapay zekâ alanında; "
            "işletmelerin günlük işini kolaylaştıran ürünler yapıyoruz: barkodlu satış ve stok için Epix Market, "
            "Ön Muhasebe, QR Menü, e-ticaret siteleri, yapay zekâ asistanı EpixAI, Yurt Yönetim Sistemi, "
            "Kurs Takip ve daha fazlası.\n\n"
            "Belge Görüntüleyici de bunlardan biri. UDF, PDF ve TIFF'i tek yerde açmak, arşivlerin içine bakmak ve "
            "rahatça yazdırmak için yaptık; ücretsiz kullanabilirsiniz.")).pack(anchor="w", pady=(6, 12))

        def baglanti(metin, adres):
            l = ttk.Label(g, text=metin, foreground="#0f6cbd", cursor="hand2")
            l.pack(anchor="w", pady=1)
            l.bind("<Button-1>", lambda e: webbrowser.open(adres))
        ttk.Label(g, text="Bize ulaşın", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 4))
        baglanti("Web sitesi: www.epix.tr", EPIX_ADRES)
        baglanti("E-posta: hello@epix.tr", "mailto:hello@epix.tr")
        baglanti("WhatsApp: 0541 119 37 49", "https://wa.me/905411193749")
        ttk.Label(g, text="Bir belge düzgün açılmazsa ya da bir özellik isterseniz yazın.", foreground="#666").pack(
            anchor="w", pady=(6, 0))
        ttk.Separator(g).pack(fill="x", pady=12)
        ttk.Label(g, wraplength=int(470 * min(self.olcek, 1.3)), justify="left", foreground="#777",
                  font=("Segoe UI", 8), text=(
                      "Kullanılan açık kaynak bileşenler: Python, PDFium (Google), Pillow, ReportLab, "
                      "7-Zip (Igor Pavlov; GNU LGPL + unRAR lisansı, metni programın klasöründe).")).pack(anchor="w")
        ttk.Button(g, text="Kapat", command=p.destroy).pack(anchor="e", pady=(12, 0))
        p.bind("<Escape>", lambda e: p.destroy())
        p.update_idletasks()
        x = self.kok.winfo_rootx() + (self.kok.winfo_width() - p.winfo_reqwidth()) // 2
        y = self.kok.winfo_rooty() + (self.kok.winfo_height() - p.winfo_reqheight()) // 3
        p.geometry("+%d+%d" % (max(0, x), max(0, y)))
        p.deiconify()
        p.focus_set()
        self._hakkimizda_penceresi = p
        return p

    # ------------------------------------------------------------------ kırp ve ekran görüntüsü
    def _esc(self):
        if self._kirp_modu:
            self.kirp_modu_degistir(False)
        elif getattr(self, "_bul_gorunur", False):
            self.bul_kapat()
        else:
            self.kok.attributes("-fullscreen", False)

    def kirp_modu_degistir(self, ac=None):
        if not self.belge:
            return
        self._kirp_modu = (not self._kirp_modu) if ac is None else bool(ac)
        self.tuval.delete("secim")
        self._secim_bas = None
        self.tuval.configure(cursor="crosshair" if self._kirp_modu else "")
        self.dugmeler["kirp"].state(["pressed"] if self._kirp_modu else ["!pressed"])
        if self._kirp_modu:
            self.durum.configure(text="Kırp: sayfa üzerinde kesmek istediğiniz alanı fareyle çizin. Vazgeçmek için Esc.")
        else:
            self._durumu_guncelle()

    def _tuval_noktasi(self, olay):
        return self.tuval.canvasx(olay.x), self.tuval.canvasy(olay.y)

    def _sayfa_bul(self, x, y):
        for i, (px, py, g, h) in enumerate(self.yerlesim):
            if px <= x <= px + g and py <= y <= py + h:
                return i
        return None

    def _secim_basla(self, olay):
        x, y = self._tuval_noktasi(olay)
        i = self._sayfa_bul(x, y)
        self.tuval.delete("secim")
        if i is None:
            self._secim_bas = None
            return
        self._secim_bas, self._secim_sayfa = (x, y), i

    def _secim_surukle(self, olay):
        if not self._secim_bas:
            return
        x0, y0 = self._secim_bas
        x1, y1 = self._tuval_noktasi(olay)
        px, py, g, h = self.yerlesim[self._secim_sayfa]
        # Seçim başladığı sayfanın dışına taşmasın
        x1, y1 = min(max(x1, px), px + g), min(max(y1, py), py + h)
        self.tuval.delete("secim")
        self.tuval.create_rectangle(x0, y0, x1, y1, outline="#e2ff5e", width=3, tags="secim")
        self.tuval.create_rectangle(x0, y0, x1, y1, outline="#0f766e", width=1, dash=(5, 3), tags="secim")
        kesir = araclar.kesirli_secim((x0, y0, x1, y1), (px, py, g, h))
        if kesir:
            olcek = araclar.dogal_olcek(self.belge, self._secim_sayfa)
            gy = self.belge.sayfa_boyutu(self._secim_sayfa)
            gg, yy = (gy[1], gy[0]) if self.donus in (90, 270) else gy
            metin = "%d × %d piksel" % ((kesir[2] - kesir[0]) * gg * olcek, (kesir[3] - kesir[1]) * yy * olcek)
            tx, ty = max(x0, x1), max(y0, y1) + 4
            self.tuval.create_rectangle(tx - 8 - 7 * len(metin), ty, tx, ty + 20, fill="#0e2a31", outline="", tags="secim")
            self.tuval.create_text(tx - 4, ty + 10, text=metin, fill="#e2ff5e", anchor="e", tags="secim",
                                   font=("Segoe UI", 9))
        self._secim_son = (x1, y1)

    def _secim_bitti(self, olay):
        if not self._kirp_modu or not self._secim_bas:
            return
        self._secim_surukle(olay)
        x0, y0 = self._secim_bas
        x1, y1 = self._secim_son
        self._secim_bas = None
        self.kirp_uygula((x0, y0, x1, y1), self._secim_sayfa)

    def kirp_uygula(self, secim, sayfa, goster=True):
        """Tuval koordinatındaki seçimi keser. Dönüş: (görüntü, kesir) ya da None."""
        from tkinter import messagebox
        kesir = araclar.kesirli_secim(secim, self.yerlesim[sayfa])
        if not kesir:
            self.tuval.delete("secim")
            self.durum.configure(text="Seçim çok küçük. Biraz daha büyük bir alan çizin.")
            return None
        try:
            self.kok.configure(cursor="watch")
            self.kok.update_idletasks()
            im = araclar.kirp(self.belge, sayfa, kesir, self.donus)
        except Exception as e:
            messagebox.showerror(PROGRAM, "Alan kesilemedi.\n\n%s" % e, parent=self.kok)
            return None
        finally:
            self.kok.configure(cursor="crosshair" if self._kirp_modu else "")
        if goster:
            yerine = None
            uz = os.path.splitext(self.belge.yol)[1].lower()
            if (not self._belge_arsivden and getattr(self.belge, "tur", "") in ("TIFF", "Resim")
                    and self.belge.sayfa_sayisi() == 1 and uz in araclar.YERINE_KAYDEDILEBILIR):
                yerine = (self.belge.yol, kesir, self.donus)
            self.sonuc_penceresi(im, "Kırpılan alan", "%s · sayfa %d" % (self.belge.ad, sayfa + 1),
                                 "-kirpilmis", yerine=yerine)
        return im, kesir

    def asil_dosyaya_kaydet(self, yol, kesir, donus=0):
        """Açık resmi kırpılmış hâliyle kendi dosyasının üzerine kaydeder ve yeniden açar."""
        yeni, bicim, bilgi = araclar.asil_resimden_kirp(yol, kesir, donus)
        if self.belge is not None:
            self.belge.kapat()          # Windows'ta açık dosyanın üzerine yazılamaz
            self.belge = None
        try:
            araclar.yerine_kaydet(yol, yeni, bicim, bilgi)
        finally:
            if self._kirp_modu:
                self._kirp_modu = False
                self.tuval.configure(cursor="")
                self.dugmeler["kirp"].state(["!pressed"])
            self.yukle(yol, sessiz=True)
        return yeni.size

    def ekran_goruntusu(self, goster=True):
        from tkinter import messagebox
        if not self.belge:
            return None
        try:
            self.tuval.delete("secim")
            im = araclar.gorunen_alan(self)
        except Exception as e:
            messagebox.showerror(PROGRAM, "Ekran görüntüsü alınamadı.\n\n%s" % e, parent=self.kok)
            return None
        if goster:
            self.sonuc_penceresi(im, "Ekran görüntüsü", "%s · görünen alan" % self.belge.ad, "-ekran")
        return im

    def sonuc_penceresi(self, im, baslik, alt_baslik, ek, yerine=None):
        """Kırpma ya da ekran görüntüsü sonucu: önizleme + Kaydet / Panoya kopyala / Asıl dosyaya kaydet."""
        tk, ttk = self.tk, self.ttk
        from PIL import ImageTk
        from tkinter import filedialog, messagebox
        p = tk.Toplevel(self.kok)
        p.withdraw()
        p.title(baslik)
        p.transient(self.kok)
        p.resizable(False, False)
        govde = ttk.Frame(p, padding=12)
        govde.pack(fill="both", expand=True)
        ttk.Label(govde, text=alt_baslik, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        dpi = im.info.get("dpi", (96, 96))[0]
        ttk.Label(govde, text="%d × %d piksel%s" % (im.width, im.height, ("  ·  %d dpi" % round(dpi)) if dpi else ""),
                  foreground="#666").pack(anchor="w", pady=(0, 8))
        azami = (int(560 * self.olcek), int(420 * self.olcek))
        on = im.copy()
        on.thumbnail(azami, Image_LANCZOS())
        foto = ImageTk.PhotoImage(on.convert("RGB"))
        etiket = tk.Label(govde, image=foto, background="#5b6270", padx=10, pady=10)
        etiket.image = foto
        etiket.pack()
        bilgi = ttk.Label(govde, text="", foreground="#0f766e")
        bilgi.pack(anchor="w", pady=(8, 0))
        dugmeler = ttk.Frame(govde)
        dugmeler.pack(fill="x", pady=(8, 0))
        taban = os.path.splitext(self.belge.ad)[0] + ek

        def kaydet():
            hedef = filedialog.asksaveasfilename(parent=p, title="Farklı kaydet", defaultextension=".png",
                                                 initialdir=self._son_klasor, initialfile=taban + ".png",
                                                 filetypes=araclar.KAYIT_TURLERI)
            if not hedef:
                return
            if not self._belge_arsivden and os.path.abspath(hedef) == os.path.abspath(self.belge.yol):
                messagebox.showwarning(PROGRAM, "Açık dosyanın üzerine yazmak için “Asıl dosyanın üzerine kaydet”i kullanın.",
                                       parent=p)
                return
            try:
                araclar.kaydet(im, hedef)
                bilgi.configure(text="Kaydedildi: %s" % hedef, foreground="#0f766e")
                self.durum.configure(text="Kaydedildi: %s" % hedef)
            except Exception as e:
                messagebox.showerror(PROGRAM, "Kaydedilemedi.\n\n%s" % e, parent=p)

        def panoya():
            try:
                araclar.panoya_kopyala(im)
                bilgi.configure(text="Panoya kopyalandı. Word, WhatsApp ya da e-postaya Ctrl+V ile yapıştırabilirsiniz.",
                                foreground="#0f766e")
            except Exception as e:
                bilgi.configure(text=str(e), foreground="#b00020")

        def yerine_kaydet():
            yol, kesir, donus = yerine
            if not messagebox.askyesno(PROGRAM, "“%s” kırpılmış hâliyle değiştirilecek.\n\nBu işlem geri alınamaz. Devam edilsin mi?"
                                       % os.path.basename(yol), icon="warning", parent=p):
                return
            try:
                boyut = self.asil_dosyaya_kaydet(yol, kesir, donus)
            except Exception as e:
                messagebox.showerror(PROGRAM, "Dosya kaydedilemedi.\n\n%s" % e, parent=p)
                return
            p.destroy()
            self.durum.configure(text="Kaydedildi: %s (%d × %d)" % (yol, boyut[0], boyut[1]))

        ttk.Button(dugmeler, text="Kaydet…", command=kaydet).pack(side="left")
        ttk.Button(dugmeler, text="Metni tanı (OCR)",
                   command=lambda: self.ocr_ac(goruntu=im, baslik="Metin tanıma — %s" % alt_baslik)).pack(side="left", padx=(6, 0))
        pano = ttk.Button(dugmeler, text="Panoya kopyala", command=panoya)
        pano.pack(side="left", padx=6)
        if sys.platform != "win32":
            pano.state(["disabled"])
        if yerine:
            ttk.Button(dugmeler, text="Asıl dosyanın üzerine kaydet", command=yerine_kaydet).pack(side="left")
        ttk.Button(dugmeler, text="Kapat", command=p.destroy).pack(side="right")
        p.bind("<Escape>", lambda e: p.destroy())
        p.bind("<Control-c>", lambda e: panoya())
        p.bind("<Control-s>", lambda e: kaydet())
        # Ana pencerenin ortasında aç
        p.update_idletasks()
        x = self.kok.winfo_rootx() + (self.kok.winfo_width() - p.winfo_reqwidth()) // 2
        y = self.kok.winfo_rooty() + (self.kok.winfo_height() - p.winfo_reqheight()) // 3
        p.geometry("+%d+%d" % (max(0, x), max(0, y)))
        p.deiconify()
        p.focus_set()
        self._sonuc_penceresi = p
        return p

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
        if self.zoom_degiskeni.get() in (SIGDIR_GENISLIK, SIGDIR_SAYFA):
            self.sigdir("genislik" if self.zoom_degiskeni.get() == SIGDIR_GENISLIK else "sayfa")
            self.tuval.focus_set()
            return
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
def dogal_anahtar(ad):
    """"Dekont (2).pdf" "Dekont (10).pdf"den önce gelsin."""
    import re
    return [int(p) if p.isdigit() else p.casefold() for p in re.split(r"(\d+)", ad)]


def tekil(yollar):
    gorulen, sonuc = set(), []
    for y in yollar:
        k = os.path.normcase(os.path.abspath(y))
        if k not in gorulen:
            gorulen.add(k)
            sonuc.append(os.path.abspath(y))
    return sonuc


def ana_kopya_mi():
    """Sağ tık yazdırmada ilk açılan kopya mı? (Windows'ta adlandırılmış kilit.)"""
    global _KILIT
    if sys.platform != "win32":
        return True
    import ctypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
    _KILIT = k32.CreateMutexW(None, False, "Local\\BelgeGoruntuleyici.Yazdir")
    return ctypes.get_last_error() != 183      # ERROR_ALREADY_EXISTS


def kuyruga_yaz(yollar):
    os.makedirs(KUYRUK, exist_ok=True)
    for n, y in enumerate(yollar):
        ad = os.path.join(KUYRUK, "%020d_%d_%d.txt" % (time.time_ns(), os.getpid(), n))
        with open(ad + ".tmp", "w", encoding="utf-8") as f:
            f.write(os.path.abspath(y))
        os.replace(ad + ".tmp", ad)


def kuyrugu_oku(eski_sil=False):
    try:
        adlar = sorted(a for a in os.listdir(KUYRUK) if a.endswith(".txt"))
    except OSError:
        return []
    sonuc = []
    for a in adlar:
        yol = os.path.join(KUYRUK, a)
        try:
            if eski_sil and time.time() - os.path.getmtime(yol) > 120:
                os.remove(yol)
                continue
            with open(yol, encoding="utf-8") as f:
                sonuc.append(f.read().strip())
            os.remove(yol)
        except OSError:
            pass
    return [s for s in sonuc if s]


def ilisklendirme_modu(argv):
    import kayit
    sessiz = "--sessiz" in argv
    try:
        if argv[0] == "--ilisklendir":
            eski = kayit.ilisklendir()
            mesaj = ("Tamam.\n\n• UDF ve TIFF dosyaları çift tıklayınca Belge Görüntüleyici ile açılır.\n"
                     "• PDF, resim ve ZIP/RAR dosyalarında: sağ tık → Birlikte aç → Belge Görüntüleyici.\n"
                     "• Bir ya da birden çok dosya seçip sağ tık → “%s”.\n"
                     "• Her dosya türünün kendi ikonu var: sol alt köşede PDF, RAR, ZIP, TIF… etiketi.\n\n"
                     "Windows 11'de sağ tık menüsünde “Daha fazla seçenek göster”e basın (ya da Shift+F10).\n"
                     "Programın klasörünü taşırsanız ilisklendir.bat'ı yeniden çalıştırın." % kayit.FIIL_METNI)
            if eski:
                turler = ", ".join(sorted({uz.lstrip(".").upper() for uz in eski}))
                mesaj += ("\n\nBu türlerin varsayılanı eski sürümde seçilmiş: %s\n"
                          "İkonlarının türe göre değişmesi için her biri için bir kez: o türden bir dosyaya sağ tık → "
                          "Birlikte aç → Başka bir uygulama seç → Belge Görüntüleyici → "
                          "“Her zaman bu uygulamayı kullan”. (Windows bu seçimi programların değiştirmesine izin vermiyor.)" % turler)
        else:
            kayit.kaldir()
            mesaj = "İlişkilendirme ve sağ tık menüsü kaldırıldı."
        kod = 0
    except Exception as e:
        mesaj, kod = "İşlem yapılamadı.\n\n%s" % e, 1
    belgeler._yaz(mesaj)
    if not sessiz:
        try:
            import tkinter as tk
            from tkinter import messagebox
            r = tk.Tk()
            r.withdraw()
            (messagebox.showinfo if kod == 0 else messagebox.showerror)(PROGRAM, mesaj)
            r.destroy()
        except Exception:
            pass
    return kod


def duzen_testi(argv):
    """--duzen-test <yazıcı adı | PDF> <kâğıt başına sayfa> <çıktı> <dosyalar…> [--yon dikey|yatay]
    Pencere açmadan düzenli baskı yapar (sınama için)."""
    rapor = ["%s %s - düzen sınaması" % (PROGRAM, belgeler.SURUM)]
    kod = 0
    yon = "otomatik"
    if "--yon" in argv:
        k = argv.index("--yon")
        yon = argv[k + 1]
        argv = argv[:k] + argv[k + 2:]
    is_ = None
    try:
        hedef, n, cikti, dosyalar = argv[0], int(argv[1]), os.path.abspath(argv[2]), argv[3:]
        kaynaklar = [baski.Kaynak(os.path.basename(d), lambda d=d: belgeler.ac(d)) for d in dosyalar]
        is_ = baski.BaskiIsi(kaynaklar)
        is_.ayar.sayfa_basina = n
        is_.ayar.yon = yon
        is_.ac()
        sayfa, kagit = len(is_.ogeler()), is_.kagit_sayisi()
        if hedef.upper() == "PDF":
            is_.pdf_kaydet(cikti)
        else:
            a = yazici.YaziciAyari(hedef)
            a.yon_ayarla(is_.kagit_yatay())
            is_.yaziciya_bas(a, "Düzen sınaması", cikti=cikti)
        rapor.append("DUZEN: %d sayfa, %d kağıt, %s" % (sayfa, kagit, "yatay" if is_.kagit_yatay() else "dikey"))
    except Exception as e:
        kod = 1
        rapor.append("HATA: %s" % e)
        rapor.append(traceback.format_exc())
    finally:
        if is_ is not None:
            is_.kapat()
    with open("duzen_raporu.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(rapor) + "\n")
    belgeler._yaz("\n".join(rapor))
    return kod


def _ocr_sina(uyg, yol, gecici):
    """Taranmış sayfada OCR: anahtar kelimelerin en az %75'i tanınmalı; sonra Ctrl+F bulmalı,
    vurgu sayfanın içinde olmalı; aranabilir PDF'te metin olmalı."""
    with open(os.path.join(os.path.dirname(yol), "ocr_beklenen.txt"), encoding="utf-8") as f:
        beklenen = [k.strip() for k in f if k.strip()]
    im, olcek = ocr.sayfa_goruntusu(uyg.belge, 0)
    sonuc = ocr.esli_tani(im, olcek, "tur+eng", pdf=True)
    bulunan = [k for k in beklenen if k in sonuc.metin]
    if len(bulunan) < 0.75 * len(beklenen):
        raise RuntimeError("OCR zayıf: %d/%d kelime (%s) — metin: %r" % (len(bulunan), len(beklenen),
                                                                       ", ".join(set(beklenen) - set(bulunan)), sonuc.metin[:200]))
    ocr.belgeye_isle(uyg.belge, 0, sonuc)
    uyg.bul_ac()
    uyg.bul_degiskeni.set("tebligat")
    uyg.aramayi_baslat(senkron=True)
    uyg.kok.update()
    a = uyg._arama
    if not a or not a.sonuclar:
        raise RuntimeError("OCR sonrası arama bulamadı")
    px, py, pg, ph = uyg.yerlesim[0]
    ol = uyg.zoom * uyg.ekran_dpi / 72.0
    kut = [uyg._kutuyu_ekrana(0, k, ol) for k in a.kutular(uyg._arama_no, ol)]
    if not kut or not all(px <= k[0] and k[2] <= px + pg and py <= k[1] and k[3] <= py + ph for k in kut):
        raise RuntimeError("OCR vurgusu sayfanın dışında: %s" % kut)
    uyg.bul_kapat()
    hedef = os.path.join(gecici, os.path.basename(yol) + "-aranabilir.pdf")
    ocr.pdfleri_birlestir([sonuc.pdf], hedef)
    b = belgeler.ac(hedef)
    try:
        if "Tebligat" not in b.metin(0) and "tebligat" not in b.metin(0).lower():
            raise RuntimeError("aranabilir PDF'te metin yok")
    finally:
        b.kapat()
    uyg._ocr_ozet = "%d/%d kelime, güven %%%d" % (len(bulunan), len(beklenen), round(sonuc.guven or 0))


def _arsiv_beklenen(yol):
    """Arşivin yanındaki arsiv_beklenen.txt'de "ad belge_sayısı sayfa_sayısı" satırı varsa döndürür."""
    dosya = os.path.join(os.path.dirname(os.path.abspath(yol)), "arsiv_beklenen.txt")
    if not os.path.isfile(dosya):
        return None
    with open(dosya, encoding="utf-8") as f:
        for satir in f:
            p = satir.split()
            if len(p) >= 3 and p[0] == os.path.basename(yol):
                return int(p[1]), int(p[2])
    return None


def _cikarmayi_sina(uyg):
    """Kök arşivi klasöre çıkar (yapı korunarak ve düz); sayı, boyut ve hedef dışına kaçış denetimi.
    Ardından ağaçta ilk klasörü seçip yalnızca onu çıkar."""
    import shutil
    kok = uyg._arsivler[0]
    dosyalar = [g for g in kok.girisler if not g.klasor]
    ana = tempfile.mkdtemp(prefix="bg_cikar_sina_")
    try:
        for yapi in (True, False):
            hedef = os.path.join(ana, "hedef", "yapi" if yapi else "duz")
            is_ = cikar.CikarmaIsi([(kok, None, "")], hedef, yapiyi_koru=yapi)
            is_._calistir()
            if is_.durum["hata"]:
                raise RuntimeError("klasöre çıkarma: %s" % is_.durum["hata"])
            yazilan = [os.path.join(r, f) for r, _k, fs in os.walk(hedef) for f in fs]
            if len(yazilan) != len(dosyalar) or is_.durum["yazilan"] != len(dosyalar):
                raise RuntimeError("çıkarılan %d dosya, arşivde %d (yapı=%s)" % (len(yazilan), len(dosyalar), yapi))
            if [y for y in yazilan if not cikar.icinde_mi(hedef, y)]:
                raise RuntimeError("hedef klasörün dışına dosya yazıldı")
            if sorted(os.path.getsize(y) for y in yazilan) != sorted(g.boyut for g in dosyalar):
                raise RuntimeError("çıkarılan dosya boyutları arşivdekilerle tutmuyor")
        # Hedefin dışında hiçbir şey oluşmamalı (../../kacak.txt gibi)
        disari = [os.path.join(r, f) for r, _k, fs in os.walk(ana) for f in fs
                  if not cikar.icinde_mi(os.path.join(ana, "hedef"), os.path.join(r, f))]
        if disari:
            raise RuntimeError("hedef dışına yazılan: %s" % disari[:3])
        klasor = next((i for i in uyg.agac.get_children("") if uyg.dugumler.get(i, (0, 0, ""))[2] == "klasor"), None)
        if klasor:
            uyg.agac.selection_set(klasor)
            gruplar, n = uyg.secili_gruplar()
            hedef = os.path.join(ana, "secili")
            is_ = cikar.CikarmaIsi(gruplar, hedef)
            is_._calistir()
            yazilan = [f for r, _k, fs in os.walk(hedef) for f in fs]
            if is_.durum["hata"] or len(yazilan) != n or n == 0:
                raise RuntimeError("seçili klasör çıkarılamadı: %s, %d / %d" % (is_.durum["hata"], len(yazilan), n))
            uyg.agac.selection_remove(klasor)
    finally:
        shutil.rmtree(ana, ignore_errors=True)


def _arsivi_sina(kok, uyg, yol, sifre):
    """Arşivi panelde açar, iç içe arşivler dahil bütün belgeleri tek tek açar.
    Dönüş: (açılan belge, toplam sayfa)."""
    if not uyg.arsiv_ac(yol, sifre=sifre, sessiz=True):
        raise RuntimeError("arşiv açılamadı")
    kok.update()
    belge = sayfa = 0
    bekleyen = list(uyg.agac.get_children(""))
    while bekleyen:
        iid = bekleyen.pop(0)
        bilgi = uyg.dugumler.get(iid)
        tur = bilgi[2] if bilgi else None
        if tur == "arsiv":
            uyg.ic_arsivi_ac(iid, sifre=sifre, sessiz=True)
        if tur == "belge":
            uyg.agac.selection_set(iid)
            if not uyg.girisi_ac(iid, sessiz=True):
                raise RuntimeError("açılamadı: %s" % bilgi[1].yol)
            kok.update()
            if not uyg.cizilen:
                raise RuntimeError("çizilmedi: %s" % bilgi[1].yol)
            belge += 1
            sayfa += uyg.belge.sayfa_sayisi()
        bekleyen = list(uyg.agac.get_children(iid)) + bekleyen
    _cikarmayi_sina(uyg)
    # Toplu yazdırma işaretleri: her belge işaretli gelmeli; Hiçbiri / Tümü çalışmalı
    if len(uyg._isaretli) != belge:
        raise RuntimeError("işaretli belge %d, açılan belge %d" % (len(uyg._isaretli), belge))
    uyg.tumunu_isaretle(False)
    if uyg._isaretli:
        raise RuntimeError("Hiçbiri sonrası %d işaretli kaldı" % len(uyg._isaretli))
    uyg.tumunu_isaretle(True)
    if len(uyg._isaretli) != belge:
        raise RuntimeError("Tümü sonrası %d / %d işaretli" % (len(uyg._isaretli), belge))
    return belge, sayfa


def selftest(kok, uyg, dosyalar, rapor="selftest_raporu.txt", sifre=None):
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
        if arsiv.arsiv_mi(yol):
            try:
                bas = time.time()
                belge, sayfa = _arsivi_sina(kok, uyg, yol, sifre)
                beklenen = _arsiv_beklenen(yol)
                if beklenen and beklenen != (belge, sayfa):
                    raise RuntimeError("beklenen %d belge / %d sayfa, gelen %d / %d"
                                       % (beklenen[0], beklenen[1], belge, sayfa))
                if uyg.hatalar:
                    raise RuntimeError("; ".join(uyg.hatalar))
                satirlar.append("TAMAM  %-34s ARŞİV %3d belge %3d sayfa  %5.2f sn%s"
                                % (ad, belge, sayfa, time.time() - bas, "" if beklenen else "  (beklenen yok)"))
                uyg.arsivi_kapat()
            except Exception as e:
                hatalar += 1
                satirlar.append("HATA   %-34s %s" % (ad, e))
                satirlar.append("       " + traceback.format_exc().strip().replace("\n", "\n       "))
            continue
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
            # Bir sonraki belge, bu belgenin son sayfasındayken açılacak (eski yerleşim sızmasın)
            uyg.sayfaya_git(n - 1); bekle()
            hedef = os.path.join(gecici, os.path.splitext(ad)[0] + ".pdf")
            belgeler.pdf_olarak_kaydet(uyg.belge, hedef)
            kontrol = belgeler.ac(hedef)
            m = kontrol.sayfa_sayisi()
            kontrol.kapat()
            if m != n:
                raise RuntimeError("PDF'e çevirince sayfa sayısı değişti: %d -> %d" % (n, m))
            png = os.path.join(gecici, os.path.splitext(ad)[0] + ".png")
            belgeler.sayfa_resmi_kaydet(uyg.belge, 0, png, dpi=100)
            # Kırp: ilk sayfanın ortasındaki alan; sonuç kaydedilip yeniden açılabilmeli
            x, y, g, h = uyg.yerlesim[0]
            sonuc = uyg.kirp_uygula((x + g * 0.3, y + h * 0.3, x + g * 0.7, y + h * 0.6), 0, goster=False)
            if not sonuc or sonuc[0].width < 2 or sonuc[0].height < 2:
                raise RuntimeError("kırpma sonuç vermedi")
            kirpik = os.path.join(gecici, os.path.splitext(ad)[0] + "-kirp.png")
            araclar.kaydet(sonuc[0], kirpik)
            from PIL import Image as _I
            with _I.open(kirpik) as _k:
                if _k.size != sonuc[0].size:
                    raise RuntimeError("kırpılan dosya farklı boyutta kaydedildi")
            # Bul: belgenin kendi metninden bir kelime, bir de büyük harfle (Türkçe I kuralı)
            uyg.bul_ac()
            if arama.aranabilir_mi(uyg.belge):
                import re as _re
                kelimeler = [k for i in range(n) for k in _re.findall(r"[^\W\d_]{4,}", uyg.belge.metin(i))]
                if kelimeler:
                    for sorgu in (kelimeler[0], kelimeler[0].upper()):
                        uyg.bul_degiskeni.set(sorgu)
                        uyg.aramayi_baslat(senkron=True)
                        bekle()
                        a = uyg._arama
                        if not a or not a.sonuclar or uyg._arama_no < 0:
                            raise RuntimeError("bul: %r bulunamadı" % sorgu)
                        i = a.sonuclar[uyg._arama_no][0]
                        px, py, pg, ph = uyg.yerlesim[i]
                        ol = uyg.zoom * uyg.ekran_dpi / 72.0
                        kut = [uyg._kutuyu_ekrana(i, k, ol) for k in a.kutular(uyg._arama_no, ol)]
                        if not kut or not all(px - 1 <= k[0] and k[2] <= px + pg + 1 and py - 1 <= k[1] and k[3] <= py + ph + 1 for k in kut):
                            raise RuntimeError("bul: vurgu sayfanın dışında")
                        if not uyg.tuval.find_withtag("vurgu"):
                            raise RuntimeError("bul: vurgu çizilmedi")
            else:
                uyg.bul_degiskeni.set("deneme")
                uyg.aramayi_baslat(senkron=True)
                if "metin yok" not in uyg.bul_bilgi.cget("text"):
                    raise RuntimeError("bul: resimde 'metin yok' denmedi")
            uyg.bul_kapat()
            if ad.startswith("ocr_") and ocr.tesseract_yolu():
                _ocr_sina(uyg, yol, gecici)
            ekran = uyg.ekran_goruntusu(goster=False)
            if ekran is None or ekran.size != (uyg.tuval.winfo_width(), uyg.tuval.winfo_height()):
                raise RuntimeError("ekran görüntüsü boyutu tutmuyor")
            if sys.platform == "win32" and not getattr(uyg, "_pano_sinandi", False):
                araclar.panoya_kopyala(sonuc[0])
                if not araclar.panoda_resim_var_mi():
                    raise RuntimeError("panoya kopyalanan resim panoda yok")
                uyg._pano_sinandi = True
            if uyg.hatalar:
                raise RuntimeError("; ".join(uyg.hatalar))
            satirlar.append("TAMAM  %-34s %-5s %3d sayfa  %5.2f sn%s" % (ad, uyg.belge.tur, n, time.time() - bas,
                                                                    ("  OCR: " + uyg.__dict__.pop("_ocr_ozet")) if getattr(uyg, "_ocr_ozet", None) else ""))
        except Exception as e:
            hatalar += 1
            satirlar.append("HATA   %-34s %s" % (ad, e))
            satirlar.append("       " + traceback.format_exc().strip().replace("\n", "\n       "))
    # Asıl dosyanın üzerine kaydet: açık dosya (Windows kilidi) ile JPEG ve 1 bit G4 TIFF
    import shutil
    from PIL import Image as _I
    for kaynak in [d for d in dosyalar if os.path.basename(d) in ("resim_foto.jpg", "tiff_sikistirmasiz.tiff", "resim_1bit.bmp", "resim_seffaf.png")]:
        ad = "yerine_" + os.path.basename(kaynak)
        try:
            kopya = os.path.join(gecici, ad)
            shutil.copyfile(kaynak, kopya)
            with _I.open(kopya) as k0:
                once = (k0.format, k0.mode, k0.size, k0.info.get("compression"))
            if not uyg.yukle(kopya, sessiz=True):
                raise RuntimeError("açılamadı")
            if uyg.belge.sayfa_sayisi() != 1:
                satirlar.append("ATLANDI %-34s çok sayfalı (yerine kaydet yalnız tek sayfada)" % ad)
                continue
            boyut = uyg.asil_dosyaya_kaydet(kopya, (0.0, 0.0, 0.5, 1.0))
            with _I.open(kopya) as k1:
                sonra = (k1.format, k1.mode, k1.size, k1.info.get("compression"))
            if sonra[0] != once[0] or sonra[1] != once[1] or sonra[2] != boyut or abs(sonra[2][0] - once[2][0] / 2) > 1:
                raise RuntimeError("önce %s, sonra %s" % (once, sonra))
            if uyg.belge is None or uyg.belge.sayfa_sayisi() != 1:
                raise RuntimeError("kaydettikten sonra yeniden açılmadı")
            satirlar.append("TAMAM  %-34s yerine kaydet %s -> %s" % (ad, once[2], sonra[2]))
        except Exception as e:
            hatalar += 1
            satirlar.append("HATA   %-34s yerine kaydet: %s" % (ad, e))
    satirlar += ["", "Dosya: %d" % len(dosyalar), "HATALAR: %d" % hatalar]
    with open(rapor, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")
    belgeler._yaz("\n".join(satirlar))
    kok.after(50, uyg.kapat)
    return hatalar


def yazdir_testi(argv):
    """--yazdir-test <dosya> <yazıcı adı> <çıktı dosyası>: pencere açmadan yazdırır
    (Microsoft Print to PDF gibi dosyaya yazan yazıcılarla sınama için)."""
    rapor = ["%s %s - yazdırma sınaması" % (PROGRAM, belgeler.SURUM)]
    kod = 0
    try:
        if len(argv) < 3:
            raise RuntimeError("Kullanım: --yazdir-test <dosya> <yazıcı> <çıktı>")
        b = belgeler.ac(argv[0])
        try:
            n = yazici.dogrudan_yazdir(b, argv[1], belge_adi=b.ad, cikti=os.path.abspath(argv[2]))
        finally:
            b.kapat()
        rapor.append("YAZDIRILDI: %d sayfa -> %s" % (n, argv[2]))
    except Exception as e:
        kod = 1
        rapor.append("HATA: %s" % e)
        rapor.append(traceback.format_exc())
    with open("yazdir_raporu.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(rapor) + "\n")
    belgeler._yaz("\n".join(rapor))
    return kod


def toplu_yazdir_testi(argv):
    """--yazdir-toplu-test <arşiv> <yazıcı> <çıktı klasörü> [--sifre X]: arşivdeki bütün belgeleri
    (iç arşivler dahil) pencere açmadan tek seferde yazdırır; her belge klasöre ayrı dosya olarak düşer."""
    sifre = None
    if "--sifre" in argv:
        k = argv.index("--sifre")
        sifre = argv[k + 1] if k + 1 < len(argv) else ""
        argv = argv[:k] + argv[k + 2:]
    rapor = ["%s %s - toplu yazdırma sınaması" % (PROGRAM, belgeler.SURUM)]
    kod = 0
    import tkinter as tk
    kok = tk.Tk()
    kok.withdraw()
    uyg = Uygulama(kok)
    try:
        if len(argv) < 3:
            raise RuntimeError("Kullanım: --yazdir-toplu-test <arşiv> <yazıcı> <klasör> [--sifre X]")
        os.makedirs(argv[2], exist_ok=True)
        uyg.arsiv_ac(argv[0], sifre=sifre, sessiz=True)
        for iid, (_a, _g, tur) in list(uyg.dugumler.items()):
            if tur == "arsiv" and uyg._acilmamis_mi(iid):
                uyg.ic_arsivi_ac(iid, sifre=sifre, sessiz=True)
        sira = [b for b in uyg._alt_belgeler("") if b in uyg._isaretli]
        is_ = yazici.TopluYazdirma.yaziciyla(argv[1])
        n, sayfa, hatalar = uyg._toplu_bas(is_, sira, sessiz=True, sifre=sifre, cikti_klasoru=os.path.abspath(argv[2]))
        rapor.append("TOPLU: %d belge, %d sayfa, %d hata" % (n, sayfa, len(hatalar)))
        rapor += ["HATA: %s" % h for h in hatalar]
        if hatalar:
            kod = 1
    except Exception as e:
        kod = 1
        rapor.append("HATA: %s" % e)
        rapor.append(traceback.format_exc())
    finally:
        uyg.kapat()
    with open("toplu_yazdir_raporu.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(rapor) + "\n")
    belgeler._yaz("\n".join(rapor))
    return kod


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    kod = belgeler.cli(argv)
    if kod is not None:
        return kod
    if argv and argv[0] == "--yazdir-test":
        return yazdir_testi(argv[1:])
    if argv and argv[0] == "--yazdir-toplu-test":
        dpi_farkindaligi()
        return toplu_yazdir_testi(argv[1:])
    if argv and argv[0] in ("--ilisklendir", "--ilisklendirmeyi-kaldir"):
        return ilisklendirme_modu(argv)
    if argv and argv[0] == "--duzen-test":
        return duzen_testi(argv[1:])
    if argv and argv[0] == "--ocr":
        try:
            return ocr.metin_tanima_cli(argv[1:])
        except Exception as e:
            belgeler._yaz("HATA: %s" % e)
            with open("ocr_hata.txt", "w", encoding="utf-8") as f:
                f.write(traceback.format_exc())
            return 1
    yazdirilacak = None
    if argv and argv[0] == "--yazdir":
        yazdirilacak = [os.path.abspath(a) for a in argv[1:] if not a.startswith("--")]
        if not ana_kopya_mi():
            # Explorer birden çok dosya için programı ayrı ayrı başlatır: ilk açılana bırak
            kuyruga_yaz(yazdirilacak)
            return 0
        # Bizden önce davranan kopyaların bıraktığı dosyalar da bizim; yalnızca bayatları (2 dk) at
        yazdirilacak += kuyrugu_oku(eski_sil=True)

    dpi_farkindaligi()
    import tkinter as tk
    kok = tk.Tk()
    uyg = Uygulama(kok)

    if argv and argv[0] == "--selftest":
        dosyalar = argv[1:]
        sifre = None
        if "--sifre" in dosyalar:
            k = dosyalar.index("--sifre")
            sifre = dosyalar[k + 1] if k + 1 < len(dosyalar) else ""
            dosyalar = dosyalar[:k] + dosyalar[k + 2:]
        sonuc = {"hata": 0}

        def calistir():
            try:
                sonuc["hata"] = selftest(kok, uyg, dosyalar, sifre=sifre)
            except Exception:
                with open("selftest_raporu.txt", "w", encoding="utf-8") as f:
                    f.write(traceback.format_exc() + "\nHATALAR: 1\n")
                sonuc["hata"] = 1
                kok.destroy()

        kok.after(300, calistir)
        kok.mainloop()
        return 0 if sonuc["hata"] == 0 else 1

    if yazdirilacak is not None:
        kok.after(50, lambda: uyg.yazdir_toplama_baslat(yazdirilacak))
        kok.mainloop()
        return 0
    dosya = next((a for a in argv if not a.startswith("--")), None)
    if dosya:
        kok.after(100, lambda: uyg.arsiv_ac(dosya) if arsiv.arsiv_mi(dosya) else uyg.yukle(dosya))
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
