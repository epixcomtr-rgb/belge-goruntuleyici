@echo off
rem Windows bilgisayarda yerel derleme (Python 3.10+ kurulu olmali).
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller || goto hata
python ikon_uret.py ikon.ico || goto hata
pyinstaller --noconfirm --clean --windowed --onedir --name BelgeGoruntuleyici --icon ikon.ico --add-data "ikon.ico;." --collect-all pypdfium2 --collect-all pypdfium2_raw --collect-data reportlab --collect-submodules reportlab.pdfbase --collect-submodules reportlab.lib --hidden-import PIL._tkinter_finder --hidden-import PIL.ImageWin --add-data "epix_logo.png;." --add-binary "%ProgramFiles%\7-Zip\7z.exe;7z" --add-binary "%ProgramFiles%\7-Zip\7z.dll;7z" belge_goruntuleyici.py || goto hata
echo.
echo Hazir: dist\BelgeGoruntuleyici\BelgeGoruntuleyici.exe
pause
exit /b 0
:hata
echo Derleme basarisiz.
pause
exit /b 1
