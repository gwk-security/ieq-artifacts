#!/usr/bin/env python3
"""E12 full-population lineage audit and profile counterfactual.

Company-level material is read into memory only. Versioned outputs are aggregated.
The registry access is a read-only SELECT and uses the producer's SQL definitions.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
NPZ = Path('<local-path>')
PANEL = Path('<local-path>')
MAP = Path('<local-path>')
OUT = ROOT / 'saidas'
EXPECTED = '0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20'
REFS_SQL = """SELECT o.gwk_id, m.company_ref
  FROM registry.observed_companies o JOIN registry.legacy_company_map m USING (company_ref)
 WHERE o.gwk_id IS NOT NULL"""
EMPRESAS_SQL = """WITH vivos AS (
    SELECT s.gwk_id, s.attribute, s.value, s.id
      FROM public.statements s
     WHERE s.attribute IN ('size', 'isic') AND s.value IS NOT NULL
       AND NOT EXISTS (SELECT FROM public.statements c WHERE c.corrects_statement_id = s.id)
), por_empresa AS (
    SELECT gwk_id,
           (array_agg(value ORDER BY id DESC) FILTER (WHERE attribute = 'size'))[1] AS porte,
           string_agg(value, '|' ORDER BY id) FILTER (WHERE attribute = 'isic') AS isic
      FROM vivos GROUP BY gwk_id
)
SELECT o.gwk_id, coalesce(p.porte, ''), coalesce(p.isic, '')
  FROM (SELECT DISTINCT gwk_id FROM registry.observed_companies WHERE gwk_id IS NOT NULL) o
  LEFT JOIN por_empresa p USING (gwk_id)
 ORDER BY o.gwk_id"""


def registry_isic(npz_refs: set[int]) -> tuple[dict[int, str], dict]:
    """Reproduce SQL_REFS + SQL_EMPRESAS; never emit raw rows to logs or files."""
    query = f"""SET default_transaction_read_only = on;
WITH refs AS ({REFS_SQL}),
vivos AS (
    SELECT s.gwk_id, s.attribute, s.value, s.id
      FROM public.statements s
     WHERE s.attribute IN ('size', 'isic') AND s.value IS NOT NULL
       AND NOT EXISTS (SELECT FROM public.statements c WHERE c.corrects_statement_id = s.id)
), por_empresa AS (
    SELECT gwk_id,
           (array_agg(value ORDER BY id DESC) FILTER (WHERE attribute = 'size'))[1] AS porte,
           string_agg(value, '|' ORDER BY id) FILTER (WHERE attribute = 'isic') AS isic
      FROM vivos GROUP BY gwk_id
), empresas AS (
    SELECT o.gwk_id, coalesce(p.porte, '') AS porte, coalesce(p.isic, '') AS isic
      FROM (SELECT DISTINCT gwk_id FROM registry.observed_companies WHERE gwk_id IS NOT NULL) o
      LEFT JOIN por_empresa p USING (gwk_id)
)
SELECT json_build_array(r.company_ref, coalesce(e.isic, ''))::text
  FROM refs r LEFT JOIN empresas e USING (gwk_id)
 ORDER BY r.company_ref;"""
    cmd = ['docker', 'exec', '-i', 'registry-db-container', 'sh', '-c',
           'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -X -A -t -v ON_ERROR_STOP=1']
    done = subprocess.run(cmd, input=query, text=True, capture_output=True, check=False)
    if done.returncode:
        raise RuntimeError('consulta read-only falhou: ' + done.stderr[-1200:])
    values: dict[int, list[str]] = {}
    all_rows = 0
    for line in done.stdout.splitlines():
        if not line or line == 'SET':
            continue
        ref, code = json.loads(line)
        ref = int(ref)
        all_rows += 1
        if ref in npz_refs:
            values.setdefault(ref, []).append(str(code or ''))
    duplicates = sum(len(v) > 1 for v in values.values())
    one = {r: codes[0] for r, codes in values.items() if len(codes) == 1}
    return one, {'producer_rows': all_rows, 'target_refs_returned': len(values),
                 'target_ref_duplicate_rows': duplicates}


def restricted_map_audit(refs: set[int]) -> dict:
    slugs: set[str] = set()
    mapped_refs: set[int] = set()
    duplicate_ref_rows = duplicate_slug_rows = malformed_rows = 0
    for raw in MAP.read_text(encoding='utf-8').splitlines():
        parts = raw.split('\t')
        if len(parts) != 2:
            continue  # psql command status line in the restricted export
        slug, ref_text = parts
        try:
            ref = int(ref_text)
        except ValueError:
            malformed_rows += 1
            continue
        duplicate_ref_rows += ref in mapped_refs
        duplicate_slug_rows += slug in slugs
        mapped_refs.add(ref)
        slugs.add(slug)
    return {'map_rows_valid': len(mapped_refs), 'map_rows_malformed': malformed_rows,
            'duplicate_ref_rows': int(duplicate_ref_rows), 'duplicate_slug_rows': int(duplicate_slug_rows),
            'npz_refs_in_map': len(refs & mapped_refs), 'npz_refs_missing_map': len(refs - mapped_refs)}


def parts(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, np.ndarray)):
        vals = [str(v).strip() for v in value]
    else:
        vals = str(value).strip().split('|')
    return [v for v in vals if v]


def load_profiles():
    tdpath = PANEL / '<private-source-path>'
    thpath = PANEL / '<private-source-path>'
    with tdpath.open(newline='', encoding='utf-8') as f:
        td = {r['isic4']: r for r in csv.DictReader(f)}
    with thpath.open(newline='', encoding='utf-8') as f:
        th = {r['isic4']: r for r in csv.DictReader(f)}
    secfile = PANEL / '<private-source-path>'
    sections: dict[str, list[str]] = {}
    active = None
    with secfile.open(newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            code = row['Code'].strip()
            if code.isalpha():
                active = code.upper()
                sections[active] = []
            elif len(code) == 2 and active:
                sections[active].append(code)

    def resolve(code: str) -> list[str]:
        code = code.strip()
        if code.isalpha():
            return [p for p in sections.get(code.upper(), []) if p in td or p in th]
        for n in (4, 3, 2):
            if len(code) >= n and code[:n] in (td.keys() | th.keys()):
                return [code[:n]]
        return []
    return td, th, resolve


def evidence_summary(td_path: Path):
    with td_path.open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    def counts(field):
        return dict(sorted(Counter(r[field] for r in rows).items()))
    horizons = {}
    for field in ('td_baixo', 'td_central', 'td_alto', 'td_estresse_alto'):
        vals = [float(r[field]) for r in rows if r[field].strip()]
        horizons[field] = {'n': len(vals), 'min': min(vals) if vals else None,
                           'max': max(vals) if vals else None}
    legal_path = PANEL / '<private-source-path>'
    with legal_path.open(newline='', encoding='utf-8') as f:
        legal = list(csv.DictReader(f))
    return {'perfis_td': len(rows), 'origem_td': counts('origem_td'), 'confianca': counts('confianca'),
            'sem_prazo': counts('sem_prazo'), 'horizontes_anos': horizons,
            'fontes_regulatorias': {'registros': len(legal),
                'tipo_periodo': dict(sorted(Counter(r['period_type'] for r in legal).items())),
                'jurisdicao': dict(sorted(Counter(r['jurisdiction'] for r in legal).items())),
                'permanent_yes': sum(r['permanent'].lower() == 'yes' for r in legal),
                'finite_min_years': sum(bool(r['period_years_min'].strip()) for r in legal)}}


def num(row, *keys):
    for key in keys:
        val = (row or {}).get(key, '').strip()
        if val:
            return float(val)
    return None


def profiles_for_company(codes, td, theta, resolve):
    """Return aggregated T_D low/central/high and minimum profile theta, plus reason."""
    if not codes:
        return None, 'sem_isic'
    profiles = []
    for code in codes:
        ps = resolve(code)
        if not ps:
            return None, 'codigo_sem_perfil'
        profiles.extend(ps)
    profiles = sorted(set(profiles))
    tvals = []
    lambdas = []
    for p in profiles:
        tr, hr = td.get(p), theta.get(p)
        if tr is None or hr is None:
            return None, 'perfil_sem_parametro'
        vals = [num(tr, 'td_baixo'), num(tr, 'td_central'), num(tr, 'td_alto', 'td_estresse_alto')]
        if any(v is None for v in vals):
            return None, 'td_incompleto'
        lam, d_ext = num(hr, 'lambda0_idx'), num(hr, 'd_ext')
        if lam is None or d_ext is None:
            return None, 'theta_incompleto'
        tvals.append(vals)
        lambdas.append(lam * (1 + 0.3 * d_ext))
    td_company = np.max(np.asarray(tvals, dtype=float), axis=0)
    theta_company = max(0.05, (1 / (2035 - 2026)) / max(lambdas) * 4.1)
    return (td_company, theta_company, max(lambdas)), None


def score(v, e, td, theta, eps=.05, mult=1.15, cap=1.0):
    h = 1 / (1 + np.exp(-.2197 * (2026 + td - 2038)))
    vf, ef, hf = np.maximum(v, eps), np.maximum(e, eps), np.maximum(h, eps)
    x = vf * np.sqrt(ef)
    b = theta / (x + theta)
    g = .5 * theta / (x + theta)
    return 100 * np.minimum(cap, mult * hf * np.power(vf, b) * np.power(ef, g))


def class_id(x):
    return np.searchsorted([20., 40., 60., 80.], x, side='right')


def tie_pairs(x):
    _, counts = np.unique(x, return_counts=True)
    return sum(int(n) * (int(n) - 1) // 2 for n in counts)


def average_ranks(x):
    _, inv, counts = np.unique(x, return_inverse=True, return_counts=True)
    starts = np.cumsum(np.r_[0, counts[:-1]])
    return starts[inv] + (counts[inv] + 1) / 2.0


def compare(base, alt):
    pairs = len(base) * (len(base) - 1) // 2
    tb, ta = tie_pairs(base), tie_pairs(alt)
    _, both_counts = np.unique(np.column_stack((base, alt)), axis=0, return_counts=True)
    both = sum(int(n) * (int(n) - 1) // 2 for n in both_counts)
    comparable = pairs - tb - ta + both
    # Count discordant pairs in O(n log n), excluding ties in either score.
    order = np.argsort(base, kind='mergesort')
    b, a = base[order], alt[order]
    _, inv = np.unique(a, return_inverse=True)
    ranks = inv + 1
    bit = np.zeros(len(np.unique(a)) + 1, dtype=np.int64)
    freq = np.zeros_like(bit)
    def add(i):
        while i < len(bit):
            bit[i] += 1; i += i & -i
    def query(i):
        total = 0
        while i:
            total += bit[i]; i -= i & -i
        return total
    discordant = seen = 0
    start = 0
    while start < len(b):
        end = start + 1
        while end < len(b) and b[end] == b[start]:
            end += 1
        for j in range(start, end):
            rank = int(ranks[j])
            discordant += seen - query(rank)
        for j in range(start, end):
            rank = int(ranks[j]); add(rank); freq[rank] += 1
        seen += end - start
        start = end
    den = math.sqrt(max(0, (pairs - tb) * (pairs - ta)))
    tau = float((comparable - 2 * discordant) / den) if den else float('nan')
    rb, ra = average_ranks(base), average_ranks(alt)
    rho = float(np.corrcoef(rb, ra)[0, 1])
    trans = np.zeros((5, 5), dtype=np.int64)
    cb, ca = class_id(base), class_id(alt)
    np.add.at(trans, (cb, ca), 1)
    delta = alt - base
    return {'n': len(base), 'pares_totais': pairs, 'pares_comparaveis': comparable,
            'pares_empatados_base': tb, 'pares_empatados_cenario': ta,
            'pares_empatados_ambos': both, 'pares_discordantes': discordant,
            'fracao_inversoes': discordant / comparable if comparable else None,
            'kendall_tau_b': tau, 'spearman_rho': rho,
            'mudancas_classe': int(np.count_nonzero(cb != ca)),
            'fracao_mudanca_classe': float(np.mean(cb != ca)), 'transicao_classes': trans.tolist(),
            'delta_p01_p05_p50_p95_p99': np.quantile(delta, [.01, .05, .5, .95, .99]).tolist(),
            'delta_min_max': [float(delta.min()), float(delta.max())]}


def main():
    digest = hashlib.sha256(NPZ.read_bytes()).hexdigest()
    if digest != EXPECTED:
        raise SystemExit('NPZ hash different from the pre-registration')
    with np.load(NPZ, allow_pickle=True) as z:
        refs = z['ref'].astype(np.int64)
        raw_values = z['isic'].copy()
        raw_codes = [parts(v) for v in raw_values]
        sectors = [str(v) for v in z['setor']]
        v, e = z['max_ieq__m3__V'].copy(), z['max_ieq__m3__E'].copy()
    refset = set(map(int, refs))
    map_audit = restricted_map_audit(refset)
    db, db_stats = registry_isic(refset)

    exact = set_equal = 0
    missing = empty = mismatched = representation = 0
    by_stratum = {k: {'n': 0, 'set_equal': 0, 'text_equal': 0, 'db_empty': 0,
                      'db_missing_or_ambiguous': 0, 'set_mismatch': 0}
                  for k in ('vazio', 'unico', 'multiplo')}
    joined_codes: list[list[str] | None] = []
    stratum_codes = np.array([len(c) for c in raw_codes], dtype=int)
    for i, ref in enumerate(map(int, refs)):
        raw = raw_codes[i]
        st = 'vazio' if not raw else ('unico' if len(raw) == 1 else 'multiplo')
        row = by_stratum[st]; row['n'] += 1
        val = db.get(ref)
        if val is None:
            missing += 1; row['db_missing_or_ambiguous'] += 1
            joined_codes.append(None); continue
        dbparts = parts(val)
        joined_codes.append(dbparts)
        if not dbparts:
            empty += 1; row['db_empty'] += 1
        raw_text = str(raw_values[i]) if raw_values[i] is not None else ''
        if val == raw_text:
            exact += 1; row['text_equal'] += 1
        # Set comparison discards ordering and duplicate codes, as preregistered.
        if set(raw) == set(dbparts):
            set_equal += 1; row['set_equal'] += 1
            if val != raw_text:
                representation += 1
        else:
            mismatched += 1; row['set_mismatch'] += 1
    accepted = set_equal == len(refs) and missing == 0 and db_stats['target_ref_duplicate_rows'] == 0
    audit = {'schema': 'E12-linhagem-v1', 'npz_sha256': digest, 'populacao_npz': len(refs),
             'isic_npz': {'vazio': int(np.count_nonzero(stratum_codes == 0)),
                          'unico': int(np.count_nonzero(stratum_codes == 1)),
                          'multiplo': int(np.count_nonzero(stratum_codes > 1))},
             'mapa_restrito': map_audit, 'consulta_produtor': db_stats,
             'reconstrucao': {'refs_com_linha_unica': len(db), 'sem_linha_ou_ambigua': missing,
                              'isic_reconstruido_vazio': empty, 'conjuntos_iguais': set_equal,
                              'taxa_concordancia_conjuntos': set_equal / len(refs),
                              'igualdade_textual': exact, 'mesmo_conjunto_representacao_diferente': representation,
                              'divergencia_conjunto': mismatched, 'por_estrato_npz': by_stratum},
             'aceite_100_por_cento': accepted}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'auditoria_linhagem.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'populacao': len(refs), 'concordancia_conjuntos': set_equal,
                      'sem_linha_ou_ambigua': missing, 'aceite': accepted}, ensure_ascii=False))
    if not accepted:
        print('Integral counterfactual not executed: lineage acceptance <100%.')
        return

    td, theta, resolve = load_profiles()
    paramsets, reasons, param_reason = [], Counter(), []
    for codes in joined_codes:
        value, reason = profiles_for_company(codes or [], td, theta, resolve)
        paramsets.append(value)
        param_reason.append(reason)
        if reason:
            reasons[reason] += 1
    valid = np.array([p is not None for p in paramsets]) & np.isfinite(v) & np.isfinite(e)
    estimate_by_stratum = {k: {'n': 0, 'parametros_completos': 0, 've_finitos': 0, 'estimaveis': 0,
                               'motivos': {}} for k in ('vazio', 'unico', 'multiplo')}
    for i, ncode in enumerate(stratum_codes):
        key = 'vazio' if ncode == 0 else ('unico' if ncode == 1 else 'multiplo')
        row = estimate_by_stratum[key]; row['n'] += 1
        row['parametros_completos'] += paramsets[i] is not None
        ve_finite = bool(np.isfinite(v[i]) and np.isfinite(e[i]))
        row['ve_finitos'] += ve_finite
        row['estimaveis'] += bool(valid[i])
        why = param_reason[i] or (None if ve_finite else 've_nao_finito')
        if why:
            row['motivos'][why] = row['motivos'].get(why, 0) + 1
    idx = np.flatnonzero(valid)
    base_td = np.array([paramsets[i][0][1] for i in idx])
    base_theta = np.array([paramsets[i][1] for i in idx])
    lambda_eff = np.array([paramsets[i][2] for i in idx])
    vv, ee = v[idx], e[idx]
    base = score(vv, ee, base_td, base_theta)
    results = {}
    for name, pos in (('td_baixo', 0), ('td_central', 1), ('td_alto', 2)):
        tds = np.array([paramsets[i][0][pos] for i in idx])
        for factor in (.5, 1., 2.):
            results[f'{name}_theta_x{factor:g}'] = compare(base, score(vv, ee, tds, base_theta * factor))
    sens = {}
    for eps in (.01, .05, .10):
        # The epsilon convention floors V/E and the operational theta formula.
        theta_eps = np.maximum(eps, (1 / (2035 - 2026)) / np.maximum(eps, lambda_eff) * 4.1)
        sens[f'piso_{eps:g}'] = compare(base, score(vv, ee, base_td, theta_eps, eps=eps))
    for mult in (1., 1.15, 1.30):
        sens[f'multiplicador_{mult:g}'] = compare(base, score(vv, ee, base_td, base_theta, mult=mult))
    for cap in (.90, 1., 1.10):
        sens[f'teto_{cap:g}'] = compare(base, score(vv, ee, base_td, base_theta, cap=cap))
    n_sector = Counter(sectors[i] for i in idx)
    summary = {'schema': 'E12-populacao-integral-v1', 'npz_sha256': digest,
               'populacao_alvo': len(refs), 'n_estimavel_completo': int(valid.sum()),
               'n_nao_estimavel_parametro_ou_ve': int(len(refs) - valid.sum()),
               'motivos_nao_estimabilidade': dict(sorted(reasons.items())),
               'estimabilidade_por_estrato_npz': estimate_by_stratum,
               'setores_distintos_estimaveis': len(n_sector), 'n_estimavel_por_setor': dict(sorted(n_sector.items())),
               'base': {'n': len(base), 'classes': np.bincount(class_id(base), minlength=5).tolist(),
                        'quantis_ieq_p01_p05_p50_p95_p99': np.quantile(base, [.01,.05,.5,.95,.99]).tolist()},
               'contrafactual_td_theta': results, 'sensibilidade': sens,
               'evidencia_td': evidence_summary(PANEL / '<private-source-path>'),
               'fundamento': 'Scenarios describe sensitivity to the parametrization, not economic validity or risk prediction.'}
    (OUT / 'resultados_integral.json').write_text(
        json.dumps(summary, indent=2, ensure_ascii=False,
                   default=lambda x: x.item() if isinstance(x, np.generic) else str(x)) + '\n')
    with (OUT / 'resumo_integral.csv').open('w', newline='', encoding='utf-8') as f:
        fields = ['familia', 'cenario', 'n', 'pares_totais', 'pares_comparaveis', 'pares_discordantes',
                  'fracao_inversoes', 'kendall_tau_b', 'spearman_rho', 'mudancas_classe',
                  'fracao_mudanca_classe', 'delta_p01', 'delta_p50', 'delta_p99']
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for family, rows in (('td_theta', results), ('sensibilidade', sens)):
            for name, row in rows.items():
                q = row['delta_p01_p05_p50_p95_p99']
                w.writerow({'familia': family, 'cenario': name, 'n': row['n'],
                            **{k: row[k] for k in fields[3:11]},
                            'delta_p01': q[0], 'delta_p50': q[2], 'delta_p99': q[4]})
    print(json.dumps({'estimavel': int(valid.sum()), 'nao_estimavel': len(refs)-int(valid.sum()),
                      'motivos': reasons, 'setores': len(n_sector)}, ensure_ascii=False))
    for name, row in results.items():
        print(name, row['fracao_inversoes'], row['fracao_mudanca_classe'], row['kendall_tau_b'])
    for name, row in sens.items():
        print(name, row['fracao_inversoes'], row['fracao_mudanca_classe'], row['kendall_tau_b'])


if __name__ == '__main__':
    main()
