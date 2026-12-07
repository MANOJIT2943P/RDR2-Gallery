@echo off
rem Builds dist\RDR2-Gallery.exe. Run this on Windows from the project folder.
python -m pip install --upgrade pip
python -m pip install . pyinstaller
python -m PyInstaller --noconfirm --clean packaging\rdr2-gallery.spec
echo.
echo Done. Your app is dist\RDR2-Gallery.exe
pause
