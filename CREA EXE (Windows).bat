@echo off
rem Crea dist\UniversalMigrationTool.exe: un unico file portatile da copiare sulla chiavetta.
chcp 65001 >nul
cd /d "%~dp0"
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY ( where python >nul 2>nul && set PY=python )
if not defined PY (
    echo Python non e' installato: scaricalo da https://www.python.org/downloads/
    echo spuntando "Add python.exe to PATH".
    pause & exit /b 1
)
echo [1/3] Preparazione ambiente...
if not exist ".venv-build" ( %PY% -m venv .venv-build || goto errore )
".venv-build\Scripts\python.exe" -m pip install --upgrade pip -q
".venv-build\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller -q || goto errore
echo [2/3] Compilazione (alcuni minuti)...
".venv-build\Scripts\python.exe" -m PyInstaller --noconfirm --log-level WARN --workpath build\tmp build\umt.spec || goto errore
echo [3/3] Fatto!
echo.
echo   %CD%\dist\UniversalMigrationTool.exe
echo.
echo Copialo sulla chiavetta: funziona su qualunque PC Windows 10/11 senza installare nulla.
explorer dist
pause
exit /b 0
:errore
echo.
echo Compilazione non riuscita: leggi i messaggi qui sopra.
pause
exit /b 1
