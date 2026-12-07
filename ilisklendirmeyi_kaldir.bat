@echo off
rem ilisklendir.bat'in yaptigi kayitlari ve sag tik menusunu geri alir (yalnizca bu kullanici).
setlocal
set "EXE=%~dp0BelgeGoruntuleyici.exe"
if not exist "%EXE%" (
  echo BelgeGoruntuleyici.exe bu klasorde bulunamadi.
  pause
  exit /b 1
)
start "" /wait "%EXE%" --ilisklendirmeyi-kaldir
