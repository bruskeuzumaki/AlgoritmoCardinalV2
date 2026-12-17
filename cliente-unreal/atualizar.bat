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
rem O corpo humano e as animacoes do piloto realista ja vem com o Unreal. Copia uma vez so.
set "GENTE=%UE%\Templates\TemplateResources\High\Characters\Content\Mannequins"
if not exist "%~dp0Content\Characters\Mannequins\Meshes\SKM_Manny_Simple.uasset" (
  if exist "%GENTE%\Meshes\SKM_Manny_Simple.uasset" (
    echo Copiando o corpo humano do seu Unreal...
    robocopy "%GENTE%" "%~dp0Content\Characters\Mannequins" /E /NFL /NDL /NJH /NJS /NP >nul
  ) else (
    echo Nao achei o corpo humano em "%GENTE%". O jogo abre com o boneco de antes.
  )
)
call "%UE%\Engine\Build\BatchFiles\Build.bat" CardinalEditor Win64 Development -Project="%~dp0CardinalVeldrava.uproject" -WaitMutex
if errorlevel 1 (
  echo.
  echo A compilacao falhou. Mande uma foto desta janela.
  pause
  exit /b 1
)
start "" "%~dp0CardinalVeldrava.uproject"
