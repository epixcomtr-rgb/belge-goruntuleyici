# -*- coding: utf-8 -*-
"""PyInstaller için Windows sürüm bilgisi dosyası üretir: python surum_bilgisi.py 1.4.0 surum.txt
Windows "Birlikte aç" listesinde ve Görev Yöneticisi'nde program "Belge Görüntüleyici" adıyla görünür."""
import sys

surum = sys.argv[1]
parca = tuple(int(p) for p in (surum.split(".") + ["0", "0", "0"])[:4])
metin = """VSVersionInfo(
  ffi=FixedFileInfo(filevers=%(p)r, prodvers=%(p)r, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('041F04B0', [
      StringStruct('CompanyName', 'Epix'),
      StringStruct('FileDescription', 'Belge Görüntüleyici'),
      StringStruct('FileVersion', '%(s)s'),
      StringStruct('InternalName', 'BelgeGoruntuleyici'),
      StringStruct('LegalCopyright', 'Epix - www.epix.tr'),
      StringStruct('OriginalFilename', 'BelgeGoruntuleyici.exe'),
      StringStruct('ProductName', 'Belge Görüntüleyici'),
      StringStruct('ProductVersion', '%(s)s')])]),
    VarFileInfo([VarStruct('Translation', [0x041F, 1200])])
  ]
)
""" % {"p": parca, "s": surum}
with open(sys.argv[2], "w", encoding="utf-8") as f:
    f.write(metin)
print(sys.argv[2])
