@echo off
rem Belge Goruntuleyici'yi UDF ve TIFF dosyalarinin varsayilan programi yapar,
rem PDF ve resimler icin "Birlikte ac" listesine ekler. Yalnizca bu kullanici icin
rem (HKCU) kayit yapar; yonetici izni gerekmez. Geri almak icin ilisklendirmeyi_kaldir.bat
setlocal
set "EXE=%~dp0BelgeGoruntuleyici.exe"
if not exist "%EXE%" (
  echo BelgeGoruntuleyici.exe bu klasorde bulunamadi.
  pause
  exit /b 1
)
set "K=HKCU\Software\Classes"
reg add "%K%\BelgeGoruntuleyici.Belge" /ve /d "Belge" /f >nul
reg add "%K%\BelgeGoruntuleyici.Belge\DefaultIcon" /ve /d "\"%EXE%\",0" /f >nul
reg add "%K%\BelgeGoruntuleyici.Belge\shell\open\command" /ve /d "\"%EXE%\" \"%%1\"" /f >nul
reg add "%K%\Applications\BelgeGoruntuleyici.exe\shell\open\command" /ve /d "\"%EXE%\" \"%%1\"" /f >nul
for %%U in (.udf .tif .tiff) do (
  reg add "%K%\%%U" /ve /d "BelgeGoruntuleyici.Belge" /f >nul
  reg add "%K%\%%U\OpenWithProgids" /v "BelgeGoruntuleyici.Belge" /t REG_NONE /f >nul
)
for %%U in (.pdf .jpg .jpeg .png .bmp .gif .webp .zip .rar .7z) do (
  reg add "%K%\%%U\OpenWithProgids" /v "BelgeGoruntuleyici.Belge" /t REG_NONE /f >nul
)
rem Gezginin degisikligi hemen gormesi icin
ie4uinit.exe -show >nul 2>&1
echo UDF ve TIFF dosyalari artik Belge Goruntuleyici ile acilacak.
echo PDF, resim ve ZIP/RAR dosyalarinda: sag tik - Birlikte ac - Belge Goruntuleyici.
echo Not: Windows daha once baska bir program secildiyse sormaya devam edebilir; o zaman
echo "Her zaman bu uygulamayi kullan" kutusunu isaretleyin.
pause
