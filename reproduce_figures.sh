#!/usr/bin/env sh
# Regenerates the book figures from the aggregate tables. Needs uv.
set -e
cd "$(dirname "$0")"
uv venv --python 3.12 .venv
uv pip sync --python .venv requirements-figures.lock.txt
.venv/bin/python livro/scripts/gerar_figuras.py
.venv/bin/python livro/figuras/cap14_h4/plotar.py
.venv/bin/python estudos/incidente_alvo/scripts/figuras_incidente.py
