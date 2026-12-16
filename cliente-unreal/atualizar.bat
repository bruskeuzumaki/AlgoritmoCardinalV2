@echo off
rem Compila o cliente e abre o projeto. Use depois de cada git pull, com o Unreal fechado.
setlocal
cd /d "%~dp0"
set "UE="
for /f "tokens=2*" %%a in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul') do set "UE=%%b"
if not defined UE set "UE=%USERPROFILE%\Epic Games\UE_5.9"
if not exist "%UE%\Engine\Build\BatchFiles\Build.bat" (
  echo Nao achei o Unreal 5.9 em "%UE%".
  pause
  exit /b 1
)
tasklist /fi "imagename eq UnrealEditor.exe" 2>nul | find /i "UnrealEditor.exe" >nul
if not errorlevel 1 (
  echo Feche o Unreal e rode de novo.
  pause
  exit /b 1
)
call "%UE%\Engine\Build\BatchFiles\Build.bat" CardinalEditor Win64 Development -Project="%~dp0CardinalVeldrava.uproject" -WaitMutex
if errorlevel 1 (
  echo.
  echo A compilacao falhou. Mande uma foto desta janela.
  pause
  exit /b 1
)
start "" "%~dp0CardinalVeldrava.uproject"
