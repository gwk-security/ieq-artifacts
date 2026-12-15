#!/usr/bin/env python3
"""E12-A aggregated subpopulation analysis; reads frozen NPZ and local GWK panel tables."""
from __future__ import annotations
import csv, hashlib, json, math, sys
from collections import Counter
from pathlib import Path

import numpy as np

NPZ = Path('<local-path>')
PANEL = Path('<local-path>')
TD_CSV = PANEL / '<private-source-path>'
TH_CSV = PANEL / '<private-source-path>'
OUT = Path('E12/saidas')
EXPECTED = '0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20'


def csvmap(path):
    with path.open(newline='', encoding='utf-8') as f:
        return {r['isic4']: r for r in csv.DictReader(f)}


def number(row, *keys):
    for k in keys:
        v = row.get(k, '').strip()
        if v:
            return float(v)
    return None


def profiles_for(code, td_profiles):
    code = str(code).strip()
    if code.isalpha():
        # Section codes resolve to all represented divisions per the panel engine.
        secfile = PANEL / '<private-source-path>'
        divisions = []
        section = None
        with secfile.open(newline='', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                c = r['Code'].strip()
                if c.isalpha():
                    section = c
                elif len(c) == 2 and section == code.upper() and c in td_profiles:
                    divisions.append(c)
        return divisions
    for n in (4, 3, 2):
        if len(code) >= n and code[:n] in td_profiles:
            return [code[:n]]
    return []


def score(v, e, td, theta, eps=.05, mult=1.15, cap=1.0):
    h = 1.0 / (1.0 + np.exp(-0.2197 * (2026 + td - 2038)))
    vf, ef, hf = np.maximum(v, eps), np.maximum(e, eps), np.maximum(h, eps)
    x = vf * np.sqrt(ef)
    beta = theta / (x + theta)
    gamma = .5 * theta / (x + theta)
    q = hf * np.power(vf, beta) * np.power(ef, gamma)
    return 100.0 * np.minimum(cap, mult * q)


def classes(x):
    return np.searchsorted(np.array([20., 40., 60., 80.]), x, side='right')


def pair_metrics(base, alt):
    # Count discordant/comparable pairs in O(n log n), excluding ties on either score.
    order = np.argsort(base, kind='mergesort')
    b = base[order]
    a = alt[order]
    uniq, inv = np.unique(a, return_inverse=True)
    ranks = inv + 1
    bit = np.zeros(len(uniq) + 1, dtype=np.int64)
    freq = np.zeros(len(uniq) + 1, dtype=np.int64)
    def add(tree, i):
        while i < len(tree):
            tree[i] += 1
            i += i & -i
    def query(tree, i):
        total = 0
        while i:
            total += tree[i]
            i -= i & -i
        return total
    disc = comp = seen = 0
    start = 0
    while start < len(b):
        end = start + 1
        while end < len(b) and b[end] == b[start]:
            end += 1
        for j in range(start, end):
            r = int(ranks[j])
            less_or_equal_prior = query(bit, r)
            tied_prior = freq[r]
            disc += seen - less_or_equal_prior
            comp += seen - tied_prior
        for j in range(start, end):
            r = int(ranks[j]); add(bit, r); freq[r] += 1
        seen += end - start
        start = end
    changes = classes(base) != classes(alt)
    trans = np.zeros((5, 5), dtype=np.int64)
    np.add.at(trans, (classes(base), classes(alt)), 1)
    pairs = len(base) * (len(base) - 1) // 2
    ties_base = sum(int(c) * (int(c)-1) // 2 for c in Counter(base).values())
    ties_alt = sum(int(c) * (int(c)-1) // 2 for c in Counter(alt).values())
    both = 0
    joint = Counter(zip(base.tolist(), alt.tolist()))
    both = sum(int(c) * (int(c)-1) // 2 for c in joint.values())
    denom = math.sqrt(max(0, (pairs-ties_base)*(pairs-ties_alt)))
    tau = float((pairs-ties_base-ties_alt+both - 2*disc) / denom) if denom else float('nan')
    def average_ranks(x):
        vals, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
        starts = np.cumsum(np.r_[0, cnt[:-1]])
        return (starts[inv] + (cnt[inv] + 1) / 2.0)
    rb, ra = average_ranks(base), average_ranks(alt)
    rho = float(np.corrcoef(rb, ra)[0, 1])
    delta = alt - base
    return {
        'n': int(len(base)), 'pares_totais': int(pairs),
        'pares_empatados_base': int(ties_base), 'pares_empatados_cenario': int(ties_alt),
        'pares_empatados_ambos': int(both), 'pares_comparaveis': int(comp),
        'pares_excluidos_por_empate': int(pairs-comp),
        'pares_discordantes': int(disc), 'fracao_inversoes': float(disc / comp) if comp else None,
        'kendall_tau_b': tau, 'spearman_rho': rho,
        'fracao_mudanca_classe': float(changes.mean()),
        'mudancas_classe': int(changes.sum()),
        'transicao_classes_20_40_60_80': trans.tolist(),
        'delta_ieq_quantis_p01_p05_p50_p95_p99': np.quantile(delta, [0.01,.05,.5,.95,.99]).tolist(),
        'delta_ieq_min_max': [float(delta.min()), float(delta.max())],
    }


def main():
    digest = hashlib.sha256(NPZ.read_bytes()).hexdigest()
    if digest != EXPECTED:
        raise SystemExit(f'NPZ SHA mismatch: {digest}')
    td_profiles, theta_profiles = csvmap(TD_CSV), csvmap(TH_CSV)
    with np.load(NPZ, allow_pickle=True) as z:
        codes_raw = z['isic']
        code_list = []
        for val in codes_raw:
            if val is None:
                code_list.append([])
            elif isinstance(val, (list, tuple, np.ndarray)):
                code_list.append([str(x).strip() for x in val if str(x).strip()])
            else:
                code_list.append([x.strip() for x in str(val).split('|') if x.strip()])
        counts = Counter(len(x) for x in code_list)
        singles = np.array([len(x) == 1 for x in code_list], dtype=bool)
        indices = np.flatnonzero(singles)
        codes = [code_list[i][0] for i in indices]
        resolved = []
        missing_td = missing_theta = no_profile = 0
        for code in codes:
            ps = profiles_for(code, td_profiles)
            if not ps:
                no_profile += 1; resolved.append(None); continue
            # Single-code section codes are exceptional; follow engine rule by taking max TD
            # and max effective lambda profile from that section's divisions.
            tdrows = [(p, td_profiles[p]) for p in ps if number(td_profiles[p], 'td_central') is not None]
            throws = [(p, theta_profiles[p]) for p in ps if p in theta_profiles]
            if not tdrows:
                missing_td += 1
            if not throws:
                missing_theta += 1
            if not tdrows or not throws:
                resolved.append(None); continue
            trow = lambda key: max((number(r, key) for _, r in tdrows if number(r, key) is not None), default=None)
            # Match core.isic.theta_empresa: select greatest lambda0_idx*(1+.3*D_ext).
            ptheta, throw = max(throws, key=lambda pair: number(pair[1], 'lambda0_idx') * (1 + .3 * number(pair[1], 'd_ext')))
            lam_eff = number(throw, 'lambda0_idx') * (1 + .3 * number(throw, 'd_ext'))
            theta = max(.05, (1 / (2035 - 2026)) / max(.05, lam_eff) * 4.1)
            lo, mid, hi = trow('td_baixo'), trow('td_central'), trow('td_alto')
            if hi is None:
                hi = trow('td_estresse_alto')
            if lo is None or mid is None or hi is None:
                missing_td += 1; resolved.append(None); continue
            resolved.append((lo, mid, hi, theta, lam_eff))
        valid = np.array([r is not None for r in resolved], dtype=bool)
        valid_indices = indices[valid]
        params = [r for r in resolved if r is not None]
        v = z['max_ieq__m3__V'][valid_indices]
        e = z['max_ieq__m3__E'][valid_indices]
        profiles_n = len(indices)
        sectors = [str(x) for x, keep in zip(z['setor'], singles) if keep]
        sectors_counts = Counter(sectors)
        base_td = np.array([r[1] for r in params], dtype=float)
        base_th = np.array([r[3] for r in params], dtype=float)
        lambda_eff = np.array([r[4] for r in params], dtype=float)
        base = score(v, e, base_td, base_th)
        results = {}
        for label, tpos in [('td_baixo',0),('td_central',1),('td_alto',2)]:
            for tmul in (.5,1.,2.):
                key=f'{label}_theta_x{tmul:g}'
                alt=score(v,e,np.array([r[tpos] for r in params]),base_th*tmul)
                results[key]=pair_metrics(base,alt)
        sens = {}
        for eps in (.01,.05,.10):
            theta_eps=np.maximum(eps,(1/(2035-2026))/np.maximum(eps,lambda_eff)*4.1)
            sens[f'epsilon_{eps:g}']=pair_metrics(base,score(v,e,base_td,theta_eps,eps=eps))
        for mult in (1.,1.15,1.30):
            sens[f'multiplicador_{mult:g}']=pair_metrics(base,score(v,e,base_td,base_th,mult=mult))
        for cap in (.90,1.,1.10):
            sens[f'teto_{cap:g}']=pair_metrics(base,score(v,e,base_td,base_th,cap=cap))
        payload={
          'schema':'E12-A-subpopulacao-v1','npz_sha256':digest,
          'universo_npz':int(len(codes_raw)), 'subpopulacao_codigo_unico':int(counts[1]),
          'nao_estimaveis_multicodigo':int(sum(vv for nn,vv in counts.items() if nn>1)),
          'nao_estimaveis_isic_vazio':int(counts[0]),
          'setores_distintos_na_subpopulacao':len(sectors_counts),
          'n_por_setor':dict(sorted(sectors_counts.items())),
          'nao_estimaveis_sem_perfil':int(no_profile),
          'nao_estimaveis_sem_td':int(missing_td), 'nao_estimaveis_sem_theta':int(missing_theta),
          'n_estimavel_com_parametros':int(valid.sum()),
          'n_alvo_subpopulacao':profiles_n,
          'parametros':{'ano_coleta':2026,'mu_s_H':2038,'k_h':0.2197,
             'gamma_ext':.3,'ano_migracao_theta':2035,'theta_regime_scale':4.1,
             'a':1.,'b':.5,'m_base':1.15,'epsilon_base':.05,'teto_base':1.,
             'valores_ieq_sem_arredondamento':True},
          'referencias_locais':{'td_profiles_csv':str(TD_CSV),'theta_profiles_csv':str(TH_CSV),
             'engine_isic_py':str(PANEL/'<private-source-path>'),
             'engine_ieq_py':str(PANEL/'<private-source-path>')},
          'base':{'n':int(valid.sum()),'classes':[int(x) for x in np.bincount(classes(base),minlength=5)],
                  'quantis_ieq_p01_p05_p50_p95_p99':np.quantile(base,[.01,.05,.5,.95,.99]).tolist()},
          'cenarios_td_theta_vs_base':results,'sensibilidade_vs_base':sens,
          'limite': 'Results represent only the estimable single-code subpopulation; do not generalize to multi-code, empty or the S2 population.'
        }
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'resultados_subpopulacao.json').write_text(json.dumps(payload,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    import csv as _csv
    with (OUT/'resumo_cenarios.csv').open('w',newline='',encoding='utf-8') as f:
        w=_csv.DictWriter(f,fieldnames=['familia','cenario','n','pares_totais','pares_empatados_base','pares_empatados_cenario','pares_empatados_ambos','pares_comparaveis','pares_discordantes','fracao_inversoes','kendall_tau_b','spearman_rho','mudancas_classe','fracao_mudanca_classe','delta_p01','delta_p50','delta_p99'])
        w.writeheader()
        for family, rows in [('td_theta',results),('sensibilidade',sens)]:
            for name,m in rows.items():
                q=m['delta_ieq_quantis_p01_p05_p50_p95_p99']
                w.writerow({'familia':family,'cenario':name,'n':m['n'],'pares_totais':m['pares_totais'],'pares_empatados_base':m['pares_empatados_base'],'pares_empatados_cenario':m['pares_empatados_cenario'],'pares_empatados_ambos':m['pares_empatados_ambos'],'pares_comparaveis':m['pares_comparaveis'],'pares_discordantes':m['pares_discordantes'],'fracao_inversoes':m['fracao_inversoes'],'kendall_tau_b':m['kendall_tau_b'],'spearman_rho':m['spearman_rho'],'mudancas_classe':m['mudancas_classe'],'fracao_mudanca_classe':m['fracao_mudanca_classe'],'delta_p01':q[0],'delta_p50':q[2],'delta_p99':q[4]})
    print(json.dumps({k:payload[k] for k in ['universo_npz','subpopulacao_codigo_unico','nao_estimaveis_multicodigo','nao_estimaveis_isic_vazio','nao_estimaveis_sem_perfil','nao_estimaveis_sem_td','nao_estimaveis_sem_theta','n_estimavel_com_parametros','setores_distintos_na_subpopulacao']},ensure_ascii=False))
    for key,val in results.items():
        print(key, 'inv=',val['fracao_inversoes'],'class=',val['fracao_mudanca_classe'],'tau=',val['kendall_tau_b'])
    for key,val in sens.items():
        print(key, 'inv=',val['fracao_inversoes'],'class=',val['fracao_mudanca_classe'],'tau=',val['kendall_tau_b'])

if __name__=='__main__': main()
