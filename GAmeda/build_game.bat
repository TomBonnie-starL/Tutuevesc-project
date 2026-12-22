@echo off
chcp 65001 > nul
cd /d "%~dp0"

echo ==========================
echo   ALCONAUTIA.EXE
echo ==========================
echo.

py -3 -m pip install --upgrade pip
py -3 -m pip install pygame noise pyinstaller

echo.
echo Сборка exe...

py -3 -m PyInstaller ^
  --noconfirm ^
  --onefile ^
  --windowed ^
  --name Alconautia ^
  --add-data "Chicken_Idle;Chicken_Idle" ^
  --add-data "Chicken_Walk;Chicken_Walk" ^
  --add-data "Eduard;Eduard" ^
  --add-data "Slava damage and sound;Slava damage and sound" ^
  --add-data "Slava_Idle;Slava_Idle" ^
  --add-data "Slava_walk;Slava_walk" ^
  --add-data "textures;textures" ^
  main.py

echo.
echo Готово. Файл: dist\Alconautia.exe
pause
