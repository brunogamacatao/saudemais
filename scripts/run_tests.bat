@echo off
REM Executa todos os testes unitários
echo.
echo Executando testes...
echo.
py -m pytest tests\ -v --tb=short
