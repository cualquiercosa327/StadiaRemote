@echo off
chcp 65001 >nul
title StadiaRemote FlashFirmware
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0flash_oneclick.ps1"
pause
