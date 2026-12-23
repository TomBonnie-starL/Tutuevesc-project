@echo off
cd /d "%~dp0"

echo Building Alconautia.exe

py -3 -m pip install --upgrade pip
py -3 -m pip install pygame pyinstaller

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist Alconautia.spec del /q Alconautia.spec
if exist __pycache__ rmdir /s /q __pycache__

py -3 -m PyInstaller --noconfirm --onefile --console ^
  --name Alconautia ^
  --distpath "." ^
  --workpath "build" ^
  --specpath "." ^
  --add-data "Chicken_Idle;Chicken_Idle" ^
  --add-data "Chicken_Walk;Chicken_Walk" ^
  --add-data "Eduard;Eduard" ^
  --add-data "Slava damage and sound;Slava damage and sound" ^
  --add-data "Slava_Idle;Slava_Idle" ^
  --add-data "Slava_walk;Slava_walk" ^
  --add-data "images;images" ^
  --add-data "sounds;sounds" ^
  --add-data "textures;textures" ^
  --add-data "textures dereva i drygie;textures dereva i drygie" ^
  Menu.py

echo.
echo Done. File: GAmeda\Alconautia.exe
pause
