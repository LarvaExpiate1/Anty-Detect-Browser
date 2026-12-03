@echo off
chcp 65001 >nul
cd /d "%~dp0.."
where python >nul 2>nul || (echo Установите Python 3.10+ с python.org ^(галочка "Add to PATH"^) & pause & exit /b 1)
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt || (pause & exit /b 1)
echo Скачиваю браузер Camoufox и базу GeoIP...
python -m camoufox fetch || (pause & exit /b 1)
echo.
echo Готово. Запуск: tools\run.bat
pause
