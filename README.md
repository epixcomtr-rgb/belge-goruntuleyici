# Belge Görüntüleyici

Kurulum gerektirmeyen, internetsiz çalışan bir Windows belge görüntüleyici.
Klasörü USB belleğe ya da masaüstüne kopyalayıp `BelgeGoruntuleyici.exe` ile açmanız yeterli.

## Açtığı dosyalar

- **PDF** (şifreli PDF'lerde şifre sorar)
- **UYAP UDF** (dilekçe, tutanak, karar; imzalı UDF'ler dahil)
- **TIFF** (çok sayfalı, faks G3/G4, LZW, JPEG, Deflate)
- **Resim**: JPG, PNG, BMP, GIF, WebP
- **Arşiv**: ZIP (WinZip), RAR (WinRAR), 7z. İçindeki dosyalar solda klasör ağacı olarak
  listelenir; belgeye tıklayınca açılır. Arşiv içindeki arşiv de açılır, şifreli arşivlerde şifre sorulur.

## Neler yapabilirsiniz

- Sayfalar alt alta akar; fare tekerleğiyle gezinin, `Ctrl` + tekerlekle yakınlaştırın.
- Genişliğe ya da tam sayfaya sığdırın, sayfaları 90° döndürün.
- Her belgeyi **PDF olarak kaydedin**. UDF'ler yazı olarak kalır, aranabilir ve net basılır.
- Açık sayfayı PNG, JPG ya da TIFF olarak kaydedin.
- Yazdırın: Windows'un yazdırma penceresi açılır; yazıcıyı, **tüm sayfaları, geçerli sayfayı ya da
  "1-3, 5" gibi sayfaları** ve kopya sayısını seçersiniz. Belge PDF'e çevrilmeden doğrudan yazıcıya gider.
- **Arşivdeki belgeleri topluca yazdırın:** soldaki listede her belgenin yanında işaret kutusu var
  (hepsi işaretli gelir). "İşaretli N belgeyi yazdır" ile yazıcıyı bir kez seçersiniz; işaretli bütün
  belgeler (PDF, TIFF, UDF, resim; iç arşivlerdekiler dahil) tüm sayfalarıyla sırayla yazıcıya gider.
  Kutuya tıklayarak ya da Boşluk tuşuyla işaret kaldırılır; "Tümü" / "Hiçbiri" düğmeleri de var.
- Arşivdeki görüntülenemeyen dosyaları "Seçileni kaydet…" ile bilgisayara çıkarın.

Kısayollar: `Ctrl+O` aç, `Ctrl+S` PDF kaydet, `Ctrl+P` yazdır, `Ctrl` `+`/`-` yakınlaştır,
`Ctrl+0` genişliğe sığdır, `Ctrl+R` döndür, `PgUp`/`PgDn` sayfa, `F11` tam ekran.

## Çift tıklayınca açılsın

`ilisklendir.bat` dosyasını çalıştırın. UDF ve TIFF dosyaları bu programla açılır,
PDF, resim ve ZIP/RAR/7z dosyaları için de "Birlikte aç" listesine eklenir (WinRAR'ın
varsayılanlığı değişmez). Yönetici izni istemez,
yalnızca sizin kullanıcınız için geçerlidir. Geri almak için `ilisklendirmeyi_kaldir.bat`.

Programın klasörünü taşırsanız `ilisklendir.bat`'ı yeni yerinde bir kez daha çalıştırın.

## Windows uyarısı

Program dijital olarak imzalı olmadığı için ilk açılışta Windows
"Bilgisayarınız korundu" diyebilir. **Ek bilgi → Yine de çalıştır** ile açabilirsiniz.

## Komut satırı

```
BelgeGoruntuleyici.exe belge.udf                  belgeyi açar
BelgeGoruntuleyici.exe --pdf belge.udf [cikti.pdf] PDF'e çevirir
BelgeGoruntuleyici.exe --check klasor [--sifre X]  klasördeki belgeleri dener, kontrol_raporu.txt yazar
```

## Lisanslar

RAR ve 7z dosyalarını okumak için programla birlikte 7-Zip (7z.exe, 7z.dll) gelir.
7-Zip, Igor Pavlov'un GNU LGPL ve unRAR kısıtlı lisanslı yazılımıdır; ayrıntı `7-Zip-lisansi.txt`.
unRAR kodu yalnızca RAR açmak için kullanılır, RAR oluşturmak için kullanılamaz.

## Geliştirici notları

Python 3.12, tkinter, Pillow (libtiff), pypdfium2, reportlab, 7-Zip (RAR/7z). Derleme PyInstaller ile
GitHub Actions'ta (`.github/workflows/build.yml`) yapılır; elle derlemek için `build.bat`.
Kaynak dosyalardan birini değiştirdiyseniz `checksums.txt`'yi yeniden üretin.
