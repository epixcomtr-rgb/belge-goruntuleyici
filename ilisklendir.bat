@echo off
rem Belge Goruntuleyici'yi bu kullanici icin (yonetici izni gerekmez) Windows'a tanitir:
rem  - UDF ve TIFF dosyalari cift tiklayinca bu programla acilir
rem  - PDF, resim ve ZIP/RAR dosyalari "Birlikte ac" listesine eklenir
rem  - Bir ya da birden cok dosyada sag tik: "Belge Goruntuleyici ile yazdir"
rem Geri almak icin ilisklendirmeyi_kaldir.bat
setlocal
set "EXE=%~dp0BelgeGoruntuleyici.exe"
if not exist "%EXE%" (
  echo BelgeGoruntuleyici.exe bu klasorde bulunamadi.
  pause
  exit /b 1
)
start "" /wait "%EXE%" --ilisklendir
