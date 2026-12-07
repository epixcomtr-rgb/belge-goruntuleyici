# -*- coding: utf-8 -*-
"""Yazdırma düzeni ve önizlemeli yazdırma penceresi.

- Kâğıt başına 1, 2 (yan yana), 4 (2×2), 6 ya da 9 sayfa
- Kâğıt yönü (otomatik / dikey / yatay), sayfayı sığdır ya da kâğıdı doldur
- Kenar boşluğu, çerçeve, sayfaları kâğıda göre kendiliğinden döndürme
- Bütün sayfaları ya da önizlemede tıklanan tek sayfayı 90° döndürme
- Sayfa aralığı (tümü / geçerli sayfa / "1-3, 5"), kopya sayısı, dosya sırası
Önizleme ve baskı aynı kagit_ciz() ile çizilir; ekranda görülen kâğıda çıkanla aynıdır.
Hedef bir Windows yazıcısı ya da "PDF olarak kaydet" olabilir.
"""
import os
import re

from PIL import Image, ImageDraw

import yazici

PDF_HEDEFI = "PDF olarak kaydet"
SAYFA_BASINA = (1, 2, 4, 6, 9)
A4_MM = (210.0, 297.0)
PDF_DPI = 200


# ---------------------------------------------------------------------------------- kaynaklar
class Kaynak:
    """Yazdırılacak bir dosya. ac() belgeyi döndürür; kapat_gerek=False ise belge başkasınındır."""

    def __init__(self, ad, acici, kapat_gerek=True):
        self.ad = ad
        self._acici = acici
        self.kapat_gerek = kapat_gerek
        self.belge = None
        self.hata = None

    def ac(self):
        if self.belge is None and self.hata is None:
            try:
                self.belge = self._acici()
                if self.belge is None:
                    self.hata = "açılmadı"
            except Exception as e:
                self.hata = str(e)
        return self.belge

    def kapat(self):
        if self.belge is not None and self.kapat_gerek:
            try:
                self.belge.kapat()
            except Exception:
                pass
        self.belge = None


# ---------------------------------------------------------------------------------- düzen
class Ayar:
    def __init__(self):
        self.sayfa_basina = 1
        self.yon = "otomatik"          # "otomatik" | "dikey" | "yatay"
        self.doldur = False            # False: sayfayı sığdır, True: kâğıdı doldur (kenarlar kırpılır)
        self.kenar_mm = 5.0
        self.bosluk_mm = 4.0
        self.otomatik_dondur = True
        self.cerceve = False


def izgara(n, yatay):
    """Kâğıt başına n sayfa için (sütun, satır)."""
    dikey = {1: (1, 1), 2: (1, 2), 4: (2, 2), 6: (2, 3), 9: (3, 3)}
    c, r = dikey.get(n, (1, 1))
    return (r, c) if yatay else (c, r)


def kagit_yatay_mi(ayar, ilk_sayfa_yatay):
    if ayar.yon == "dikey":
        return False
    if ayar.yon == "yatay":
        return True
    # Otomatik: 2 sayfa yan yana yatay kâğıda, 1 sayfa kendi yönüne, diğerleri dikey kâğıda
    if ayar.sayfa_basina == 2:
        return True
    if ayar.sayfa_basina == 1:
        return ilk_sayfa_yatay
    return False


def sayfa_araligi_coz(metin, toplam):
    """ "1-3, 5, 8-" -> [0, 1, 2, 4, 7, …]. Geçersizse ValueError."""
    sonuc = []
    for parca in re.split(r"[,;\s]+", metin.strip()):
        if not parca:
            continue
        m = re.fullmatch(r"(\d*)\s*-\s*(\d*)", parca)
        if m:
            a = int(m.group(1)) if m.group(1) else 1
            b = int(m.group(2)) if m.group(2) else toplam
        elif parca.isdigit():
            a = b = int(parca)
        else:
            raise ValueError("Anlaşılmadı: “%s”" % parca)
        if a > b:
            a, b = b, a
        for s in range(max(1, a), min(toplam, b) + 1):
            sonuc.append(s - 1)
    if not sonuc:
        raise ValueError("Aralıkta sayfa yok (toplam %d sayfa)." % toplam)
    return sonuc


def kagit_ciz(boyut, mm_basina_px, kenar_px, ogeler, ayar, sayfa_getir, isaret=None):
    """Bir kâğıt görüntüsü çizer.
    boyut: (gen, yük) piksel; kenar_px: (sol, üst, sağ, alt);
    ogeler: [(belge, sayfa_no, ek_dönüş_derece_saat_yönü), ...] en fazla ayar.sayfa_basina tane;
    sayfa_getir(belge, sayfa_no, ölçek) -> PIL.Image (ölçek: punto başına piksel).
    isaret: verilirse her hücrenin dikdörtgeni [(x0, y0, x1, y1), ...] bu listeye eklenir."""
    W, H = boyut
    kagit = Image.new("RGB", (W, H), (255, 255, 255))
    c, r = izgara(ayar.sayfa_basina, W > H)
    bos = ayar.bosluk_mm * mm_basina_px if ayar.sayfa_basina > 1 else 0
    x0, y0 = kenar_px[0], kenar_px[1]
    aw = max(1.0, W - kenar_px[0] - kenar_px[2])
    ah = max(1.0, H - kenar_px[1] - kenar_px[3])
    cw = max(1.0, (aw - bos * (c - 1)) / c)
    ch = max(1.0, (ah - bos * (r - 1)) / r)
    ciz = ImageDraw.Draw(kagit)
    for k, (belge, i, ek) in enumerate(ogeler[:c * r]):
        hx = x0 + (k % c) * (cw + bos)
        hy = y0 + (k // c) * (ch + bos)
        if isaret is not None:
            isaret.append((hx, hy, hx + cw, hy + ch))
        g, y = belge.sayfa_boyutu(i)
        # Kendiliğinden döndürme sayfanın asıl yönüne göre karar verir; kullanıcının
        # döndürmesi bunun üstüne eklenir (tıklayınca sayfa her zaman 90° döner)
        oto = 90 if (ayar.otomatik_dondur and abs(g - y) > 1 and (g > y) != (cw > ch)) else 0
        don = (oto + ek) % 360
        if don in (90, 270):
            g, y = y, g
        s = max(cw / g, ch / y) if ayar.doldur else min(cw / g, ch / y)
        hedef = (max(1, int(round(g * s))), max(1, int(round(y * s))))
        try:
            im = sayfa_getir(belge, i, s)
            if don:
                im = im.rotate(-don, expand=True)
            if im.size != hedef:
                im = im.resize(hedef, Image.LANCZOS)
            if im.mode != "RGB":
                im = im.convert("RGB")
        except Exception as e:
            im = Image.new("RGB", hedef, (250, 235, 235))
            ImageDraw.Draw(im).text((10, 10), "Sayfa çizilemedi:\n%s" % e, fill=(160, 0, 30))
        if ayar.doldur:
            sol = (im.width - cw) / 2.0
            ust = (im.height - ch) / 2.0
            im = im.crop((int(sol), int(ust), int(sol) + int(cw), int(ust) + int(ch)))
        px = int(round(hx + (cw - im.width) / 2.0))
        py = int(round(hy + (ch - im.height) / 2.0))
        kagit.paste(im, (px, py))
        if ayar.cerceve:
            ciz.rectangle([px, py, px + im.width - 1, py + im.height - 1], outline=(110, 110, 110),
                          width=max(1, int(mm_basina_px * 0.2)))
    return kagit


# ---------------------------------------------------------------------------------- baskı işi
class BaskiIsi:
    """Kaynakları sayfa listesine çevirir, kâğıtlara böler, hedefe basar."""

    def __init__(self, kaynaklar):
        self.kaynaklar = list(kaynaklar)
        self.ayar = Ayar()
        self.donus = {}              # (kaynak sırası, sayfa) -> ek dönüş (saat yönü)
        self.genel_donus = 0
        self.secim = None            # None: tümü; yoksa genel sayfa sırası listesi
        self._onbellek = {}

    def ac(self):
        for k in self.kaynaklar:
            k.ac()

    def kapat(self):
        for k in self.kaynaklar:
            k.kapat()
        self._onbellek.clear()

    def tum_sayfalar(self):
        """[(kaynak sırası, belge, sayfa)] — açılamayan kaynaklar atlanır."""
        liste = []
        for n, k in enumerate(self.kaynaklar):
            if k.belge is None:
                continue
            for i in range(k.belge.sayfa_sayisi()):
                liste.append((n, k.belge, i))
        return liste

    def ogeler(self):
        tum = self.tum_sayfalar()
        secilen = tum if self.secim is None else [tum[s] for s in self.secim if s < len(tum)]
        return [(b, i, (self.genel_donus + self.donus.get((n, i), 0)) % 360, n) for n, b, i in secilen]

    def kagit_sayisi(self):
        n = len(self.ogeler())
        return (n + self.ayar.sayfa_basina - 1) // self.ayar.sayfa_basina

    def kagit_ogeleri(self, k):
        s = self.ayar.sayfa_basina
        return self.ogeler()[k * s:(k + 1) * s]

    def kagit_yatay(self):
        og = self.ogeler()
        ilk_yatay = False
        if og:
            g, y = og[0][0].sayfa_boyutu(og[0][1])
            if og[0][2] in (90, 270):
                g, y = y, g
            ilk_yatay = g > y
        return kagit_yatay_mi(self.ayar, ilk_yatay)

    def sayfa_getir(self, belge, i, olcek):
        """Önizleme için küçük ölçekli sayfaları önbellekte tutar."""
        if olcek > 1.2:
            return belge.goruntu(i, olcek)
        anahtar = (id(belge), i, round(olcek, 3))
        if anahtar not in self._onbellek:
            if len(self._onbellek) > 120:
                self._onbellek.clear()
            self._onbellek[anahtar] = belge.goruntu(i, olcek)
        return self._onbellek[anahtar]

    def ciz(self, k, boyut, mm_px, kenar_px, isaret=None):
        og = [(b, i, d) for b, i, d, _n in self.kagit_ogeleri(k)]
        return kagit_ciz(boyut, mm_px, kenar_px, og, self.ayar, self.sayfa_getir, isaret)

    def pdf_kaydet(self, hedef, kopya=1, ilerleme=None):
        """Düzeni A4 PDF olarak kaydeder."""
        yatay = self.kagit_yatay()
        gmm, ymm = (A4_MM[1], A4_MM[0]) if yatay else A4_MM
        mm_px = PDF_DPI / 25.4
        boyut = (int(gmm * mm_px), int(ymm * mm_px))
        kenar = int(self.ayar.kenar_mm * mm_px)
        toplam = self.kagit_sayisi() * max(1, kopya)
        kagitlar = []
        for _c in range(max(1, kopya)):
            for k in range(self.kagit_sayisi()):
                if ilerleme:
                    ilerleme(len(kagitlar), toplam)
                kagitlar.append(self.ciz(k, boyut, mm_px, (kenar,) * 4))
        if not kagitlar:
            raise ValueError("Yazdırılacak sayfa yok.")
        gecici = hedef + ".yaziliyor"
        kagitlar[0].save(gecici, "PDF", resolution=PDF_DPI, save_all=True, append_images=kagitlar[1:],
                         title="Belge Görüntüleyici", creator="Belge Görüntüleyici")
        os.replace(gecici, hedef)
        if ilerleme:
            ilerleme(toplam, toplam)
        return toplam

    def yaziciya_bas(self, ayar_yazici, belge_adi, kopya=1, cikti=None, ilerleme=None):
        """ayar_yazici: yazici.YaziciAyari (yönü kâğıda göre ayarlanmış olmalı)."""
        _pw, _ph, dx, _dy, _gmm, _ymm, ox, oy = ayar_yazici.kagit()

        def ciz(k, boyut, dpi):
            mm_px = dpi / 25.4
            # Kenar boşluğu kâğıt kenarından ölçülür; yazıcının basamadığı şerit düşülür
            kx = max(0, int((self.ayar.kenar_mm - ox) * mm_px))
            ky = max(0, int((self.ayar.kenar_mm - oy) * mm_px))
            return self.ciz(k, boyut, mm_px, (kx, ky, kx, ky))
        return ayar_yazici.kagitlari_bas(self.kagit_sayisi(), ciz, belge_adi, kopya=kopya, cikti=cikti,
                                         ilerleme=ilerleme)


# ---------------------------------------------------------------------------------- pencere
class YazdirmaPenceresi:
    """Önizlemeli yazdırma penceresi. Kapanınca kaynakları kapatır."""

    def __init__(self, kok, kaynaklar, baslik="Yazdır", gecerli=None, olcek=1.0, durum=None):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.ttk = tk, ttk
        self.kok = kok
        self.olcek = olcek
        self.durum_cubugu = durum
        self.gecerli = gecerli          # genel sayfa sırası (görüntüleyicide açık sayfa) ya da None
        self.is_ = BaskiIsi(kaynaklar)
        self.kagit_no = 0
        self._hucreler = []
        self._foto = None
        self._yazici_ayarlari = {}
        self._ciziliyor = None
        self.basildi = False

        self.p = tk.Toplevel(kok)
        self.p.title(baslik)
        self.p.transient(kok)
        self.p.minsize(int(860 * min(olcek, 1.3)), int(600 * min(olcek, 1.3)))
        self.p.geometry("%dx%d" % (int(1040 * min(olcek, 1.3)), int(720 * min(olcek, 1.3))))
        self.p.protocol("WM_DELETE_WINDOW", self.kapat)
        self.p.configure(cursor="watch")
        self.p.update_idletasks()
        self.is_.ac()
        self.p.configure(cursor="")
        self._kur()
        self._kaynak_listesi()
        self.yeniden()
        self.p.grab_set()
        self.p.focus_set()

    # -------------------------------------------------------------- arayüz
    def _kur(self):
        tk, ttk = self.tk, self.ttk
        govde = ttk.Frame(self.p, padding=10)
        govde.pack(fill="both", expand=True)
        sag = ttk.Frame(govde, width=int(330 * self.olcek))
        sag.pack(side="right", fill="y", padx=(12, 0))
        sag.pack_propagate(False)
        sol = ttk.Frame(govde)
        sol.pack(side="left", fill="both", expand=True)

        # Önizleme
        self.tuval = tk.Canvas(sol, background="#5b6270", highlightthickness=0)
        self.tuval.pack(fill="both", expand=True)
        self.tuval.bind("<Configure>", lambda e: self._ertele())
        self.tuval.bind("<Button-1>", self._onizleme_tik)
        gez = ttk.Frame(sol)
        gez.pack(fill="x", pady=(8, 0))
        ttk.Button(gez, text="◀", width=3, command=lambda: self._kagida_git(-1)).pack(side="left")
        self.kagit_etiketi = ttk.Label(gez, text="", width=18, anchor="center")
        self.kagit_etiketi.pack(side="left", padx=6)
        ttk.Button(gez, text="▶", width=3, command=lambda: self._kagida_git(1)).pack(side="left")
        ttk.Label(gez, text="İpucu: önizlemede bir sayfaya tıklayınca yalnızca o sayfa döner.",
                  foreground="#666").pack(side="right")

        # Ayarlar (sağ)
        def baslik(metin):
            ttk.Label(sag, text=metin, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 3))

        baslik("Yazıcı")
        satir = ttk.Frame(sag)
        satir.pack(fill="x")
        adlar, varsayilan = yazici.yazicilari_listele()
        self.yazicilar = adlar + [PDF_HEDEFI]
        self.yazici_degiskeni = tk.StringVar(value=varsayilan if varsayilan in adlar else (adlar[0] if adlar else PDF_HEDEFI))
        kutu = ttk.Combobox(satir, textvariable=self.yazici_degiskeni, values=self.yazicilar, state="readonly")
        kutu.pack(side="left", fill="x", expand=True)
        kutu.bind("<<ComboboxSelected>>", lambda e: self._yazici_degisti())
        self.ozellik_dugmesi = ttk.Button(sag, text="Yazıcı ayarları…  (kâğıt, kalite)", command=self._yazici_ozellikleri)
        self.ozellik_dugmesi.pack(fill="x", pady=(4, 0))
        satir = ttk.Frame(sag)
        satir.pack(fill="x", pady=(6, 0))
        ttk.Label(satir, text="Kopya:").pack(side="left")
        self.kopya = tk.IntVar(value=1)
        ttk.Spinbox(satir, from_=1, to=99, width=5, textvariable=self.kopya).pack(side="left", padx=6)

        baslik("Sayfalar")
        self.secim_turu = tk.StringVar(value="tumu")
        ttk.Radiobutton(sag, text="Tümü", value="tumu", variable=self.secim_turu, command=self.yeniden).pack(anchor="w")
        if self.gecerli is not None:
            ttk.Radiobutton(sag, text="Geçerli sayfa (%d)" % (self.gecerli + 1), value="gecerli",
                            variable=self.secim_turu, command=self.yeniden).pack(anchor="w")
        satir = ttk.Frame(sag)
        satir.pack(fill="x")
        ttk.Radiobutton(satir, text="Sayfalar:", value="aralik", variable=self.secim_turu,
                        command=self.yeniden).pack(side="left")
        self.aralik = tk.StringVar(value="")
        giris = ttk.Entry(satir, textvariable=self.aralik, width=14)
        giris.pack(side="left", padx=4, fill="x", expand=True)
        giris.bind("<KeyRelease>", lambda e: (self.secim_turu.set("aralik"), self._ertele()))
        ttk.Label(sag, text="Örnek: 1-3, 5", foreground="#777").pack(anchor="w", padx=(22, 0))

        baslik("Kâğıt başına sayfa")
        satir = ttk.Frame(sag)
        satir.pack(fill="x")
        self.sayfa_basina = tk.IntVar(value=1)
        for n in SAYFA_BASINA:
            ttk.Radiobutton(satir, text=str(n), value=n, variable=self.sayfa_basina,
                            command=self.yeniden, style="Toolbutton", width=3).pack(side="left", padx=1)
        ttk.Label(sag, text="2 = yan yana, 4 = 2×2, 6 = 2×3, 9 = 3×3", foreground="#777").pack(anchor="w")

        baslik("Kâğıt yönü")
        satir = ttk.Frame(sag)
        satir.pack(fill="x")
        self.yon = tk.StringVar(value="otomatik")
        for deger, metin in (("otomatik", "Otomatik"), ("dikey", "Dikey"), ("yatay", "Yatay")):
            ttk.Radiobutton(satir, text=metin, value=deger, variable=self.yon, command=self.yeniden).pack(side="left", padx=(0, 8))

        baslik("Yerleşim")
        self.doldur = tk.BooleanVar(value=False)
        ttk.Radiobutton(sag, text="Sayfayı kâğıda sığdır", value=False, variable=self.doldur, command=self.yeniden).pack(anchor="w")
        ttk.Radiobutton(sag, text="Kâğıdı doldur (kenarlar kırpılır)", value=True, variable=self.doldur, command=self.yeniden).pack(anchor="w")
        satir = ttk.Frame(sag)
        satir.pack(fill="x", pady=(4, 0))
        ttk.Label(satir, text="Kenar boşluğu:").pack(side="left")
        self.kenar = tk.StringVar(value="Dar (5 mm)")
        k = ttk.Combobox(satir, textvariable=self.kenar, state="readonly", width=14,
                         values=["Yok", "Dar (5 mm)", "Normal (10 mm)", "Geniş (20 mm)"])
        k.pack(side="left", padx=6)
        k.bind("<<ComboboxSelected>>", lambda e: self.yeniden())
        self.oto_dondur = tk.BooleanVar(value=True)
        ttk.Checkbutton(sag, text="Sayfaları kâğıda göre kendiliğinden döndür", variable=self.oto_dondur,
                        command=self.yeniden).pack(anchor="w", pady=(4, 0))
        self.cerceve = tk.BooleanVar(value=False)
        ttk.Checkbutton(sag, text="Sayfaların çevresine çerçeve çiz", variable=self.cerceve,
                        command=self.yeniden).pack(anchor="w")

        baslik("Döndür")
        satir = ttk.Frame(sag)
        satir.pack(fill="x")
        ttk.Button(satir, text="⟲ Sola", command=lambda: self._hepsini_dondur(-90)).pack(side="left", fill="x", expand=True)
        ttk.Button(satir, text="⟳ Sağa", command=lambda: self._hepsini_dondur(90)).pack(side="left", fill="x", expand=True, padx=(4, 0))
        ttk.Button(satir, text="Sıfırla", command=self._donusleri_sifirla).pack(side="left", padx=(4, 0))

        # Alt: düğmeler
        alt = ttk.Frame(sag)
        alt.pack(side="bottom", fill="x", pady=(10, 0))
        self.bilgi = ttk.Label(alt, text="", foreground="#0f766e", wraplength=int(320 * self.olcek))
        self.bilgi.pack(fill="x", pady=(0, 6))
        satir = ttk.Frame(alt)
        satir.pack(fill="x")
        ttk.Button(satir, text="Vazgeç", command=self.kapat).pack(side="left", fill="x", expand=True)
        self.yazdir_dugmesi = ttk.Button(satir, text="Yazdır", command=self.yazdir)
        self.yazdir_dugmesi.pack(side="left", fill="x", expand=True, padx=(6, 0))

        # Dosyalar (birden çok dosya varsa sıralanabilir liste)
        self.liste_cercevesi = ttk.Frame(sag)
        self.liste_cercevesi.pack(side="bottom", fill="both", expand=True)
        self.p.bind("<Escape>", lambda e: self.kapat())
        self.p.bind("<Prior>", lambda e: self._kagida_git(-1))
        self.p.bind("<Next>", lambda e: self._kagida_git(1))
        self._yazici_degisti(yeniden=False)

    def _kaynak_listesi(self):
        tk, ttk = self.tk, self.ttk
        for c in self.liste_cercevesi.winfo_children():
            c.destroy()
        if len(self.is_.kaynaklar) < 2:
            return
        ttk.Label(self.liste_cercevesi, text="Dosyalar (%d)" % len(self.is_.kaynaklar),
                  font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 3))
        satir = ttk.Frame(self.liste_cercevesi)
        satir.pack(fill="both", expand=True)
        self.liste = tk.Listbox(satir, height=5, activestyle="none", exportselection=False)
        self.liste.pack(side="left", fill="both", expand=True)
        dug = ttk.Frame(satir)
        dug.pack(side="left", fill="y", padx=(4, 0))
        ttk.Button(dug, text="▲", width=3, command=lambda: self._kaynak_tasi(-1)).pack()
        ttk.Button(dug, text="▼", width=3, command=lambda: self._kaynak_tasi(1)).pack(pady=2)
        ttk.Button(dug, text="✕", width=3, command=self._kaynak_cikar).pack()
        self._liste_doldur()

    def _liste_doldur(self, secili=None):
        if not hasattr(self, "liste") or not self.liste.winfo_exists():
            return
        self.liste.delete(0, "end")
        for k in self.is_.kaynaklar:
            if k.belge is not None:
                self.liste.insert("end", "%s  (%d sayfa)" % (k.ad, k.belge.sayfa_sayisi()))
            else:
                self.liste.insert("end", "%s  — açılamadı" % k.ad)
                self.liste.itemconfigure("end", foreground="#b00020")
        if secili is not None:
            self.liste.selection_set(secili)
            self.liste.see(secili)

    def _kaynak_tasi(self, yon):
        sec = self.liste.curselection()
        if not sec:
            return
        i = sec[0]
        j = i + yon
        if not 0 <= j < len(self.is_.kaynaklar):
            return
        k = self.is_.kaynaklar
        k[i], k[j] = k[j], k[i]
        # Tek sayfa dönüşleri kaynak sırasına bağlı: yer değiştir
        d = self.is_.donus
        yeni = {}
        for (n, s), v in d.items():
            yeni[(j if n == i else i if n == j else n, s)] = v
        self.is_.donus = yeni
        self._liste_doldur(j)
        self.yeniden()

    def _kaynak_cikar(self):
        sec = self.liste.curselection()
        if not sec or len(self.is_.kaynaklar) < 2:
            return
        i = sec[0]
        self.is_.kaynaklar.pop(i).kapat()
        self.is_.donus = {((n - 1 if n > i else n), s): v for (n, s), v in self.is_.donus.items() if n != i}
        self._liste_doldur(min(i, len(self.is_.kaynaklar) - 1))
        self.yeniden()

    # -------------------------------------------------------------- yazıcı
    def _hedef_pdf_mi(self):
        return self.yazici_degiskeni.get() == PDF_HEDEFI

    def _yazici_ayari(self):
        ad = self.yazici_degiskeni.get()
        if ad == PDF_HEDEFI:
            return None
        if ad not in self._yazici_ayarlari:
            self._yazici_ayarlari[ad] = yazici.YaziciAyari(ad)
        return self._yazici_ayarlari[ad]

    def _yazici_degisti(self, yeniden=True):
        self.ozellik_dugmesi.state(["disabled"] if self._hedef_pdf_mi() or not yazici.destekleniyor() else ["!disabled"])
        if not self._hedef_pdf_mi():
            try:
                self._yazici_ayari()
            except Exception as e:
                self.bilgi.configure(text="Yazıcıya ulaşılamadı: %s" % e, foreground="#b00020")
        if yeniden:
            self.yeniden()

    def _yazici_ozellikleri(self):
        try:
            a = self._yazici_ayari()
            if a is None:
                return
            a.yon_ayarla(self.is_.kagit_yatay())
            if a.ayar_penceresi(yazici.pencere_kolu(self.p)):
                # Kullanıcı sürücüde yönü değiştirdiyse bizim seçim de onu izlesin
                istenen = "yatay" if a.yatay else "dikey"
                if istenen != ("yatay" if self.is_.kagit_yatay() else "dikey"):
                    self.yon.set(istenen)
                self.yeniden()
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Yazdır", "Yazıcı ayarları açılamadı.\n\n%s" % e, parent=self.p)

    def _kagit_bilgisi(self, yatay):
        """(kâğıt mm genişlik, yükseklik, basılamayan şerit mm x, y)."""
        a = None
        try:
            a = self._yazici_ayari()
        except Exception:
            a = None
        if a is not None:
            try:
                a.yon_ayarla(yatay)
                _pw, _ph, _dx, _dy, gmm, ymm, ox, oy = a.kagit()
                if gmm > 0 and ymm > 0:
                    return gmm, ymm, ox, oy
            except Exception:
                pass
        g, y = (A4_MM[1], A4_MM[0]) if yatay else A4_MM
        return g, y, 0.0, 0.0

    # -------------------------------------------------------------- ayarlar ve önizleme
    def _ayarlari_al(self):
        a = self.is_.ayar
        a.sayfa_basina = int(self.sayfa_basina.get())
        a.yon = self.yon.get()
        a.doldur = bool(self.doldur.get())
        a.kenar_mm = {"Yok": 0.0, "Dar (5 mm)": 5.0, "Normal (10 mm)": 10.0, "Geniş (20 mm)": 20.0}.get(self.kenar.get(), 5.0)
        a.otomatik_dondur = bool(self.oto_dondur.get())
        a.cerceve = bool(self.cerceve.get())
        toplam = len(self.is_.tum_sayfalar())
        tur = self.secim_turu.get()
        hata = None
        if tur == "tumu":
            self.is_.secim = None
        elif tur == "gecerli" and self.gecerli is not None:
            self.is_.secim = [self.gecerli]
        else:
            try:
                self.is_.secim = sayfa_araligi_coz(self.aralik.get(), toplam) if self.aralik.get().strip() else None
            except ValueError as e:
                self.is_.secim = None
                hata = str(e)
        return hata

    def _ertele(self):
        if self._ciziliyor is not None:
            try:
                self.p.after_cancel(self._ciziliyor)
            except Exception:
                pass
        self._ciziliyor = self.p.after(120, self.yeniden)

    def yeniden(self):
        self._ciziliyor = None
        hata = self._ayarlari_al()
        n_kagit = self.is_.kagit_sayisi()
        self.kagit_no = max(0, min(self.kagit_no, n_kagit - 1))
        n_sayfa = len(self.is_.ogeler())
        acilamayan = [k.ad for k in self.is_.kaynaklar if k.belge is None]
        if hata:
            self.bilgi.configure(text=hata, foreground="#b00020")
        elif not n_sayfa:
            self.bilgi.configure(text="Yazdırılacak sayfa yok.", foreground="#b00020")
        else:
            ek = ("  Açılamayan: %s" % ", ".join(acilamayan[:3])) if acilamayan else ""
            self.bilgi.configure(text="%d sayfa → %d kâğıt%s%s" % (
                n_sayfa, n_kagit, (" × %d kopya" % self.kopya.get()) if self._kopya() > 1 else "", ek),
                foreground="#b00020" if acilamayan else "#0f766e")
        self.yazdir_dugmesi.state(["!disabled"] if n_sayfa and not hata else ["disabled"])
        self.yazdir_dugmesi.configure(text="PDF olarak kaydet…" if self._hedef_pdf_mi() else "Yazdır")
        self.kagit_etiketi.configure(text="Kâğıt %d / %d" % (self.kagit_no + 1 if n_kagit else 0, n_kagit))
        self._onizle()

    def _kopya(self):
        try:
            return max(1, min(99, int(self.kopya.get())))
        except Exception:
            return 1

    def _onizle(self):
        t = self.tuval
        t.delete("all")
        self._hucreler = []
        W, H = max(50, t.winfo_width()), max(50, t.winfo_height())
        if not self.is_.kagit_sayisi():
            return
        yatay = self.is_.kagit_yatay()
        gmm, ymm, ox, oy = self._kagit_bilgisi(yatay)
        mm_px = min((W - 40) / gmm, (H - 40) / ymm)
        boyut = (max(1, int(gmm * mm_px)), max(1, int(ymm * mm_px)))
        kx = int(max(self.is_.ayar.kenar_mm, ox) * mm_px)
        ky = int(max(self.is_.ayar.kenar_mm, oy) * mm_px)
        hucre = []
        im = self.is_.ciz(self.kagit_no, boyut, mm_px, (kx, ky, kx, ky), isaret=hucre)
        from PIL import ImageTk
        self._foto = ImageTk.PhotoImage(im)
        x0, y0 = (W - boyut[0]) // 2, (H - boyut[1]) // 2
        t.create_rectangle(x0 + 4, y0 + 4, x0 + boyut[0] + 4, y0 + boyut[1] + 4, fill="#3f4550", outline="")
        t.create_image(x0, y0, image=self._foto, anchor="nw")
        # Yazıcının basamadığı şeridi ve kenar boşluğunu kesik çizgiyle göster
        t.create_rectangle(x0 + kx, y0 + ky, x0 + boyut[0] - kx, y0 + boyut[1] - ky, outline="#9aa3ad", dash=(3, 3))
        ogeler = self.is_.kagit_ogeleri(self.kagit_no)
        for (a, b, c, d), og in zip(hucre, ogeler):
            self._hucreler.append(((x0 + a, y0 + b, x0 + c, y0 + d), og))

    def _kagida_git(self, yon):
        n = self.is_.kagit_sayisi()
        if n:
            self.kagit_no = max(0, min(n - 1, self.kagit_no + yon))
            self.yeniden()

    def _onizleme_tik(self, olay):
        for (a, b, c, d), (_belge, i, _don, n) in self._hucreler:
            if a <= olay.x <= c and b <= olay.y <= d:
                self.is_.donus[(n, i)] = (self.is_.donus.get((n, i), 0) + 90) % 360
                self.yeniden()
                return

    def _hepsini_dondur(self, derece):
        self.is_.genel_donus = (self.is_.genel_donus + derece) % 360
        self.yeniden()

    def _donusleri_sifirla(self):
        self.is_.genel_donus = 0
        self.is_.donus.clear()
        self.yeniden()

    # -------------------------------------------------------------- yazdır / kapat
    def _ilerleme(self, n, toplam):
        metin = "Hazırlanıyor: kâğıt %d / %d…" % (min(n + 1, toplam), toplam) if n < toplam else "Gönderildi: %d kâğıt." % toplam
        self.bilgi.configure(text=metin, foreground="#0f766e")
        if self.durum_cubugu is not None:
            self.durum_cubugu.configure(text=metin)
        self.p.update()

    def yazdir(self):
        from tkinter import filedialog, messagebox
        if self._ayarlari_al() or not self.is_.kagit_sayisi():
            return
        kopya = self._kopya()
        ad = self.is_.kaynaklar[0].ad if len(self.is_.kaynaklar) == 1 else "%d belge" % len(self.is_.kaynaklar)
        self.yazdir_dugmesi.state(["disabled"])
        self.p.configure(cursor="watch")
        try:
            if self._hedef_pdf_mi():
                hedef = filedialog.asksaveasfilename(parent=self.p, title="PDF olarak kaydet", defaultextension=".pdf",
                                                     initialfile=os.path.splitext(ad)[0] + "-baski.pdf",
                                                     filetypes=[("PDF", "*.pdf")])
                if not hedef:
                    return
                n = self.is_.pdf_kaydet(hedef, kopya=kopya, ilerleme=self._ilerleme)
                metin = "%d kâğıtlık PDF kaydedildi: %s" % (n, hedef)
            else:
                a = self._yazici_ayari()
                a.yon_ayarla(self.is_.kagit_yatay())
                n = self.is_.yaziciya_bas(a, ad, kopya=kopya, ilerleme=self._ilerleme)
                metin = "%d kâğıt yazıcıya gönderildi (%s)." % (n, a.ad)
            if self.durum_cubugu is not None:
                self.durum_cubugu.configure(text=metin)
            self.basildi = True
            self.kapat()
        except Exception as e:
            messagebox.showerror("Yazdır", "Yazdırılamadı.\n\n%s" % e, parent=self.p)
        finally:
            if self.p.winfo_exists():
                self.p.configure(cursor="")
                self.yeniden()

    def kaynak_ekle(self, kaynaklar):
        """Pencere açıkken gelen dosyalar (Explorer'da birden çok dosya seçilince)."""
        for k in kaynaklar:
            k.ac()
            self.is_.kaynaklar.append(k)
        self._kaynak_listesi()
        self.yeniden()

    def kapat(self):
        try:
            self.p.grab_release()
        except Exception:
            pass
        self.is_.kapat()
        if self.p.winfo_exists():
            self.p.destroy()

    def bekle(self):
        self.kok.wait_window(self.p)
        return self.basildi
