@echo off
rem ilisklendir.bat'in yaptigi kayitlari geri alir (yalnizca bu kullanici).
setlocal
set "K=HKCU\Software\Classes"
for %%U in (.udf .tif .tiff) do (
  reg query "%K%\%%U" /ve 2>nul | find "BelgeGoruntuleyici.Belge" >nul && reg delete "%K%\%%U" /ve /f >nul 2>&1
)
for %%U in (.udf .tif .tiff .pdf .jpg .jpeg .png .bmp .gif .webp .zip .rar .7z) do (
  reg delete "%K%\%%U\OpenWithProgids" /v "BelgeGoruntuleyici.Belge" /f >nul 2>&1
)
reg delete "%K%\BelgeGoruntuleyici.Belge" /f >nul 2>&1
reg delete "%K%\Applications\BelgeGoruntuleyici.exe" /f >nul 2>&1
ie4uinit.exe -show >nul 2>&1
echo Iliskilendirme kaldirildi.
pause
