#!/usr/bin/env python3
"""E08: agreement between the two reads of the same target (output of parear_tls.py). Aggregates only.
Intervals are percentile intervals of a company (archive directory) cluster bootstrap.

Usage: analisar_pares.py --privado <dir> --bruto <campaign dir> --saida resultados/concordancia.json
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from parear_tls import CAMPOS, erro, estado, loads, texto

BOOT, SEED = 2000, 20261212
F = {k: i for i, k in enumerate(CAMPOS)}


def cluster_ci(comp, num):
    """Proportion num/n with a percentile interval from resampling companies."""
    _, c = np.unique(comp, return_inverse=True)
    n = np.bincount(c).astype(float)
    s = np.bincount(c, weights=num)
    rng = np.random.default_rng(SEED)
    k = len(n)
    draws = np.empty(BOOT)
    for b in range(BOOT):
        ix = rng.integers(0, k, k)
        draws[b] = s[ix].sum() / n[ix].sum()
    return dict(n=int(n.sum()), companies=k, agree=float(s.sum() / n.sum()),
                ci95=[float(np.quantile(draws, .025)), float(np.quantile(draws, .975))])


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in ca) / n ** 2
    return float((po - pe) / (1 - pe)) if pe < 1 else None


def compare(rows, field, only_ok=True):
    """rows: (company, archive state, campaign state)."""
    i = F[field]
    sel = [(c, x[i], y[i]) for c, x, y in rows
           if (not only_ok or (x[0] == y[0] == 'ok')) and x[i] is not None and y[i] is not None]
    if len(sel) < 30:
        return dict(n=len(sel), estimable=False)
    out = cluster_ci(np.array([s[0] for s in sel]), np.array([s[1] == s[2] for s in sel], float))
    out['kappa'] = kappa([s[1] for s in sel], [s[2] for s in sel])
    return out


def block(rows):
    if len(rows) < 30:
        return dict(n=len(rows), estimable=False)
    out = dict(pairs=len(rows), read_status=compare(rows, 'status', only_ok=False))
    for field in ('versao_maxima', 'versao_minima', 'cert_fingerprint', 'certificado_algoritmo', 'cert_key_size',
                  'cert_issuer', 'cert_self_signed', 'cert_san_count', 'suites_shor'):
        out[field] = compare(rows, field)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('privado', 'bruto', 'saida'):
        p.add_argument('--' + k, type=Path, required=True)
    a = p.parse_args()
    path = a.privado / 'pares_tls.jsonl'
    best = {}
    total = 0
    with path.open() as f:
        for line in f:
            r = json.loads(line)
            total += 1
            if r[1] not in best or (r[3], r[0]) < (best[r[1]][3], best[r[1]][0]):
                best[r[1]] = r
    pairs = [best[h] for h in sorted(best)]
    rows = [(r[0], tuple(r[7]), tuple(r[8])) for r in pairs]
    days = np.array([(r[4] - r[3]) / 86400 for r in pairs])
    day = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%d')
    out = dict(sha256_pairs=hashlib.sha256(path.read_bytes()).hexdigest(), pair_rows=total,
               distinct_targets=len(pairs),
               archive_read_dates=dict(sorted(Counter(day(r[3]) for r in pairs).items())),
               campaign_read_dates=dict(sorted(Counter(day(r[4]) for r in pairs).items())),
               lag_days=dict(quantiles={str(q): float(np.quantile(days, q)) for q in (0, .1, .25, .5, .75, .9, 1)},
                             fraction_campaign_read_after_archive_read=float(np.mean(days > 0))),
               apex_targets=int(sum(r[2] for r in pairs)))
    out['status_archive_to_campaign'] = {f'{x}->{y}': n for (x, y), n in
                                 sorted(Counter((e[0], c[0]) for _, e, c in rows).items())}
    # Chronological reading. The table above is in archive->campaign order (file order), not time order.
    # lag_days = campaign read time minus archive read time: negative means the archive read is the LATER one.
    chron = Counter()
    for r in pairs:
        first, second = (r[8][0], r[7][0]) if r[4] < r[3] else (r[7][0], r[8][0])
        chron[(first, second)] += 1
    out['status_chronological_first_to_second'] = {f'{x}->{y}': n for (x, y), n in sorted(chron.items())}
    out['status_chronological_by_order'] = {
        'archive_read_later': int(sum(r[4] < r[3] for r in pairs)),
        'campaign_read_later': int(sum(r[4] > r[3] for r in pairs)),
        'same_time': int(sum(r[4] == r[3] for r in pairs))}
    out['status_failure_to_success'] = int(sum(n for (x, y), n in chron.items() if x != 'ok' and y == 'ok'))
    out['status_success_to_failure'] = int(sum(n for (x, y), n in chron.items() if x == 'ok' and y != 'ok'))
    out['method_archive_to_campaign'] = {f'{x}->{y}': n for (x, y), n in
                                 Counter((e[F['fonte']], c[F['fonte']]) for _, e, c in rows).most_common(12)}
    ok = [r for r in rows if r[1][0] == r[2][0] == 'ok']
    out['all_pairs'] = block(rows)
    out['same_method'] = block([r for r in rows if r[1][F['fonte']] == r[2][F['fonte']]])
    out['different_method'] = block([r for r in rows if r[1][F['fonte']] != r[2][F['fonte']]])
    fp = F['cert_fingerprint']
    same = [r for r in ok if r[1][fp] and r[1][fp] == r[2][fp]]
    changed = [r for r in ok if r[1][fp] and r[2][fp] and r[1][fp] != r[2][fp]]
    out['both_ok_same_certificate'] = block(same)
    out['both_ok_certificate_changed'] = block(changed)
    out['by_campaign_node'] = {vm: block([x for x, r in zip(rows, pairs) if r[5] == vm])
                            for vm in sorted({r[5] for r in pairs})}
    bins = [(-1e9, 0), (0, 14), (14, 30), (30, 45), (45, 1e9)]
    out['by_lag_days'] = {f'({lo:g},{hi:g}]': block([x for x, d in zip(rows, days) if lo < d <= hi])
                          for lo, hi in bins}
    out['apex'] = block([x for x, r in zip(rows, pairs) if r[2]])
    out['not_apex'] = block([x for x, r in zip(rows, pairs) if not r[2]])

    # all reads of the later campaign, by node: different targets, so a coverage description, not repeatability
    node = defaultdict(Counter)
    errors = defaultdict(Counter)
    for arq in sorted((a.bruto / 'resultados').glob('*.jsonl.zst')):
        vm = arq.name.split('.')[1]
        for line in texto(arq).split('\n'):
            if not line.strip():
                continue
            e = estado(loads(loads(line)['linha']).get('camada_publica', {}).get('tls'))
            node[vm][e[0] if e else 'absent'] += 1
            node[vm]['method:' + e[F['fonte']] if e else 'method:absent'] += 1
    out['campaign_reads_by_node'] = {vm: dict(sorted(c.items())) for vm, c in sorted(node.items())}

    reps = [json.loads(x) for x in (a.privado / 'repetidos_bruto.jsonl').read_text().splitlines()]
    w = [(h, tuple(x[3]), tuple(y[3])) for h, x, y in reps]
    lag = np.array([abs(y[0] - x[0]) / 3600 for _, x, y in reps])
    within = dict(pairs=len(reps), same_node=int(sum(x[1] == y[1] for _, x, y in reps)),
                  same_lot=int(sum(x[2] == y[2] for _, x, y in reps)),
                  lag_hours_median=float(np.median(lag)) if len(lag) else None,
                  lag_hours_max=float(lag.max()) if len(lag) else None,
                  status_agree=int(sum(x[0] == y[0] for _, x, y in w)),
                  both_ok=int(sum(x[0] == y[0] == 'ok' for _, x, y in w)))
    for field in ('versao_maxima', 'cert_fingerprint', 'suites_shor', 'fonte'):
        i = F[field]
        sel = [(x[i], y[i]) for _, x, y in w if x[i] is not None and y[i] is not None]
        within[field] = dict(n=len(sel), agree=int(sum(x == y for x, y in sel)))
    out['repeats_inside_campaign'] = within
    a.saida.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
