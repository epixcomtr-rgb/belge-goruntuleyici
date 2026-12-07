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
