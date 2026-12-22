@echo off
rem Avvia Universal Migration Tool senza compilarlo. Serve Python 3.10 o piu' recente.
chcp 65001 >nul
cd /d "%~dp0"
call :trova_python || exit /b 1
if not exist ".venv\pronto.txt" (
    echo Preparazione al primo avvio: scarico i componenti necessari ^(qualche minuto^)...
    %PY% -m venv .venv || goto errore
    ".venv\Scripts\python.exe" -m pip install --upgrade pip -q
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt -q || goto errore
    echo ok> ".venv\pronto.txt"
)
start "" ".venv\Scripts\pythonw.exe" -m umt
exit /b 0

:trova_python
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY ( where python >nul 2>nul && set PY=python )
if not defined PY (
    echo.
    echo Python non e' installato.
    echo Installalo da https://www.python.org/downloads/ spuntando "Add python.exe to PATH",
    echo poi fai di nuovo doppio clic su questo file.
    start "" https://www.python.org/downloads/
    pause
    exit /b 1
)
exit /b 0

:errore
echo.
echo Si e' verificato un errore durante la preparazione. Controlla la connessione a Internet.
pause
exit /b 1
