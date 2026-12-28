@echo off
rem Builds the game and opens it in Unreal. Double-click this file.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Tools\build_and_open.ps1"
if errorlevel 1 (
	echo.
	pause
)
