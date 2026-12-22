@echo off
cd /d "%~dp0"
echo === Dang tao GameTrainer.exe ===
where python >nul 2>nul
if errorlevel 1 (
  echo Chua cai Python. Tai tai python.org roi chay lai.
  pause
  exit /b 1
)
python -m pip install -r requirements-build.txt
if errorlevel 1 (
  echo Loi cai PyInstaller.
  pause
  exit /b 1
)
python -m PyInstaller --clean --noconfirm GameTrainer.spec
if errorlevel 1 (
  echo Tao exe that bai.
  pause
  exit /b 1
)
echo XONG: file nam o dist\GameTrainer.exe
pause
