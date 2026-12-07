@echo off
rem Windows bilgisayarda yerel derleme (Python 3.10+ kurulu olmali).
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller pefile || goto hata
python ikon_uret.py ikon.ico --turler ikonlar || goto hata
python tesseract_hazirla.py "%ProgramFiles%\7-Zip\7z.exe" tesseract || goto hata
python surum_bilgisi.py 1.8.0 surum.txt || goto hata
pyinstaller --noconfirm --clean --windowed --onedir --name BelgeGoruntuleyici --icon ikon.ico --add-data "ikon.ico;." --collect-all pypdfium2 --collect-all pypdfium2_raw --collect-data reportlab --collect-submodules reportlab.pdfbase --collect-submodules reportlab.lib --hidden-import PIL._tkinter_finder --hidden-import PIL.ImageWin --add-data "epix_logo.png;." --add-data "ikonlar;ikonlar" --add-data "tesseract;tesseract" --version-file surum.txt --add-binary "%ProgramFiles%\7-Zip\7z.exe;7z" --add-binary "%ProgramFiles%\7-Zip\7z.dll;7z" belge_goruntuleyici.py || goto hata
echo.
echo Hazir: dist\BelgeGoruntuleyici\BelgeGoruntuleyici.exe
pause
exit /b 0
:hata
echo Derleme basarisiz.
pause
exit /b 1
