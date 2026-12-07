# Belge Görüntüleyici

Kurulum gerektirmeyen, internetsiz çalışan bir Windows belge görüntüleyici.
Klasörü USB belleğe ya da masaüstüne kopyalayıp `BelgeGoruntuleyici.exe` ile açmanız yeterli.

## Açtığı dosyalar

- **PDF** (şifreli PDF'lerde şifre sorar)
- **UYAP UDF** (dilekçe, tutanak, karar; imzalı UDF'ler dahil)
- **TIFF** (çok sayfalı, faks G3/G4, LZW, JPEG, Deflate)
- **Resim**: JPG, PNG, BMP, GIF, WebP

## Neler yapabilirsiniz

- Sayfalar alt alta akar; fare tekerleğiyle gezinin, `Ctrl` + tekerlekle yakınlaştırın.
- Genişliğe ya da tam sayfaya sığdırın, sayfaları 90° döndürün.
- Her belgeyi **PDF olarak kaydedin**. UDF'ler yazı olarak kalır, aranabilir ve net basılır.
- Açık sayfayı PNG, JPG ya da TIFF olarak kaydedin.
- Yazdırın (belge PDF'e çevrilip Windows'un PDF programına gönderilir).

Kısayollar: `Ctrl+O` aç, `Ctrl+S` PDF kaydet, `Ctrl+P` yazdır, `Ctrl` `+`/`-` yakınlaştır,
`Ctrl+0` genişliğe sığdır, `Ctrl+R` döndür, `PgUp`/`PgDn` sayfa, `F11` tam ekran.

## Çift tıklayınca açılsın

`ilisklendir.bat` dosyasını çalıştırın. UDF ve TIFF dosyaları bu programla açılır,
PDF ve resimler için de "Birlikte aç" listesine eklenir. Yönetici izni istemez,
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

## Geliştirici notları

Python 3.12, tkinter, Pillow (libtiff), pypdfium2, reportlab. Derleme PyInstaller ile
GitHub Actions'ta (`.github/workflows/build.yml`) yapılır; elle derlemek için `build.bat`.
Kaynak dosyalardan birini değiştirdiyseniz `checksums.txt`'yi yeniden üretin.
