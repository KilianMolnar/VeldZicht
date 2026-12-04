@echo off
setlocal
cd /d "%~dp0"
REM Resolve server.py relative to this launcher so nested ZIP extraction paths work.
set "VELDZICHT_SERVER=%~dp0server.py"
if not exist "%VELDZICHT_SERVER%" (
    echo server.py ontbreekt. Pak de volledige programmamap uit en start dit bestand opnieuw.
    pause
    exit /b 1
)
where py.exe >nul 2>nul && (
    py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>nul && (
        py -3 "%VELDZICHT_SERVER%" --open %*
        goto :done
    )
)
where python.exe >nul 2>nul && (
    python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>nul && (
        python "%VELDZICHT_SERVER%" --open %*
        goto :done
    )
)
set "VELDZICHT_PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%VELDZICHT_PY%" (
    "%VELDZICHT_PY%" "%VELDZICHT_SERVER%" --open %*
    goto :done
)
REM The Windows Codex app installs its runtime as an Appx package.
for /f "delims=" %%P in ('powershell.exe -NoProfile -NonInteractive -Command "Get-AppxPackage -Name OpenAI.CodexPrimaryRuntime* | Sort-Object Version -Descending | ForEach-Object { Join-Path $_.InstallLocation 'dependencies\python\python.exe' }"') do (
    if exist "%%P" (
        "%%P" "%VELDZICHT_SERVER%" --open %*
        goto :done
    )
)
echo Installeer Python 3.10 of hoger via python.org en open dit bestand opnieuw.
pause
exit /b 1
:done
if errorlevel 1 pause
