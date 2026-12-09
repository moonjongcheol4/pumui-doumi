@echo off
cd /d "%~dp0"
echo ==========================================
echo   품의 도우미 exe 만들기
echo ==========================================
echo.
echo [1/2] 필요한 부품 설치 중...
python -m pip install --upgrade -r requirements.txt pyinstaller
if errorlevel 1 (
  echo.
  echo 부품 설치에 실패했습니다. 파이썬이 설치되어 있는지 확인해 주세요.
  pause
  exit /b 1
)
echo.
echo [2/2] exe 만드는 중... (몇 분 걸릴 수 있어요)
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "품의도우미" --icon icon.ico --add-data "template;template" --add-data "icon.ico;." --splash splash.png main.py
if errorlevel 1 (
  echo.
  echo 켜는 중 화면 없이 다시 만들어 봅니다...
  python -m PyInstaller --noconfirm --clean --onefile --windowed --name "품의도우미" --icon icon.ico --add-data "template;template" --add-data "icon.ico;." main.py
)
echo.
if exist "dist\품의도우미.exe" (
  echo 완료! dist 폴더에 품의도우미.exe 가 만들어졌습니다.
  start "" "dist"
) else (
  echo exe를 만들지 못했습니다. 위의 오류 내용을 클로드에게 보여 주세요.
)
pause
