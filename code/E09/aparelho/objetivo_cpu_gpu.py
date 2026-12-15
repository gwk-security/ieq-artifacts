"""Penalised slice objective of the GPU and CPU solutions of the same replicate (r3 review, reviewer record B M5b). No new fit.

For each replicate admitted on both processors, rebuild the same resample (same seed and draw order as reajustar.py),
evaluate the frozen penalised objective (lambda = 0.01) of both stored solutions in one float64 evaluation on the CPU,
and report the difference with the largest coefficient difference. Aggregates only.
usage: objetivo_cpu_gpu.py --painel P --base base.npz --fatia fatia.json --privado DIR --gpu DIR --cpu DIR --saida out.json"""
import argparse, json, math, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

PANEL = 'private source revision'
SEED = 20261212
LAM = 0.01

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('painel', 'base', 'fatia', 'privado', 'gpu', 'cpu', 'saida'):
        p.add_argument('--' + k, type=Path, required=True)
    a = p.parse_args(); os.umask(0o077)
    if subprocess.check_output(['git', '-C', a.painel, 'rev-parse', 'HEAD'], text=True).strip() != PANEL:
        raise ValueError('unexpected producer revision')
    sys.path.insert(0, str(a.painel / 'ml'))
    import torch
    import e_m3 as estimator
    import ML_fechamento as fit
    torch.set_num_threads(4)
    ids = set(json.loads(a.fatia.read_text())['companies'])
    with np.load(a.base) as z:
        mask = z['fatia']
        if set(z['gwk_ids'][mask]) != ids:
            raise ValueError('cache and slice members differ')
        all_comp = z['comp']; hosts = mask[all_comp]; companies = np.flatnonzero(mask)
        comp = np.searchsorted(companies, all_comp[hosts])
        X = z['X'][hosts]; O = z['O'][hosts]; apex = z['raiz'][hosts]; y = z['y'][mask]; nomes = z['nomes']
    n = len(y); ndom = np.bincount(comp, minlength=n); first = np.r_[0, np.cumsum(ndom)[:-1]]
    both = []
    for i in range(200):
        g, c = a.gpu / f'rep{i:03d}.json', a.cpu / f'rep{i:03d}.json'
        if g.exists() and c.exists():
            rg, rc = json.loads(g.read_text()), json.loads(c.read_text())
            if rg['admitida'] and rc['admitida']:
                both.append((i, rg, rc))
    want = {i for i, _, _ in both}
    rng = np.random.Generator(np.random.PCG64(SEED))
    rows_out = []
    for i in range(-1, max(want) + 1):
        pick = np.arange(n) if i < 0 else rng.integers(0, n, n)
        if i not in want:
            continue
        _, rg, rc = next(t for t in both if t[0] == i)
        counts = ndom[pick]
        rows = np.repeat(first[pick] - np.r_[0, np.cumsum(counts)[:-1]], counts) + np.arange(counts.sum())
        with tempfile.NamedTemporaryFile(dir=a.privado, suffix='.npz') as tmp:
            np.savez(tmp, X=X[rows], O=O[rows], raiz=apex[rows], y=y[pick], nomes=nomes, fatia=np.ones(n, dtype=bool),
                     comp=np.repeat(np.arange(n), counts), porte=np.full(n, '', dtype='U1'))
            tmp.flush()
            b = fit.Base(Path(tmp.name), dev='cpu')
        if not (np.allclose(b.mu, rg['mu'], rtol=0, atol=1e-9) and np.allclose(b.escala, rg['escala'], rtol=0, atol=1e-9)):
            raise ValueError(f'replicate {i}: standardisation differs from the stored fit')
        estimator.penalizar(b); b.lam = LAM
        m = b.mascara(tuple(range(b.p)), False)
        W = np.array([[r['intercepto'], math.log(r['tau'])] + r['coef'] for r in (rg, rc)])
        t = torch
        Wt = t.tensor(W, dtype=t.float64); Mt = t.tensor(np.tile(m, (2, 1)), dtype=t.float64)
        Y = b.yf[:, None].to(t.float64); pw = t.ones((b.nF, 1), dtype=t.float64); nW = pw.sum(0)
        f = b._estado(Wt, Mt, Y, pw, nW, False).cpu().numpy()
        rows_out.append(dict(replica=i, objetivo_gpu=float(f[0]), objetivo_cpu=float(f[1]), diferenca=float(f[0] - f[1]),
                             maior_diferenca_coef=float(np.max(np.abs(np.array(rg['coef']) - np.array(rc['coef'])))),
                             grad_max_gpu=rg['grad_max'], grad_max_cpu=rc['grad_max']))
        print(rows_out[-1], flush=True)
        del b
    d = np.array([r['diferenca'] for r in rows_out]); cdiff = np.array([r['maior_diferenca_coef'] for r in rows_out])
    big = cdiff > 1e-3
    res = dict(replicas_nos_dois=len(rows_out), discordantes_coef_acima_1e3=int(big.sum()),
               abs_diferenca_objetivo=dict(todas_max=float(np.max(np.abs(d))),
                                           discordantes_max=float(np.max(np.abs(d[big]))) if big.any() else None,
                                           discordantes_mediana=float(np.median(np.abs(d[big]))) if big.any() else None,
                                           concordantes_max=float(np.max(np.abs(d[~big]))) if (~big).any() else None),
               objetivo_mediano=float(np.median([r['objetivo_cpu'] for r in rows_out])),
               gpu_menor_em=int(np.sum(d < 0)), cpu_menor_em=int(np.sum(d > 0)),
               por_replica=[{k: r[k] for k in ('diferenca', 'maior_diferenca_coef')} for r in rows_out])
    a.saida.write_text(json.dumps(res, indent=1) + '\n')

if __name__ == '__main__':
    main()
