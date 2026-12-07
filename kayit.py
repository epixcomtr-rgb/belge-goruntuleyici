# -*- coding: utf-8 -*-
"""Windows dosya ilişkilendirmesi ve sağ tık "Belge Görüntüleyici ile yazdır" menüsü.

Yalnızca bu kullanıcı için (HKCU) yazılır; yönetici izni gerekmez. Başka programların
varsayılanlığına dokunulmaz:
- .udf, .tif, .tiff: çift tıklayınca Belge Görüntüleyici açar.
- PDF, resimler, ZIP/RAR/7z: "Birlikte aç" listesine eklenir.
- Her uzantının kendi ProgID'si ve ikonu var (sol altta PDF, RAR, ZIP… etiketi): Belge
  Görüntüleyici bunların varsayılan programı yapılsa da türler ikonlarından ayırt edilir.
- Hepsine sağ tıkta "Belge Görüntüleyici ile yazdır" (SystemFileAssociations altında; dosyanın
  kendi programı ne olursa olsun görünür). Birden çok dosya seçilince hepsi tek yazdırma
  penceresinde toplanır.
Windows 11'de bu menü "Daha fazla seçenek göster" (Shift+F10) altında görünür.
"""
import os
import sys

PROGID = "BelgeGoruntuleyici.Belge"          # eski sürümlerin tek ProgID'si (geriye uyum)
# Her uzantı kendi ProgID'si ve ikonuyla kaydedilir: PDF, RAR… ikonlarda ayırt edilsin
TURLER = {
    ".pdf": ("pdf", "PDF belgesi"), ".udf": ("udf", "UYAP UDF belgesi"),
    ".tif": ("tif", "TIFF resmi"), ".tiff": ("tif", "TIFF resmi"),
    ".jpg": ("jpg", "JPEG resmi"), ".jpeg": ("jpg", "JPEG resmi"), ".png": ("png", "PNG resmi"),
    ".bmp": ("bmp", "BMP resmi"), ".gif": ("gif", "GIF resmi"), ".webp": ("webp", "WebP resmi"),
    ".zip": ("zip", "ZIP arşivi"), ".rar": ("rar", "RAR arşivi"), ".7z": ("7z", "7z arşivi"),
}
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
    """Explorer'a ilişkilendirmenin değiştiğini söyle; ikon önbelleği de tazelensin."""
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)   # SHCNE_ASSOCCHANGED
    except Exception:
        pass
    try:
        import subprocess
        subprocess.run(["ie4uinit.exe", "-show"], timeout=20, creationflags=0x08000000,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def kullanici_secimi(uz):
    """Windows'un "her zaman bu uygulamayla aç" seçimi (UserChoice ProgId) ya da None.
    Bu değer karma ile korunur; programlar değiştiremez, yalnızca okunur."""
    return _oku(r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts" + "\\" + uz + r"\UserChoice",
                "ProgId")


def eski_secimler():
    """Varsayılanı eski (türsüz) kayda bağlı uzantılar: bunlarda ikon türe göre değişmez,
    kullanıcının bir kez "Birlikte aç → Belge Görüntüleyici → Her zaman" demesi gerekir."""
    eski = (PROGID.lower(), r"applications\belgegoruntuleyici.exe")
    return [uz for uz in TURLER if (kullanici_secimi(uz) or "").lower() in eski]


def tur_progid(uz):
    return "BelgeGoruntuleyici." + TURLER[uz][0].upper()


def ikon_klasoru():
    """İkonların kalıcı yeri. Tek exe her açılışta geçici klasöre açıldığı için ikonlar
    oradan gösterilemez; kullanıcının yerel uygulama verisine kopyalanır."""
    taban = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(taban, "BelgeGoruntuleyici", "ikonlar")


def _ikonlari_kopyala():
    import shutil
    kaynak = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "ikonlar")
    hedef = ikon_klasoru()
    os.makedirs(hedef, exist_ok=True)
    if os.path.isdir(kaynak):
        for ad in os.listdir(kaynak):
            if ad.lower().endswith(".ico"):
                shutil.copyfile(os.path.join(kaynak, ad), os.path.join(hedef, ad))
    return hedef


def ilisklendir(exe=None):
    exe = exe or exe_yolu()
    if not exe:
        raise RuntimeError("İlişkilendirme yalnızca derlenmiş BelgeGoruntuleyici.exe ile yapılabilir.")
    simge = '"%s",0' % exe
    ikonlar = _ikonlari_kopyala()
    # Eski tek ProgID: geriye uyum için yerinde kalır (eski "her zaman" seçimleri bozulmasın),
    # ama "Birlikte aç" listesinden çıkarılır; yerine türe özel ProgID'ler girer.
    _yaz(KOK + "\\" + PROGID, "Belge")
    _yaz(KOK + "\\" + PROGID + r"\DefaultIcon", simge)
    _yaz(KOK + "\\" + PROGID + r"\shell\open\command", _komut(exe))
    # Eski sürümlerin "Applications" kaydı: bir uzantının varsayılanı ona bağlıysa silinmez
    # (silinirse Windows o ilişkilendirmeyi sıfırlar); değilse kaldırılır ki "Birlikte aç"
    # listesinde program iki kez görünmesin ve türe özel ProgID seçilsin.
    eski = eski_secimler()
    if not any((kullanici_secimi(uz) or "").lower() == r"applications\belgegoruntuleyici.exe" for uz in TURLER):
        _agac_sil(KOK + r"\Applications\BelgeGoruntuleyici.exe")
    for uz, (tur, ad) in TURLER.items():
        progid = tur_progid(uz)
        ikon = os.path.join(ikonlar, tur + ".ico")
        _yaz(KOK + "\\" + progid, ad)
        _yaz(KOK + "\\" + progid, ad, "FriendlyTypeName")
        _yaz(KOK + "\\" + progid + r"\DefaultIcon", ikon if os.path.isfile(ikon) else simge)
        _yaz(KOK + "\\" + progid + r"\shell\open", "Belge Görüntüleyici ile aç")
        _yaz(KOK + "\\" + progid + r"\shell\open\command", _komut(exe))
        _deger_sil(KOK + "\\" + uz + r"\OpenWithProgids", PROGID)
        _yaz_bos(KOK + "\\" + uz + r"\OpenWithProgids", progid)
    for uz in VARSAYILAN:
        _yaz(KOK + "\\" + uz, tur_progid(uz))
    for uz in YAZDIR:
        fiil = KOK + r"\SystemFileAssociations" + "\\" + uz + r"\shell" + "\\" + FIIL
        _yaz(fiil, FIIL_METNI)
        _yaz(fiil, FIIL_METNI, "MUIVerb")
        _yaz(fiil, simge, "Icon")
        # 15'ten çok dosya seçilince de menüde kalsın; her dosya için program çalışır, ilk açılan toplar
        _yaz(fiil, "Document", "MultiSelectModel")
        _yaz(fiil + r"\command", _komut(exe, "--yazdir"))
    _bildir()
    return eski


def kaldir():
    import shutil
    for uz in VARSAYILAN:
        if _oku(KOK + "\\" + uz) in (PROGID, tur_progid(uz)):
            _deger_sil(KOK + "\\" + uz, "")
    for uz in YAZDIR:
        _deger_sil(KOK + "\\" + uz + r"\OpenWithProgids", PROGID)
        _deger_sil(KOK + "\\" + uz + r"\OpenWithProgids", tur_progid(uz))
        _agac_sil(KOK + r"\SystemFileAssociations" + "\\" + uz + r"\shell" + "\\" + FIIL)
    for progid in {tur_progid(uz) for uz in TURLER} | {PROGID}:
        _agac_sil(KOK + "\\" + progid)
    _agac_sil(KOK + r"\Applications\BelgeGoruntuleyici.exe")
    shutil.rmtree(os.path.dirname(ikon_klasoru()), ignore_errors=True)
    _bildir()


def durum():
    """Sınama için: kayıtlı yazdır komutları {uzantı: komut}."""
    return {uz: _oku(KOK + r"\SystemFileAssociations" + "\\" + uz + r"\shell" + "\\" + FIIL + r"\command")
            for uz in YAZDIR}
