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
- Açık sayfayı PNG, JPG ya da TIFF olarak kaydedin ("Kaydet ▾" menüsü).
- **Kırpın (Ctrl+K):** sayfanın üzerinde fareyle bir alan çizin; o alan yüksek kalitede kesilir
  (resimlerde asıl çözünürlüğünde, PDF ve UDF'de 300 dpi). Farklı kaydedin (PNG, JPG, TIFF, BMP, PDF),
  panoya kopyalayın ya da tek sayfalı bir resimse **asıl dosyanın üzerine kaydedin** (biçimi korunur:
  JPEG yine JPEG, 1 bit faks TIFF yine G4). Esc kırpmadan çıkar.
- **Bulun (Ctrl+F):** PDF ve UDF içinde metin arayın. Sonuçlar sayfada sarıyla, seçili olan turuncuyla
  işaretlenir; Enter / F3 sonraki, Shift+Enter / Shift+F3 önceki. Büyük/küçük harf duyarsız aramada
  I, ı, İ, i aynı sayılır ("asliye" "ASLİYE"yi bulur). Taranmış resimlerde (TIFF, JPG) metin olmadığı için arama yapılamaz.
- **Metni tanıyın — OCR (Ctrl+T):** taranmış PDF, TIFF, JPG… herhangi bir açık belgenin geçerli sayfasını,
  tüm sayfalarını ya da bir aralığını Türkçe + İngilizce tanıyın. İnternet gerekmez; tanıma bilgisayarınızda,
  programla gelen Tesseract ile yapılır. Metni düzenleyip panoya kopyalayın, `.txt` olarak kaydedin ya da
  **aranabilir PDF** olarak kaydedin. Tanınan sayfalarda Ctrl+F ile arama da çalışır. Kırpılan bir alanın
  metnini de tanıyabilirsiniz ("Kırp" → "Metni tanı (OCR)").
- **Ekran görüntüsü (Ctrl+G):** belgenin pencerede görünen kısmını görüntü olarak alır; kaydedin ya da
  panoya kopyalayıp Word, WhatsApp ya da e-postaya yapıştırın.
- **Yazdırın, önizleyerek:** yazıcı, kopya, **tüm sayfalar / geçerli sayfa / "1-3, 5"**,
  **kâğıt başına 1, 2 (yan yana), 4 (2×2), 6 ya da 9 sayfa**, kâğıt yönü (otomatik / dikey / yatay),
  sığdır ya da kâğıdı doldur, kenar boşluğu, çerçeve. Bütün sayfaları ⟲ ⟳ ile döndürün ya da
  önizlemede bir sayfaya tıklayıp yalnızca onu döndürün. Kâğıt boyutu ve kalite için "Yazıcı ayarları…".
  Belge PDF'e çevrilmeden yazıcıya gider; istenirse aynı düzen "PDF olarak kaydet" ile dosyaya da alınır.
- **Arşivdeki belgeleri topluca yazdırın:** soldaki listede her belgenin yanında işaret kutusu var
  (hepsi işaretli gelir). "İşaretli N belgeyi yazdır" ile yazıcıyı bir kez seçersiniz; işaretli bütün
  belgeler (PDF, TIFF, UDF, resim; iç arşivlerdekiler dahil) tüm sayfalarıyla sırayla yazıcıya gider.
  Kutuya tıklayarak ya da Boşluk tuşuyla işaret kaldırılır; "Tümü" / "Hiçbiri" düğmeleri de var.
- **Klasöre çıkarın:** arşivin tamamını ya da listede seçtiklerinizi (Ctrl/Shift ile çoklu seçim,
  klasör seçilirse içindekilerin hepsi) MP4 dahil her türüyle bir klasöre çıkarın. Hedef klasörü seçin,
  isterseniz arşivin adıyla yeni klasör açılsın; klasör yapısını koruyun ya da hepsini tek klasöre toplayın;
  aynı adlı dosya varsa yeniden adlandır / üzerine yaz / atla. İlerleme çubuğu ve İptal var, bitince
  klasör açılır. Arşivdeki "../" gibi yollar temizlenir: hiçbir dosya seçtiğiniz klasörün dışına yazılmaz.
  Listede sağ tıkla da çıkarabilirsiniz; tek dosyayı başka adla kaydetmek için "Seçileni kaydet…".

Kısayollar: `Ctrl+O` aç, `Ctrl+S` PDF kaydet, `Ctrl+F` bul, `Ctrl+T` OCR, `Ctrl+K` kırp, `Ctrl+G` ekran görüntüsü, `Ctrl+P` yazdır, `Ctrl` `+`/`-` yakınlaştır,
`Ctrl+0` genişliğe sığdır, `Ctrl+R` döndür, `PgUp`/`PgDn` sayfa, `F11` tam ekran.

## Sağ tık → yazdır (birden çok dosya)

`ilisklendir.bat`'ı bir kez çalıştırdıktan sonra Explorer'da bir ya da birden çok dosya seçin
(PDF, resim, TIFF, UDF, hatta ZIP/RAR), sağ tıklayıp **“Belge Görüntüleyici ile yazdır”** deyin.
Seçtiğiniz bütün dosyalar tek yazdırma penceresinde toplanır; örneğin 4 dekontu tek kâğıda 2×2 basabilirsiniz.
Dosyalar ada göre sıralanır ("(2)", "(10)"dan önce gelir); pencerede ▲ ▼ ile sırayı değiştirebilirsiniz.
Windows 11'de sağ tık menüsünde önce **“Daha fazla seçenek göster”**e basın (ya da Shift+F10).

## Çift tıklayınca açılsın

`ilisklendir.bat` dosyasını çalıştırın. UDF ve TIFF dosyaları bu programla açılır,
PDF, resim ve ZIP/RAR/7z dosyaları için de "Birlikte aç" listesine eklenir (WinRAR'ın
varsayılanlığı değişmez). Yönetici izni istemez,
yalnızca sizin kullanıcınız için geçerlidir. Geri almak için `ilisklendirmeyi_kaldir.bat`.

Her dosya türü kendi ikonuyla görünür: ikonun sol alt köşesinde PDF, RAR, ZIP, TIF, UDF, JPG… etiketi.
Böylece Belge Görüntüleyici'yi PDF ve RAR için varsayılan yapsanız da dosyaları ikonlarından ayırt edersiniz.
İkonlar `%LOCALAPPDATA%\BelgeGoruntuleyici\ikonlar` klasörüne kopyalanır (kaldırınca silinir).
Bir türün varsayılanını eski bir sürümle seçtiyseniz `ilisklendir.bat` bunu söyler; o tür için bir kez
sağ tık → Birlikte aç → Başka bir uygulama seç → Belge Görüntüleyici → "Her zaman" deyin.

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
Metin tanıma için Tesseract OCR 5 (Apache 2.0 lisansı, `Tesseract-lisansi.txt`) ve tessdata Türkçe /
İngilizce modelleri gelir.

## Geliştirici notları

Python 3.12, tkinter, Pillow (libtiff), pypdfium2, reportlab, 7-Zip (RAR/7z), Tesseract (OCR). Derleme PyInstaller ile
GitHub Actions'ta (`.github/workflows/build.yml`) yapılır; elle derlemek için `build.bat`.
Kaynak dosyalardan birini değiştirdiyseniz `checksums.txt`'yi yeniden üretin.
