# -*- coding: utf-8 -*-
"""Doğrudan yazıcıya yazdırma (yalnızca Windows). Ara PDF oluşturulmaz.

Windows'un kendi yazdırma penceresi (PrintDlgEx) açılır: yazıcı, "Tümü / Geçerli sayfa /
Sayfalar: 1-3,5", kopya sayısı ve yazıcı tercihleri oradan seçilir. Her sayfa yazıcının
çözünürlüğünde (en fazla 300 dpi) çizilip GDI ile yazıcıya gönderilir. Sayfa kâğıda
sığdırılır, yatay sayfalar dikey kâğıtta kendiliğinden döndürülür.
"""
import ctypes
import sys

AZAMI_DPI = 300

if sys.platform == "win32":
    from ctypes import wintypes as w

    PD_ALLPAGES = 0x0
    PD_PAGENUMS = 0x2
    PD_NOSELECTION = 0x4
    PD_NOPAGENUMS = 0x8
    PD_NOCURRENTPAGE = 0x800000
    PD_COLLATE = 0x10
    PD_RETURNDC = 0x100
    PD_USEDEVMODECOPIESANDCOLLATE = 0x40000
    PD_CURRENTPAGE = 0x400000
    START_PAGE_GENERAL = 0xFFFFFFFF
    PD_RESULT_PRINT = 1

    HORZRES, VERTRES, LOGPIXELSX, LOGPIXELSY = 8, 10, 88, 90
    HALFTONE = 4

    class PRINTPAGERANGE(ctypes.Structure):
        _fields_ = [("nFromPage", w.DWORD), ("nToPage", w.DWORD)]

    class PRINTDLGEXW(ctypes.Structure):
        _fields_ = [
            ("lStructSize", w.DWORD), ("hwndOwner", w.HWND), ("hDevMode", w.HGLOBAL),
            ("hDevNames", w.HGLOBAL), ("hDC", w.HDC), ("Flags", w.DWORD), ("Flags2", w.DWORD),
            ("ExclusionFlags", w.DWORD), ("nPageRanges", w.DWORD), ("nMaxPageRanges", w.DWORD),
            ("lpPageRanges", ctypes.POINTER(PRINTPAGERANGE)), ("nMinPage", w.DWORD), ("nMaxPage", w.DWORD),
            ("nCopies", w.DWORD), ("hInstance", w.HINSTANCE), ("lpPrintTemplateName", w.LPCWSTR),
            ("lpCallback", ctypes.c_void_p), ("nPropertyPages", w.DWORD), ("lphPropertyPages", ctypes.c_void_p),
            ("nStartPage", w.DWORD), ("dwResultAction", w.DWORD),
        ]

    class DOCINFOW(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_int), ("lpszDocName", w.LPCWSTR), ("lpszOutput", w.LPCWSTR),
                    ("lpszDatatype", w.LPCWSTR), ("fwType", w.DWORD)]

    _comdlg = ctypes.WinDLL("comdlg32")
    _gdi = ctypes.WinDLL("gdi32")
    _k32 = ctypes.WinDLL("kernel32")
    _ole = ctypes.WinDLL("ole32")
    _user = ctypes.WinDLL("user32")

    _comdlg.PrintDlgExW.argtypes = [ctypes.POINTER(PRINTDLGEXW)]
    _comdlg.PrintDlgExW.restype = ctypes.c_long
    _comdlg.CommDlgExtendedError.restype = w.DWORD
    _gdi.CreateDCW.argtypes = [w.LPCWSTR, w.LPCWSTR, w.LPCWSTR, ctypes.c_void_p]
    _gdi.CreateDCW.restype = ctypes.c_void_p
    _gdi.StartDocW.argtypes = [ctypes.c_void_p, ctypes.POINTER(DOCINFOW)]
    _gdi.StartDocW.restype = ctypes.c_int
    for _ad in ("StartPage", "EndPage", "EndDoc", "AbortDoc"):
        getattr(_gdi, _ad).argtypes = [ctypes.c_void_p]
        getattr(_gdi, _ad).restype = ctypes.c_int
    _gdi.DeleteDC.argtypes = [ctypes.c_void_p]
    _gdi.GetDeviceCaps.argtypes = [ctypes.c_void_p, ctypes.c_int]
    _gdi.GetDeviceCaps.restype = ctypes.c_int
    _gdi.SetStretchBltMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
    _gdi.SetBrushOrgEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    _k32.GlobalFree.argtypes = [ctypes.c_void_p]
    _k32.GlobalFree.restype = ctypes.c_void_p
    _ole.CoInitializeEx.argtypes = [ctypes.c_void_p, w.DWORD]
    _user.GetAncestor.argtypes = [w.HWND, ctypes.c_uint]
    _user.GetAncestor.restype = w.HWND


class YazdirmaHatasi(Exception):
    pass


def destekleniyor():
    return sys.platform == "win32"


def _sayfalari_coz(pd, aralik, toplam, gecerli):
    if pd.Flags & PD_CURRENTPAGE:
        return [gecerli]
    if pd.Flags & PD_PAGENUMS:
        sayfalar = []
        for k in range(pd.nPageRanges):
            a, b = aralik[k].nFromPage, aralik[k].nToPage
            if a > b:
                a, b = b, a
            for s in range(max(1, a), min(toplam, b) + 1):
                sayfalar.append(s - 1)
        return sayfalar
    return list(range(toplam))


def pencere_kolu(tk_kok):
    """tkinter kök penceresinin Windows tanıtıcısı (üst düzey pencere)."""
    kol = int(tk_kok.wm_frame(), 16)
    ust = _user.GetAncestor(kol, 2)  # GA_ROOT
    return ust or kol


def pencereyle_yazdir(belge, gecerli, sahip_hwnd, belge_adi, ilerleme=None):
    """Windows yazdırma penceresini açar, seçilen sayfaları yazdırır.
    Dönüş: yazdırılan sayfa sayısı; vazgeçilirse 0."""
    toplam = belge.sayfa_sayisi()
    _ole.CoInitializeEx(None, 0x2)  # COINIT_APARTMENTTHREADED (PrintDlgEx bunu ister)
    aralik = (PRINTPAGERANGE * 10)()
    aralik[0].nFromPage, aralik[0].nToPage = 1, toplam
    pd = PRINTDLGEXW()
    pd.lStructSize = ctypes.sizeof(PRINTDLGEXW)
    pd.hwndOwner = sahip_hwnd
    pd.Flags = PD_RETURNDC | PD_NOSELECTION | PD_USEDEVMODECOPIESANDCOLLATE | PD_COLLATE
    pd.nPageRanges = 1
    pd.nMaxPageRanges = 10
    pd.lpPageRanges = ctypes.cast(aralik, ctypes.POINTER(PRINTPAGERANGE))
    pd.nMinPage = 1
    pd.nMaxPage = toplam
    pd.nCopies = 1
    pd.nStartPage = START_PAGE_GENERAL
    hr = _comdlg.PrintDlgExW(ctypes.byref(pd))
    try:
        if hr != 0:
            raise YazdirmaHatasi("Yazdırma penceresi açılamadı (hata 0x%08X, %d)."
                                 % (hr & 0xFFFFFFFF, _comdlg.CommDlgExtendedError()))
        if pd.dwResultAction != PD_RESULT_PRINT or not pd.hDC:
            if pd.hDC:
                _gdi.DeleteDC(pd.hDC)
            return 0
        sayfalar = _sayfalari_coz(pd, aralik, toplam, gecerli)
        if not sayfalar:
            _gdi.DeleteDC(pd.hDC)
            raise YazdirmaHatasi("Seçilen aralıkta sayfa yok (belgede %d sayfa var)." % toplam)
        kopya = max(1, pd.nCopies)
        try:
            return sayfalari_bas(pd.hDC, belge, sayfalar * kopya, belge_adi, ilerleme=ilerleme)
        finally:
            _gdi.DeleteDC(pd.hDC)
    finally:
        if pd.hDevMode:
            _k32.GlobalFree(pd.hDevMode)
        if pd.hDevNames:
            _k32.GlobalFree(pd.hDevNames)


class TopluYazdirma:
    """Birden çok belge için yazdırma penceresi bir kez açılır; seçilen yazıcıya her belge
    ayrı bir iş olarak (kuyrukta kendi adıyla) tüm sayfalarıyla gönderilir.
    Kullanım:  t = TopluYazdirma.pencereyle(hwnd, belge_sayisi)
               if t: try: t.bas(belge, ad) ... finally: t.kapat()"""

    def __init__(self, hdc, kopya, devmode=None, devnames=None):
        self.hdc = hdc
        self.kopya = max(1, kopya)
        self._devmode = devmode
        self._devnames = devnames

    @classmethod
    def pencereyle(cls, sahip_hwnd, belge_sayisi):
        _ole.CoInitializeEx(None, 0x2)
        pd = PRINTDLGEXW()
        pd.lStructSize = ctypes.sizeof(PRINTDLGEXW)
        pd.hwndOwner = sahip_hwnd
        # Sayfa aralığı ve "geçerli sayfa" kapalı: her belge tümüyle basılır
        pd.Flags = (PD_RETURNDC | PD_NOSELECTION | PD_NOPAGENUMS | PD_NOCURRENTPAGE
                    | PD_USEDEVMODECOPIESANDCOLLATE | PD_COLLATE)
        pd.nMinPage = 1
        pd.nMaxPage = max(1, belge_sayisi)
        pd.nCopies = 1
        pd.nStartPage = START_PAGE_GENERAL
        hr = _comdlg.PrintDlgExW(ctypes.byref(pd))
        if hr != 0:
            raise YazdirmaHatasi("Yazdırma penceresi açılamadı (hata 0x%08X, %d)."
                                 % (hr & 0xFFFFFFFF, _comdlg.CommDlgExtendedError()))
        if pd.dwResultAction != PD_RESULT_PRINT or not pd.hDC:
            if pd.hDC:
                _gdi.DeleteDC(pd.hDC)
            for h in (pd.hDevMode, pd.hDevNames):
                if h:
                    _k32.GlobalFree(h)
            return None
        return cls(pd.hDC, pd.nCopies, pd.hDevMode, pd.hDevNames)

    @classmethod
    def yaziciyla(cls, yazici_adi):
        """Pencere açmadan (sınama için)."""
        hdc = _gdi.CreateDCW("WINSPOOL", yazici_adi, None, None)
        if not hdc:
            raise YazdirmaHatasi("Yazıcı bulunamadı: %s" % yazici_adi)
        return cls(hdc, 1)

    def bas(self, belge, belge_adi, cikti=None, ilerleme=None):
        sayfalar = list(range(belge.sayfa_sayisi())) * self.kopya
        return sayfalari_bas(self.hdc, belge, sayfalar, belge_adi, cikti=cikti, ilerleme=ilerleme)

    def kapat(self):
        if self.hdc:
            _gdi.DeleteDC(self.hdc)
            self.hdc = None
        for h in (self._devmode, self._devnames):
            if h:
                _k32.GlobalFree(h)
        self._devmode = self._devnames = None


def dogrudan_yazdir(belge, yazici_adi, sayfalar=None, belge_adi="Belge", cikti=None, ilerleme=None):
    """Pencere açmadan adı verilen yazıcıya yazdırır (sınama ve komut satırı için).
    cikti verilirse yazıcı çıktısı o dosyaya yönlendirilir (ör. Microsoft Print to PDF)."""
    hdc = _gdi.CreateDCW("WINSPOOL", yazici_adi, None, None)
    if not hdc:
        raise YazdirmaHatasi("Yazıcı bulunamadı: %s" % yazici_adi)
    try:
        if sayfalar is None:
            sayfalar = list(range(belge.sayfa_sayisi()))
        return sayfalari_bas(hdc, belge, sayfalar, belge_adi, cikti=cikti, ilerleme=ilerleme)
    finally:
        _gdi.DeleteDC(hdc)


def sayfalari_bas(hdc, belge, sayfalar, belge_adi, cikti=None, ilerleme=None):
    from PIL import ImageWin
    pw = _gdi.GetDeviceCaps(hdc, HORZRES)
    ph = _gdi.GetDeviceCaps(hdc, VERTRES)
    dx = _gdi.GetDeviceCaps(hdc, LOGPIXELSX) or 300
    dy = _gdi.GetDeviceCaps(hdc, LOGPIXELSY) or 300
    if pw <= 0 or ph <= 0:
        raise YazdirmaHatasi("Yazıcının kâğıt boyutu okunamadı.")
    di = DOCINFOW()
    di.cbSize = ctypes.sizeof(DOCINFOW)
    di.lpszDocName = belge_adi[:200]
    di.lpszOutput = cikti
    if _gdi.StartDocW(hdc, ctypes.byref(di)) <= 0:
        raise YazdirmaHatasi("Yazdırma başlatılamadı. Yazıcı hazır olmayabilir ya da işlem iptal edildi.")
    bitti = False
    try:
        _gdi.SetStretchBltMode(hdc, HALFTONE)
        _gdi.SetBrushOrgEx(hdc, 0, 0, None)
        for n, i in enumerate(sayfalar):
            if ilerleme:
                ilerleme(n, len(sayfalar))
            g, y = belge.sayfa_boyutu(i)            # punto
            dondur = (g > y) != (pw > ph)
            if dondur:
                g, y = y, g
            # Kâğıda sığdır; küçük sayfayı büyütme (gerçek boyutunda bas)
            sigdir = min(pw / (g / 72.0 * dx), ph / (y / 72.0 * dy), 1.0)
            hedef_g = int(g / 72.0 * dx * sigdir)
            hedef_y = int(y / 72.0 * dy * sigdir)
            cizim_dpi = min(dx, AZAMI_DPI) * sigdir
            im = belge.goruntu(i, cizim_dpi / 72.0)
            if dondur:
                im = im.rotate(90, expand=True)
            if im.mode != "RGB":
                im = im.convert("RGB")
            x0 = (pw - hedef_g) // 2
            y0 = (ph - hedef_y) // 2
            if _gdi.StartPage(hdc) <= 0:
                raise YazdirmaHatasi("Sayfa %d yazıcıya gönderilemedi." % (i + 1))
            ImageWin.Dib(im).draw(hdc, (x0, y0, x0 + hedef_g, y0 + hedef_y))
            if _gdi.EndPage(hdc) <= 0:
                raise YazdirmaHatasi("Sayfa %d yazıcıya gönderilemedi." % (i + 1))
        if ilerleme:
            ilerleme(len(sayfalar), len(sayfalar))
        _gdi.EndDoc(hdc)
        bitti = True
    finally:
        if not bitti:
            _gdi.AbortDoc(hdc)
    return len(sayfalar)


# ----------------------------------------------------------------------------------------------
# Yazıcı listesi, yazıcı ayarları (DEVMODE) ve hazır kâğıt görüntülerini basma.
# Kendi yazdırma penceremiz (baski.py) bunları kullanır: kâğıt başına birden çok sayfa ve
# önizleme Windows'un kendi penceresinde olmadığı için düzeni biz kurup yazıcıya veriyoruz.
# ----------------------------------------------------------------------------------------------
if sys.platform == "win32":
    _ws = ctypes.WinDLL("winspool.drv")
    _ws.EnumPrintersW.argtypes = [w.DWORD, w.LPWSTR, w.DWORD, ctypes.c_void_p, w.DWORD,
                                  ctypes.POINTER(w.DWORD), ctypes.POINTER(w.DWORD)]
    _ws.GetDefaultPrinterW.argtypes = [w.LPWSTR, ctypes.POINTER(w.DWORD)]
    _ws.OpenPrinterW.argtypes = [w.LPWSTR, ctypes.POINTER(w.HANDLE), ctypes.c_void_p]
    _ws.ClosePrinter.argtypes = [w.HANDLE]
    _ws.DocumentPropertiesW.argtypes = [w.HWND, w.HANDLE, w.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, w.DWORD]
    _ws.DocumentPropertiesW.restype = ctypes.c_long
    _gdi.CreateICW.argtypes = [w.LPWSTR, w.LPWSTR, w.LPWSTR, ctypes.c_void_p]
    _gdi.CreateICW.restype = ctypes.c_void_p

    class PRINTER_INFO_4W(ctypes.Structure):
        _fields_ = [("pPrinterName", w.LPWSTR), ("pServerName", w.LPWSTR), ("Attributes", w.DWORD)]

    DM_OUT_BUFFER, DM_IN_PROMPT, DM_IN_BUFFER = 2, 4, 8
    DM_ORIENTATION, DM_COPIES = 0x1, 0x100
    _DM_FIELDS, _DM_ORIENTATION, _DM_COPIES = 72, 76, 86          # DEVMODEW içindeki konumlar
    PHYSICALWIDTH, PHYSICALHEIGHT, PHYSICALOFFSETX, PHYSICALOFFSETY = 110, 111, 112, 113


def yazicilari_listele():
    """(yazıcı adları, varsayılan yazıcı adı). Windows dışında boş liste."""
    if sys.platform != "win32":
        return [], None
    bayrak = 2 | 4   # PRINTER_ENUM_LOCAL | PRINTER_ENUM_CONNECTIONS
    gerek, adet = w.DWORD(0), w.DWORD(0)
    _ws.EnumPrintersW(bayrak, None, 4, None, 0, ctypes.byref(gerek), ctypes.byref(adet))
    adlar = []
    if gerek.value:
        tampon = ctypes.create_string_buffer(gerek.value)
        if _ws.EnumPrintersW(bayrak, None, 4, tampon, gerek.value, ctypes.byref(gerek), ctypes.byref(adet)):
            dizi = ctypes.cast(tampon, ctypes.POINTER(PRINTER_INFO_4W))
            adlar = [dizi[i].pPrinterName for i in range(adet.value) if dizi[i].pPrinterName]
    boy = w.DWORD(0)
    _ws.GetDefaultPrinterW(None, ctypes.byref(boy))
    varsayilan = None
    if boy.value:
        b = ctypes.create_unicode_buffer(boy.value)
        if _ws.GetDefaultPrinterW(b, ctypes.byref(boy)):
            varsayilan = b.value
    return adlar, varsayilan


class YaziciAyari:
    """Bir yazıcının ayarları (DEVMODE baytları) ve kâğıt bilgisi."""

    def __init__(self, ad):
        self.ad = ad
        self.devmode = None
        h = w.HANDLE()
        if not _ws.OpenPrinterW(ad, ctypes.byref(h), None):
            raise YazdirmaHatasi("Yazıcı açılamadı: %s" % ad)
        try:
            boy = _ws.DocumentPropertiesW(None, h, ad, None, None, 0)
            if boy <= 0:
                raise YazdirmaHatasi("Yazıcı ayarları okunamadı: %s" % ad)
            tampon = ctypes.create_string_buffer(boy)
            if _ws.DocumentPropertiesW(None, h, ad, tampon, None, DM_OUT_BUFFER) < 0:
                raise YazdirmaHatasi("Yazıcı ayarları okunamadı: %s" % ad)
            self.devmode = tampon
        finally:
            _ws.ClosePrinter(h)

    def _alan(self, konum, bicim):
        return __import__("struct").unpack_from(bicim, self.devmode.raw, konum)[0]

    def _yaz(self, konum, bicim, deger):
        __import__("struct").pack_into(bicim, self.devmode, konum, deger)

    @property
    def yatay(self):
        return self._alan(_DM_ORIENTATION, "<h") == 2

    def yon_ayarla(self, yatay):
        self._yaz(_DM_ORIENTATION, "<h", 2 if yatay else 1)
        self._yaz(_DM_FIELDS, "<I", self._alan(_DM_FIELDS, "<I") | DM_ORIENTATION)
        self._dogrula()

    def _kopya_bir(self):
        # Kopyaları biz basıyoruz; sürücü de çoğaltmasın
        self._yaz(_DM_COPIES, "<h", 1)
        self._yaz(_DM_FIELDS, "<I", self._alan(_DM_FIELDS, "<I") | DM_COPIES)

    def _dogrula(self, hwnd=None, pencere=False):
        h = w.HANDLE()
        if not _ws.OpenPrinterW(self.ad, ctypes.byref(h), None):
            return False
        try:
            mod = DM_IN_BUFFER | DM_OUT_BUFFER | (DM_IN_PROMPT if pencere else 0)
            sonuc = _ws.DocumentPropertiesW(hwnd, h, self.ad, self.devmode, self.devmode, mod)
            return sonuc == 1   # IDOK
        finally:
            _ws.ClosePrinter(h)

    def ayar_penceresi(self, hwnd):
        """Yazıcı sürücüsünün kendi ayar penceresi (kâğıt boyutu, kalite, tepsi…). Tamam'a basılırsa True."""
        return self._dogrula(hwnd, pencere=True)

    def kagit(self):
        """(basılabilir alan genişlik, yükseklik piksel; dpi x, y; kâğıt mm genişlik, yükseklik)."""
        ic = _gdi.CreateICW("WINSPOOL", self.ad, None, self.devmode)
        if not ic:
            raise YazdirmaHatasi("Yazıcı bilgisi alınamadı: %s" % self.ad)
        try:
            c = lambda k: _gdi.GetDeviceCaps(ic, k)  # noqa: E731
            dx, dy = c(LOGPIXELSX) or 300, c(LOGPIXELSY) or 300
            return (c(HORZRES), c(VERTRES), dx, dy,
                    c(PHYSICALWIDTH) * 25.4 / dx, c(PHYSICALHEIGHT) * 25.4 / dy,
                    c(PHYSICALOFFSETX) * 25.4 / dx, c(PHYSICALOFFSETY) * 25.4 / dy)
        finally:
            _gdi.DeleteDC(ic)

    def kagitlari_bas(self, kagit_sayisi, kagit_ciz, belge_adi, kopya=1, cikti=None, ilerleme=None):
        """kagit_ciz(k, (genişlik, yükseklik) piksel, dpi) -> PIL.Image; her kâğıt basılabilir alanın tamamına çizilir."""
        from PIL import ImageWin
        self._kopya_bir()
        hdc = _gdi.CreateDCW("WINSPOOL", self.ad, None, self.devmode)
        if not hdc:
            raise YazdirmaHatasi("Yazıcıya bağlanılamadı: %s" % self.ad)
        try:
            pw, ph = _gdi.GetDeviceCaps(hdc, HORZRES), _gdi.GetDeviceCaps(hdc, VERTRES)
            dpi = _gdi.GetDeviceCaps(hdc, LOGPIXELSX) or 300
            # Bellek için en fazla 300 dpi'lik görüntü hazırlanır, yazıcı kendi çözünürlüğüne büyütür
            oran = min(1.0, AZAMI_DPI / float(dpi))
            hedef = (max(1, int(pw * oran)), max(1, int(ph * oran)))
            di = DOCINFOW()
            di.cbSize = ctypes.sizeof(DOCINFOW)
            di.lpszDocName = belge_adi[:200]
            di.lpszOutput = cikti
            if _gdi.StartDocW(hdc, ctypes.byref(di)) <= 0:
                raise YazdirmaHatasi("Yazdırma başlatılamadı. Yazıcı hazır olmayabilir ya da işlem iptal edildi.")
            bitti = False
            try:
                _gdi.SetStretchBltMode(hdc, HALFTONE)
                _gdi.SetBrushOrgEx(hdc, 0, 0, None)
                toplam = kagit_sayisi * max(1, kopya)
                n = 0
                for _k in range(max(1, kopya)):
                    for k in range(kagit_sayisi):
                        if ilerleme:
                            ilerleme(n, toplam)
                        im = kagit_ciz(k, hedef, dpi * oran)
                        if _gdi.StartPage(hdc) <= 0:
                            raise YazdirmaHatasi("Kâğıt %d yazıcıya gönderilemedi." % (k + 1))
                        ImageWin.Dib(im.convert("RGB")).draw(hdc, (0, 0, pw, ph))
                        if _gdi.EndPage(hdc) <= 0:
                            raise YazdirmaHatasi("Kâğıt %d yazıcıya gönderilemedi." % (k + 1))
                        n += 1
                if ilerleme:
                    ilerleme(toplam, toplam)
                _gdi.EndDoc(hdc)
                bitti = True
            finally:
                if not bitti:
                    _gdi.AbortDoc(hdc)
            return toplam
        finally:
            _gdi.DeleteDC(hdc)
