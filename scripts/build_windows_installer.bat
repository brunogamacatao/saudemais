@echo off
REM ─────────────────────────────────────────────────────────────────
REM  build_windows.bat
REM  Gera o executável (--onedir) e o instalador (Inno Setup)
REM
REM  Pré-requisitos:
REM    pip install pyinstaller
REM    Inno Setup 6: https://jrsoftware.org/isdl.php
REM
REM  Uso:
REM    scripts\build_windows.bat
REM ─────────────────────────────────────────────────────────────────

setlocal

set APP_NAME=ClinicaTUSS
set ENTRY=main.py
set ICON=clinica_tuss\assets\icon.ico
set SPLASH=clinica_tuss\assets\splash.png
set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"

echo.
echo [1/4] Limpando builds anteriores...
if exist build  rmdir /s /q build
if exist dist   rmdir /s /q dist

echo.
echo [2/4] Gerando executavel com PyInstaller (--onedir)...

py -m PyInstaller ^
    --onedir ^
    --windowed ^
    --name "%APP_NAME%" ^
    --icon "%ICON%" ^
    --splash "%SPLASH%" ^
    --add-data "clinica_tuss\assets\*;clinica_tuss\assets" ^
    "%ENTRY%"

if errorlevel 1 (
    echo.
    echo [ERRO] PyInstaller falhou.
    exit /b 1
)

echo.
echo [3/4] Verificando Inno Setup...
if not exist %ISCC% (
    echo [AVISO] Inno Setup nao encontrado em %ISCC%
    echo         Baixe em https://jrsoftware.org/isdl.php
    echo         O executavel esta disponivel em dist\%APP_NAME%\
    echo.
    goto :sem_installer
)

echo.
echo [4/4] Gerando instalador com Inno Setup...
mkdir dist\installer 2>nul
%ISCC% installer\clinica_tuss.iss

if errorlevel 1 (
    echo.
    echo [ERRO] Inno Setup falhou.
    exit /b 1
)

echo.
echo ─────────────────────────────────────────────────
echo  Build completo!
echo  Instalador: dist\installer\ClinicaTUSS_Setup_1.0.0.exe
echo ─────────────────────────────────────────────────
echo.
goto :fim

:sem_installer
echo ─────────────────────────────────────────────────
echo  Build completo (sem instalador)!
echo  Executavel: dist\%APP_NAME%\%APP_NAME%.exe
echo ─────────────────────────────────────────────────
echo.

:fim
endlocal
