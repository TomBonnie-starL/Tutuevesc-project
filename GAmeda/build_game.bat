@echo off
cd /d "%~dp0"

echo Building Alconautia.exe with menu...

py -3 -m pip install --upgrade pip
py -3 -m pip install pygame noise pyinstaller

py -3 -m PyInstaller --noconfirm --onefile --windowed --name Alconautia ^
  --add-data "Chicken_Idle;Chicken_Idle" ^
  --add-data "Chicken_Walk;Chicken_Walk" ^
  --add-data "Eduard;Eduard" ^
  --add-data "Slava damage and sound;Slava damage and sound" ^
  --add-data "Slava_Idle;Slava_Idle" ^
  --add-data "Slava_walk;Slava_walk" ^
  --add-data "images;images" ^
  --add-data "sounds;sounds" ^
  --add-data "textures;textures" ^
  Menu.py

echo.
echo Done. File: dist\Alconautia.exe
pause
