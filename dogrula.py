# -*- coding: utf-8 -*-
"""checksums.txt'deki SHA-256 değerlerini denetler (satır sonları LF'ye çevrilerek).
Dosyalar aktarılırken bozulduysa derleme en başta durur."""
import hashlib
import sys


def ozet(ad):
    with open(ad, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def main():
    hatali = 0
    with open("checksums.txt", encoding="utf-8") as f:
        satirlar = [s.split() for s in f if s.strip()]
    for beklenen, ad in satirlar:
        try:
            gercek = ozet(ad)
        except OSError as e:
            print("EKSIK   %s (%s)" % (ad, e))
            hatali += 1
            continue
        if gercek != beklenen:
            print("FARKLI  %s\n        beklenen %s\n        gelen    %s" % (ad, beklenen, gercek))
            hatali += 1
        else:
            print("TAMAM   %s" % ad)
    print("%d dosya, %d sorun" % (len(satirlar), hatali))
    return 1 if hatali else 0


if __name__ == "__main__":
    sys.exit(main())
