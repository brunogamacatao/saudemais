#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────
#  build_unix.sh
#  Gera o executável em dist/ClinicaTUSS  (macOS / Linux)
#
#  Pré-requisitos:
#    pip install pyinstaller
#    Linux: sudo apt install xclip   (para clipboard)
#
#  Uso:
#    chmod +x scripts/build_unix.sh
#    ./scripts/build_unix.sh
# ─────────────────────────────────────────────────────────────────

set -euo pipefail

APP_NAME="ClinicaTUSS"
ENTRY="main.py"
ICON="clinica_tuss/assets/icon.png"
SPLASH="clinica_tuss/assets/splash.png"

echo ""
echo "[1/3] Limpando builds anteriores..."
rm -rf build dist

echo ""
echo "[2/3] Gerando executável com PyInstaller..."

python -m PyInstaller \
    --onedir \
    --windowed \
    --name "$APP_NAME" \
    --icon "$ICON" \
    --splash "$SPLASH" \
    --add-data "clinica_tuss/assets/*:clinica_tuss/assets" \
    "$ENTRY"

echo ""
echo "[3/3] Pronto!"
echo "Executável gerado em: dist/$APP_NAME/$APP_NAME"
echo ""
