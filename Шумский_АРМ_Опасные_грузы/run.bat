@echo off
chcp 65001 >nul
where python >nul 2>nul
if errorlevel 1 (
    echo Python не найден. Установите Python 3.11 или новее.
    pause
    exit /b 1
)
python "%~dp0app\main.py" %*
