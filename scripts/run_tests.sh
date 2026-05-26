#!/usr/bin/env bash
set -euo pipefail
echo ""
echo "Executando testes..."
echo ""
python -m pytest tests/ -v --tb=short
