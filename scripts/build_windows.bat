@echo off
REM ─────────────────────────────────────────────────────────────────
REM  build_windows.bat
REM  Gera o executável Windows em dist\ClinicaTUSS.exe
REM
REM  Pré-requisitos:
REM    pip install pyinstaller
REM
REM  Uso:
REM    scripts\build_windows.bat
REM ─────────────────────────────────────────────────────────────────

setlocal

set APP_NAME=ClinicaTUSS
set ENTRY=main.py
set ICON=clinica_tuss\assets\icon.ico
set SPLASH=clinica_tuss\assets\splash.png

echo.
echo [1/3] Limpando builds anteriores...
if exist build  rmdir /s /q build
if exist dist   rmdir /s /q dist

echo.
echo [2/3] Gerando executavel com PyInstaller...

REM --onedir      : tudo em uma única pasta (ao invés de onefile por desempenho)
REM --windowed    : sem janela de terminal (pythonw)
REM --icon        : icone do executavel
REM --splash      : tela exibida enquanto o app carrega
REM --name        : nome do executavel gerado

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
echo [3/3] Pronto!
echo Executavel gerado em: dist\%APP_NAME%\%APP_NAME%.exe
echo.

endlocal
