"""Company bootstrap with the frozen M3 fitting code. Write only aggregate fit parameters."""
import argparse
import gc
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

PANEL = 'private source revision'
SEED = 20261212
LAM = 0.01


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


class FixedGroups:
    """numpy stand-in while ``Base`` is built: signal groups come from the frozen model, not from the draw."""

    def __init__(self, ids):
        self.ids = iter(ids)

    def __getattr__(self, name):
        return getattr(np, name)

    def packbits(self, _read_column):
        return np.array([next(self.ids)], dtype=np.uint8)


def build_base(fit, path, dev, ids):
    if ids is None:
        return fit.Base(path, dev=dev)
    fit.np = FixedGroups(ids)
    try:
        return fit.Base(path, dev=dev)
    finally:
        fit.np = np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('painel', 'base', 'fatia', 'privado', 'saida'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--inicio', type=int, default=0)
    parser.add_argument('--fim', type=int, default=199)
    parser.add_argument('--dev', choices=('cpu', 'cuda'), default='cpu',
                        help='use one device for a whole output directory; do not mix replicas')
    parser.add_argument('--grupos-fixos', action='store_true',
                        help='sensitivity: keep the frozen 15 read groups even if a draw cannot tell two apart')
    args = parser.parse_args()
    os.umask(0o077)
    if subprocess.check_output(['git', '-C', args.painel, 'rev-parse', 'HEAD'], text=True).strip() != PANEL:
        raise ValueError('unexpected producer revision')
    sys.path.insert(0, str(args.painel / 'ml'))
    import torch
    if args.dev == 'cuda' and not torch.cuda.is_available():
        raise ValueError('cuda requested but not available')
    import e_m3 as estimator
    import ML_fechamento as fit
    torch.set_num_threads(args.threads)
    root = args.painel / '<private-source-path>'
    cpu = json.loads((root / 'refit_m3/e_artefato_refit.json').read_text())
    frozen = json.loads((root / 'M3_congelado.json').read_text())
    source = cpu['provenance']
    if digest(args.base) != source['base_sha256']:
        raise ValueError('calibration cache hash mismatch')
    ids = set(json.loads(args.fatia.read_text())['companies'])
    if estimator._ids_sha256(ids) != source['slice']['companies_sha256']:
        raise ValueError('calibration company hash mismatch')
    with np.load(args.base) as z:
        mask = z['fatia']
        if set(z['gwk_ids'][mask]) != ids:
            raise ValueError('cache and slice members differ')
        all_comp = z['comp']
        hosts = mask[all_comp]
        companies = np.flatnonzero(mask)
        comp = np.searchsorted(companies, all_comp[hosts])
        if np.any(np.diff(comp) < 0):
            raise ValueError('company rows must be consecutive')
        X = z['X'][hosts]
        O = z['O'][hosts]
        apex = z['raiz'][hosts]
        y = z['y'][mask]
        nomes = z['nomes']
    if list(nomes) != frozen['sinais'] or len(companies) != 19000 or y.sum() != 187:
        raise ValueError('slice design mismatch')
    n = len(y)
    ndom = np.bincount(comp, minlength=n)
    first = np.r_[0, np.cumsum(ndom)[:-1]]
    fixed_ids = None
    if args.grupos_fixos:
        group_of = {name: g for g, members in enumerate(frozen['grupos_leitura']) for name in members}
        fixed_ids = [group_of[str(name)] for name in nomes]
        if any(np.any(O[:, j] != O[:, fixed_ids.index(g)]) for j, g in enumerate(fixed_ids)):
            raise ValueError('frozen groups do not share one read mask on the full slice')
    rng = np.random.Generator(np.random.PCG64(SEED))
    args.saida.mkdir(parents=True, exist_ok=True)
    for i in range(-1, args.fim + 1):
        pick = np.arange(n) if i < 0 else rng.integers(0, n, n)
        if i >= 0 and i < args.inicio:
            continue
        output = args.saida / ('referencia.json' if i < 0 else f'rep{i:03d}.json')
        if output.exists():
            continue
        # Stack complete company clusters. Rebuild all standardisations on this draw.
        counts = ndom[pick]
        rows = np.repeat(first[pick] - np.r_[0, np.cumsum(counts)[:-1]], counts) + np.arange(counts.sum())
        with tempfile.NamedTemporaryFile(dir=args.privado, suffix='.npz') as tmp:
            np.savez(tmp, X=X[rows], O=O[rows], raiz=apex[rows], y=y[pick], nomes=nomes,
                     fatia=np.ones(n, dtype=bool), comp=np.repeat(np.arange(n), counts),
                     porte=np.full(n, '', dtype='U1'))
            tmp.flush()
            b = build_base(fit, Path(tmp.name), args.dev, fixed_ids)
        groups = [[b.nomes[j] for j in g] for g in b.grupos]
        if groups != frozen['grupos_leitura'] or b.P != 36 or not b.apex_completo:
            result = {'replica': i, 'admitida': False, 'motivo': 'design'}
        else:
            estimator.penalizar(b)
            # Keep the convergence information for the same two starts as the canonical routine.
            native_newton = b.ajustar_newton
            diagnostics = {}
            def newton(*a, **kw):
                ans = native_newton(*a, **kw)
                diagnostics.update(W=ans['W'], n_iter=ans['n_iter'])
                return ans
            b.ajustar_newton = newton
            w, _, grad = estimator._ajusta(b, LAM, np.ones((n, 1)))
            j = int(np.flatnonzero(np.all(w[0] == diagnostics['W'], axis=1))[0])
            n_iter = int(diagnostics['n_iter'][j])
            art = estimator.artefato_de_base(b, w, LAM, id_='e09', status='candidate', proveniencia={})
            result = dict(replica=i, admitida=bool(n_iter < fit.MAX_ITER and np.isfinite(w).all() and
                          np.isfinite(b.escala).all() and np.isfinite(grad[0])), n_iter=n_iter,
                          grad_max=float(grad[0]), n_positivos=int(y[pick].sum()), n_hosts=int(len(rows)),
                          mu=b.mu.tolist(), escala=b.escala.tolist(), coef=w[0, 2:].tolist(),
                          intercepto=float(w[0, 0]), tau=math.exp(max(float(w[0, 1]), fit.LOG_TAU_MIN)),
                          L=art['scale']['L'], U=art['scale']['U'])
            if i < 0:
                result.update(base_sha256=source['base_sha256'], empresas_sha256=source['slice']['companies_sha256'],
                              fatia_sha256=digest(args.fatia), grupos=groups, sinais=b.nomes,
                              desvio_cpu=estimator.comparar(art, cpu),
                              desvio_congelado=estimator.comparar(art, json.loads((args.painel/'ml/pesos/e_m3_2026s2.json').read_text())))
                if not (np.allclose(b.mu, frozen['media_fatia'], rtol=0, atol=1e-12) and
                        np.allclose(b.escala, frozen['escala_fatia'], rtol=0, atol=1e-12)):
                    raise ValueError('historical standardisation disagrees')
            del newton, native_newton
            b.ajustar_newton = None
        del b
        if args.dev == 'cuda':
            # Base holds reference cycles; without this the slice Hessian buffers pile up on the card.
            gc.collect()
            torch.cuda.empty_cache()
        temp = output.with_suffix('.tmp')
        temp.write_text(json.dumps(result, allow_nan=False) + '\n')
        temp.replace(output)
        print(i, 'admitida', result['admitida'], flush=True)


if __name__ == '__main__':
    main()
