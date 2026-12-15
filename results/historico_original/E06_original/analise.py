#!/usr/bin/env python3
"""Reproduce E06 yearly raw RansomLook post counts and preregistered OR scenarios.
Reads frozen local files only; does not run Sentinela or alter inputs."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path('<local-path>')
OUT = Path(__file__).parent / 'resultados'
OUT.mkdir(exist_ok=True)

# Archive intensity: count stored post records by their source `discovered` year.
years = Counter()
for p in sorted((ROOT / 'ransomlook').glob('????-??.json')):
    rows = json.loads(p.read_text())
    for row in rows:
        d = str(row.get('discovered', ''))
        if len(d) >= 4 and d[:4].isdigit():
            years[d[:4]] += 1
with (OUT / 'ransomlook_posts_ano.csv').open('w') as f:
    f.write('ano,posts_ransomlook\n')
    for y in sorted(years):
        f.write(f'{y},{years[y]}\n')

# Sensitivity only: hold frozen sufficient stats from estimativa.json fixed; do not recalculate it.
e = json.loads((ROOT / 'estimativa.json').read_text())
a, b, m = e['extorsao'], e['oficial'], e['ambos']
n10, n01 = a - m, b - m
with (OUT / 'sensibilidade_or.csv').open('w') as f:
    f.write('or_captura,n00_scenario,N_total_scenario\n')
    for odds in (0.25, 0.5, 1, 2, 4):
        n00 = odds * n10 * n01 / m
        f.write(f'{odds},{n00:.2f},{m+n10+n01+n00:.2f}\n')

# Illustration only: relative observation multipliers under constant incidence.
with (OUT / 'cenarios_temporais.csv').open('w') as f:
    f.write('incidencia_relativa,cobertura_observacao_relativa,rotulo_observado_relativo\n')
    for q in (1, 2, 5, 10):
        f.write(f'1,{q},{q}\n')
print(f'RansomLook records, 2020={years["2020"]}, 2026={years["2026"]}, 2026 partial through source archive')
print(f'Frozen capture cells A={a}, B={b}, n11={m}, n10={n10}, n01={n01}; no historical estimator recalculated.')
