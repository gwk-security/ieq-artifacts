"""Aggregate checks behind relatorio.md: why draws failed the design check, and CPU against GPU fits."""
import argparse
import json
import os
from pathlib import Path

import numpy as np

from propagar import exposure
from reajustar import SEED


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('painel', 'base', 'xo', 'gpu', 'cpu', 'rerun', 'saida'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    root = a.painel / '<private-source-path>'
    frozen = json.loads((root / 'M3_congelado.json').read_text())
    with np.load(a.base) as z:
        mask, comp, names = z['fatia'], z['comp'], z['nomes'].tolist()
        hosts = mask[comp]
        c = np.searchsorted(np.flatnonzero(mask), comp[hosts])
        O = z['O'][hosts]
        y = z['y'][mask]
    n = len(y)
    groups = frozen['grupos_leitura']
    lead = [names.index(g[0]) for g in groups]
    rare = []
    for i in range(len(groups)):
        for j in range(i + 1, len(groups)):
            differ = np.unique(c[O[:, lead[i]] != O[:, lead[j]]])
            if len(differ) <= 15:
                rare.append(([groups[i], groups[j]], differ))
    read = lambda d, i: json.loads((d / f'rep{i:03d}.json').read_text())
    rng = np.random.Generator(np.random.PCG64(SEED))
    agree = 0
    for i in range(200):
        drawn = set(rng.integers(0, n, n).tolist())
        merged = any(not drawn.intersection(differ.tolist()) for _, differ in rare)
        agree += merged != read(a.gpu, i)['admitida']
    design = dict(pares_quase_iguais=[dict(grupos=g, empresas_que_diferem=len(d), positivos=int(y[d].sum()),
                                          probabilidade_de_fundir=float((1 - len(d) / n) ** n)) for g, d in rare],
                  replicas_em_que_fusao_e_reprovacao_coincidem=agree, replicas=200)

    pub = json.loads((a.painel / 'ml/pesos/e_m3_2026s2.json').read_text())
    signals = pub['signals']
    idx = [[signals.index(k) for k in g['signals']] for g in pub['groups']]
    with np.load(a.xo) as z:
        X, O = z['X'][::20], z['O'][::20]
    coef, e_median, e_mean = [], [], []
    for i in range(200):
        if not (a.cpu / f'rep{i:03d}.json').exists():
            continue
        u, g = read(a.cpu, i), read(a.gpu, i)
        if not (u['admitida'] and g['admitida']):
            continue
        coef.append(np.max(np.abs(np.subtract(u['coef'], g['coef']))))
        diff = np.abs(exposure(u, X, O, idx) - exposure(g, X, O, idx))
        e_median.append(np.median(diff))
        e_mean.append(np.mean(diff))
    q = lambda v: {str(k): float(np.quantile(v, k)) for k in (.5, .9, 1)}
    rerun = [np.max(np.abs(np.subtract(read(a.rerun, i)['coef'], read(a.gpu, i)['coef'])))
             for i in range(200) if (a.rerun / f'rep{i:03d}.json').exists()]
    reference = json.loads((a.gpu / 'referencia.json').read_text())
    device = dict(replicas_admitidas_nos_dois=len(coef), acima_de_0_001=int(np.sum(np.array(coef) > 1e-3)),
                  maior_diferenca_de_coeficiente=q(coef), diferenca_mediana_de_E=q(e_median),
                  diferenca_media_de_E=q(e_mean), hosts_usados=int(len(X)),
                  repeticao_gpu=dict(replicas=len(rerun), maior_diferenca_de_coeficiente=float(max(rerun))))
    out = dict(desenho=design, aparelho=device,
               referencia=dict(contra_congelado=reference['desvio_congelado']['max_abs_coef_std'],
                               contra_reajuste_cpu_publicado=reference['desvio_cpu']['max_abs_coef_std']))
    a.saida.write_text(json.dumps(out, indent=2) + '\n')


if __name__ == '__main__':
    main()
