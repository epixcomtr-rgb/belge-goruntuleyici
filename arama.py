# -*- coding: utf-8 -*-
"""Belge içinde metin arama (PDF ve UDF). Büyük/küçük harf duyarsız aramada I, ı, İ, i aynı
harf sayılır: "asliye" "ASLİYE"yi, "ılık" "ILIK"ı, "LINE" "line"ı bulur. Satır sonları boşluk sayılır.
Taranmış resimlerde (TIFF, JPG…) metin yoktur; bunu söyler."""


def _harf(c, harf_duyarli):
    if c in "\r\n\t\x00\xa0":
        return " "
    if harf_duyarli:
        return c
    # Türkçe I sorunu: I, ı, İ, i aynı harf sayılır. Böylece "asliye" "ASLİYE"yi,
    # "LINE" de İngilizce "line"ı bulur (Türkçe kuralla "LINE" "lıne" olurdu).
    if c in "IıİiÎî":
        return "i"
    k = c.lower()
    return k if len(k) == 1 else c


def duzle(metin, harf_duyarli=False):
    """Uzunluğu koruyarak arama için düzler (dizinler sayfadaki karakterlerle eşleşsin)."""
    return "".join(_harf(c, harf_duyarli) for c in metin)


def sorguyu_duzle(sorgu, harf_duyarli=False):
    return " ".join(duzle(sorgu, harf_duyarli).split())


def aranabilir_mi(belge):
    return hasattr(belge, "metin") and hasattr(belge, "metin_kutulari")


class Arama:
    """Sayfa sayfa ilerleyen arama. adim() her çağrıda birkaç sayfa tarar (arayüz donmasın)."""

    def __init__(self, belge, sorgu, harf_duyarli=False):
        self.belge = belge
        self.sorgu = sorguyu_duzle(sorgu, harf_duyarli)
        self.harf_duyarli = harf_duyarli
        self.sonuclar = []          # (sayfa, başlangıç, uzunluk)
        self.sayfa = 0
        self.metin_var = False
        self.bitti = not self.sorgu or not aranabilir_mi(belge)
        self._kutular = {}

    def adim(self, sayfa_sayisi=8):
        if not aranabilir_mi(self.belge) or not self.sorgu:
            self.bitti = True
            return True
        n = self.belge.sayfa_sayisi()
        son = min(n, self.sayfa + sayfa_sayisi)
        for i in range(self.sayfa, son):
            ham = self.belge.metin(i)
            if ham.strip():
                self.metin_var = True
            metin = duzle(ham, self.harf_duyarli)
            k = metin.find(self.sorgu)
            while k >= 0:
                self.sonuclar.append((i, k, len(self.sorgu)))
                k = metin.find(self.sorgu, k + max(1, len(self.sorgu)))
        self.sayfa = son
        if self.sayfa >= n:
            self.bitti = True
        return self.bitti

    def hepsi(self):
        while not self.bitti and not self.adim(50):
            pass
        return self.sonuclar

    def kutular(self, sonuc_no, olcek):
        """Sonucun dikdörtgenleri: goruntu(sayfa, olcek) görüntüsü koordinatında (döndürülmemiş)."""
        anahtar = (sonuc_no, round(olcek, 4))
        if anahtar not in self._kutular:
            i, bas, adet = self.sonuclar[sonuc_no]
            self._kutular[anahtar] = self.belge.metin_kutulari(i, bas, adet, olcek)
        return self._kutular[anahtar]
