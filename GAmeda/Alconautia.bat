@echo off
chcp 65001 > nul

cd /d "%~dp0"

echo ==========================
echo        ALCONAUTIA
echo ==========================
echo.
echo Запуск Франкенштейна...


py -3 Menu.py

if errorlevel 1 (
	echo.
	echo Он уменрло 
	pause
)