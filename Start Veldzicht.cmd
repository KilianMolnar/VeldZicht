@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul && (
    py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>nul && (
        py -3 server.py --open
        goto :done
    )
)
where python.exe >nul 2>nul && (
    python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>nul && (
        python server.py --open
        goto :done
    )
)
set "VELDZICHT_PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%VELDZICHT_PY%" (
    "%VELDZICHT_PY%" server.py --open
    goto :done
)
echo Installeer Python 3.10 of hoger via python.org en open dit bestand opnieuw.
pause
exit /b 1
:done
if errorlevel 1 pause
