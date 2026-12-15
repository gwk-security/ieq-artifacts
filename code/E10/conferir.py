#!/usr/bin/env python3
"""E10 checks on the recovered host-level derivative (recorded revision): NPZ hash, the seven frozen fields of
the critical host, identity of the selection, reproduction of the published curve and missing-company bounds.
The registry is read only (host role). Only aggregates are written.

Usage: conferir.py --painel <panel at private source revision> --npz <frozen> --hosts <derivative> --publicado <private source revision curve csv>
                   --saida resultados/conferencia.json
"""
import argparse
import csv
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

NPZ_SHA = '0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20'
PANEL = 'private source revision'
N = (1, 2, 5, 10, 20, 50, 100)
REPS, BOOT = 500, 2000


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def seed(ref, rep):
    return int.from_bytes(hashlib.sha256(f'20261212|{ref}|{rep}'.encode()).digest()[:8], 'big')


def apexes(refs):
    sql = ('set default_transaction_read_only=on;\n'
           'select company_ref, host, role from registry.signal_values where set_id=1 and company_ref in (%s);'
           % ','.join(str(int(r)) for r in refs))
    out = subprocess.run(['docker', 'exec', '-i', 'registry-db-container', 'sh', '-c',
                          'psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -F "\t"'],
                         input=sql.encode(), capture_output=True, check=True).stdout.decode()
    return {(int(r), h): role == 'apex' for r, h, role in (x.split('\t') for x in out.splitlines() if x)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('painel', 'npz', 'hosts', 'publicado', 'saida'):
        p.add_argument('--' + k, type=Path, required=True)
    a = p.parse_args()
    if digest(a.npz) != NPZ_SHA:
        raise SystemExit('frozen NPZ hash mismatch')
    if subprocess.check_output(['git', '-C', a.painel, 'rev-parse', 'HEAD'], text=True).strip() != PANEL:
        raise SystemExit('producer revision mismatch')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(a.painel / 'ml'))
    import e_m3
    f = e_m3.core_ieq().carregar_priors_ieq_v2_publico()['formula']
    A, B, eps, m = f['a'], f['b'], f['epsilon'], f['m_public']
    with gzip.open(a.hosts, 'rt') as fh:
        rows = list(csv.DictReader(fh))
    ref = np.array([int(r['company_ref']) for r in rows])
    host = np.array([r['host'] for r in rows], dtype=object)
    col = {k: np.array([float(r[k]) for r in rows]) for k in ('V', 'E', 'H', 'Q', 'IEQ')}
    nread = np.array([int(r['sinais_lidos']) for r in rows])
    refs = np.unique(ref)
    role = apexes(refs)
    apex = np.array([role[(int(r), h)] for r, h in zip(ref, host)])
    vf, ef = np.maximum(col['V'], eps), np.maximum(col['E'], eps)
    col['x'] = vf ** A * ef ** B
    with np.load(a.npz, allow_pickle=True) as z:
        pos = np.searchsorted(z['ref'], refs)
        if not np.array_equal(z['ref'][pos], refs):
            raise SystemExit('company absent from the frozen NPZ')
        frozen = {k: z['max_ieq__m3__' + k][pos] for k in ('IEQ', 'Q', 'H', 'theta', 'x', 'V', 'E')}
    ci = np.searchsorted(refs, ref)
    theta = frozen['theta'][ci]
    q = np.maximum(col['H'], eps) * vf ** (A * theta / (col['x'] + theta)) * ef ** (B * theta / (col['x'] + theta))
    ieq = np.round(100 * np.minimum(1., q * m), 1)
    all_hosts = dict(hosts=len(rows), max_abs_diff_Q=float(np.max(np.abs(q - col['Q']))),
                     max_abs_diff_IEQ=float(np.max(np.abs(ieq - col['IEQ']))),
                     companies_with_one_H=int(sum(len(np.unique(col['H'][ci == i])) == 1 for i in range(len(refs)))))
    order = np.lexsort((host, ~apex, -col['x'], -col['IEQ'], ci))
    win = order[np.r_[True, np.diff(ci[order]) != 0]]
    col['theta'] = theta  # company level; confirmed for every host by the Q identity above
    fields = {}
    for k in ('IEQ', 'Q', 'H', 'x', 'V', 'E'):
        d = np.abs(col[k][win] - frozen[k])
        fields[k] = dict(max_abs_diff=float(d.max()), companies_exact=int(np.sum(d == 0)),
                         companies_within_1e8=int(np.sum(d <= 1e-8)))
    identity = dict(winner_is_apex=int(apex[win].sum()))
    n_full, n_ieq, n_key, vectors = [], [], [], 0
    for i, w in enumerate(win):
        idx = np.flatnonzero(ci == i)
        top = idx[col['IEQ'][idx] == col['IEQ'][w]]
        n_ieq.append(len(top))
        n_key.append(int(np.sum(col['x'][top] == col['x'][w])))
        n_full.append(int(np.sum(np.all([col[k][idx] == col[k][w] for k in ('V', 'E', 'H', 'Q', 'IEQ')], axis=0))))
    n_full, n_ieq, n_key = map(np.array, (n_full, n_ieq, n_key))
    identity.update(companies_unique_rounded_IEQ=int(np.sum(n_ieq == 1)),
                    companies_unique_IEQ_and_x=int(np.sum(n_key == 1)),
                    companies_unique_full_vector=int(np.sum(n_full == 1)),
                    largest_full_vector_tie=int(n_full.max()),
                    median_hosts_sharing_full_vector=float(np.median(n_full)),
                    host_name_stored_in_frozen_npz=False)

    # reproduction of the published curve from the recovered derivative
    per = []
    for i, r in enumerate(refs):
        idx = np.flatnonzero(ci == i)
        vals = col['IEQ'][idx[np.argsort(host[idx], kind='stable')]]
        row = np.empty((REPS, len(N)))
        for rep in range(REPS):
            run = np.maximum.accumulate(np.random.default_rng(seed(int(r), rep)).permutation(vals))
            row[rep] = run[np.array(N) - 1]
        per.append(row.mean(axis=0))
    per = np.array(per)
    rng = np.random.default_rng(20261213)
    curve = []
    for j, n in enumerate(N):
        boot = np.array(
            [per[rng.integers(0, len(per), size=len(per)), j].mean() for _ in range(BOOT)])
        curve.append([n, len(per), round(float(per[:, j].mean()), 8), round(float(np.quantile(boot, .025)), 8),
                      round(float(np.quantile(boot, .975)), 8)])
    with a.publicado.open() as fh:
        pub = [[int(r['n']), int(r['empresas']), float(r['media_max_ieq']), float(r['ic95_inf']),
                float(r['ic95_sup'])] for r in csv.DictReader(fh) if r['coorte'] == 'elegivel']
    contrast = per[:, -1] - per[:, 0]
    k, total = len(refs), 52
    miss = total - k
    bounds = dict(companies_in_cohort=total, companies_linked=k,
                  mean_contrast_linked=float(contrast.mean()),
                  contrast_min_max_linked=[float(contrast.min()), float(contrast.max())],
                  bounds_on_cohort_mean_contrast=[float(contrast.sum() / total),
                                                  float((contrast.sum() + 100 * miss) / total)],
                  bounds_on_cohort_mean_max_by_n={str(n): [float(per[:, j].sum() / total),
                                                           float((per[:, j].sum() + 100 * miss) / total)]
                                                  for j, n in enumerate(N)})
    hosts_n = np.bincount(ci)
    info = dict(sha256=dict(frozen_npz=digest(a.npz), host_derivative=digest(a.hosts)), producer_commit=PANEL,
                companies=k, scored_hosts=len(rows),
                hosts_per_company=dict(min=int(hosts_n.min()), median=float(np.median(hosts_n)), max=int(hosts_n.max())),
                all_hosts_formula_check=all_hosts, critical_host_fields=fields, selection_identity=identity,
                curve=curve, curve_reproduces_published=bool(np.allclose(curve, pub, atol=1e-8, rtol=0)),
                curve_max_abs_diff=float(np.max(np.abs(np.array(curve) - np.array(pub)))),
                missing_company_bounds=bounds,
                hosts_with_all_21_signals=int(np.sum(nread == 21)))
    a.saida.write_text(json.dumps(info, indent=2) + '\n')
    print(json.dumps(info, indent=2))


if __name__ == '__main__':
    main()
