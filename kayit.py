# -*- coding: utf-8 -*-
"""Windows dosya ilişkilendirmesi ve sağ tık "Belge Görüntüleyici ile yazdır" menüsü.

Yalnızca bu kullanıcı için (HKCU) yazılır; yönetici izni gerekmez. Başka programların
varsayılanlığına dokunulmaz:
- .udf, .tif, .tiff: çift tıklayınca Belge Görüntüleyici açar.
- PDF, resimler, ZIP/RAR/7z: "Birlikte aç" listesine eklenir.
- Hepsine sağ tıkta "Belge Görüntüleyici ile yazdır" (SystemFileAssociations altında; dosyanın
  kendi programı ne olursa olsun görünür). Birden çok dosya seçilince hepsi tek yazdırma
  penceresinde toplanır.
Windows 11'de bu menü "Daha fazla seçenek göster" (Shift+F10) altında görünür.
"""
import os
import sys

PROGID = "BelgeGoruntuleyici.Belge"
FIIL = "BelgeGoruntuleyici.Yazdir"
FIIL_METNI = "Belge Görüntüleyici ile yazdır"
VARSAYILAN = (".udf", ".tif", ".tiff")
BIRLIKTE_AC = (".pdf", ".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp", ".zip", ".rar", ".7z")
YAZDIR = VARSAYILAN + BIRLIKTE_AC
KOK = r"Software\Classes"


def exe_yolu():
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return None


def _komut(exe, *ek):
    return '"%s" %s"%%1"' % (exe, "".join(e + " " for e in ek))


def _yaz(yol, deger, ad=""):
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, yol, 0, winreg.KEY_WRITE) as k:
        winreg.SetValueEx(k, ad, 0, winreg.REG_SZ, deger)


def _yaz_bos(yol, ad):
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, yol, 0, winreg.KEY_WRITE) as k:
        winreg.SetValueEx(k, ad, 0, winreg.REG_NONE, b"")


def _oku(yol, ad=""):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, yol) as k:
            return winreg.QueryValueEx(k, ad)[0]
    except OSError:
        return None


def _agac_sil(yol):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, yol, 0, winreg.KEY_READ | winreg.KEY_WRITE) as k:
            while True:
                try:
                    alt = winreg.EnumKey(k, 0)
                except OSError:
                    break
                _agac_sil(yol + "\\" + alt)
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, yol)
    except OSError:
        pass


def _deger_sil(yol, ad):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, yol, 0, winreg.KEY_WRITE) as k:
            winreg.DeleteValue(k, ad)
    except OSError:
        pass


def _bildir():
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)   # SHCNE_ASSOCCHANGED
    except Exception:
        pass


def ilisklendir(exe=None):
    exe = exe or exe_yolu()
    if not exe:
        raise RuntimeError("İlişkilendirme yalnızca derlenmiş BelgeGoruntuleyici.exe ile yapılabilir.")
    simge = '"%s",0' % exe
    _yaz(KOK + "\\" + PROGID, "Belge")
    _yaz(KOK + "\\" + PROGID + r"\DefaultIcon", simge)
    _yaz(KOK + "\\" + PROGID + r"\shell\open\command", _komut(exe))
    _yaz(KOK + r"\Applications\BelgeGoruntuleyici.exe\shell\open\command", _komut(exe))
    _yaz(KOK + r"\Applications\BelgeGoruntuleyici.exe", "Belge Görüntüleyici", "FriendlyAppName")
    for uz in VARSAYILAN:
        _yaz(KOK + "\\" + uz, PROGID)
    for uz in YAZDIR:
        _yaz_bos(KOK + "\\" + uz + r"\OpenWithProgids", PROGID)
    for uz in YAZDIR:
        fiil = KOK + r"\SystemFileAssociations" + "\\" + uz + r"\shell" + "\\" + FIIL
        _yaz(fiil, FIIL_METNI)
        _yaz(fiil, FIIL_METNI, "MUIVerb")
        _yaz(fiil, simge, "Icon")
        # 15'ten çok dosya seçilince de menüde kalsın; her dosya için program çalışır, ilk açılan toplar
        _yaz(fiil, "Document", "MultiSelectModel")
        _yaz(fiil + r"\command", _komut(exe, "--yazdir"))
    _bildir()
    return exe


def kaldir():
    for uz in VARSAYILAN:
        if _oku(KOK + "\\" + uz) == PROGID:
            _deger_sil(KOK + "\\" + uz, "")
    for uz in YAZDIR:
        _deger_sil(KOK + "\\" + uz + r"\OpenWithProgids", PROGID)
        _agac_sil(KOK + r"\SystemFileAssociations" + "\\" + uz + r"\shell" + "\\" + FIIL)
    _agac_sil(KOK + "\\" + PROGID)
    _agac_sil(KOK + r"\Applications\BelgeGoruntuleyici.exe")
    _bildir()


def durum():
    """Sınama için: kayıtlı yazdır komutları {uzantı: komut}."""
    return {uz: _oku(KOK + r"\SystemFileAssociations" + "\\" + uz + r"\shell" + "\\" + FIIL + r"\command")
            for uz in YAZDIR}
