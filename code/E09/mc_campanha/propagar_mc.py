"""Propagate M3 fit uncertainty at fixed acquisition; only publish aggregates."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

from aquisicoes import candidate_keys, digest

HOST_HASH = '2d8209d25d50ed1b975aada11d65575db763228a0f393813515e8f0d7438a0a2'
XO_HASH = '9f7e07943243aad4372ddd12ca06c878bb05a8c5f660792511ee0f7b15d05398'
NPZ_HASH = '0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20'
RUN_HASH = '842d3cdb8377ea2c9d3d7f4c9c67e3dd31969ed1eb462120ab2aedbe61791cf1'
MAP_HASH = '3b5c1778efaf8c167db14563aff2e4e3e3daca70c639e6e32693b7a3eab8c820'
PANEL = 'private source revision'


def exposure(fit, X, O, groups):
    c = np.array(fit['coef']) / np.array(fit['escala'])
    m = np.array(fit['mu'])
    s = np.zeros(len(X))
    for i, idx in enumerate(groups):
        observed = O[:, idx].all(axis=1)
        for j in idx:
            s += np.where(observed, c[j] * (X[:, j] - m[j]), 0.)
        s += np.where(observed, 0., c[len(m) + i])
    return np.clip((s - fit['L']) / (fit['U'] - fit['L']), .05, 1.)


def ieq(v, e, h, theta, formula):
    eps = formula['epsilon']
    a, b = formula['a'], formula['b']
    vf, ef = np.maximum(v, eps), np.maximum(e, eps)
    x = vf ** a * ef ** b
    q = np.maximum(h, eps) * vf ** ((a*theta)/(x+theta)) * ef ** ((b*theta)/(x+theta))
    return np.round(100*np.minimum(1., q*formula['m_public']), 1), q, x


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('painel','run','linhagem','hosts','xo','npz','refits','saida'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--fim', type=int, default=199)
    a=p.parse_args()
    if subprocess.check_output(['git', '-C', a.painel,'rev-parse','HEAD'],text=True).strip() != PANEL:
        raise ValueError('producer revision mismatch')
    for path, checksum in ((a.hosts,HOST_HASH),(a.xo,XO_HASH),(a.npz,NPZ_HASH),(a.run,RUN_HASH),(a.linhagem,MAP_HASH)):
        if digest(path) != checksum:
            raise ValueError('input hash mismatch at '+path.name)
    sys.path.insert(0,str(a.painel/'ml'))
    import e_m3
    formula=e_m3.core_ieq().carregar_priors_ieq_v2_publico()['formula']
    keys, coverage = candidate_keys(a.run,a.linhagem)
    refs = sorted({ref for ref, _host in keys})
    with np.load(a.hosts,allow_pickle=True) as z:
        all_ref=z['ref']
        parent=np.isin(all_ref,refs)
        positions=np.flatnonzero(parent)
        host=z['host'][positions]
        pool=all_ref[positions]
        include=np.fromiter(((int(r),h) in keys for r,h in zip(pool,host)), dtype=bool, count=len(pool))
        positions=positions[include]
        ref=pool[include]
        host=host[include]
        apex=z['raiz'][positions]
        v=z['V'][positions]
        frozen_e=z['E_m3'][positions]
    with np.load(a.xo) as z:
        if z['host_sha256'].item() != HOST_HASH:
            raise ValueError('host set mismatch')
        X=z['X'][positions]
        O=z['O'][positions]
        names=z['names'].tolist()
    comp, ci=np.unique(ref,return_inverse=True)
    if len(set(zip(ref,host))) != len(ref):
        raise ValueError('duplicate aligned candidate')
    if len(comp) == 0:
        raise ValueError('empty population')
    with np.load(a.npz) as z:
        rows=np.searchsorted(z['ref'],comp)
        if not np.all(comp==z['ref'][rows]):
            raise ValueError('unknown company in scored population')
        h=z['max_ieq__m3__H'][rows][ci]
        theta=z['max_ieq__m3__theta'][rows][ci]
        ref_max=z['max_ieq__m3__IEQ'][rows]
        ref_q=z['max_ieq__m3__Q'][rows]
        ref_e=z['max_ieq__m3__E'][rows]
        ref_v=z['max_ieq__m3__V'][rows]
    baseline=json.loads((a.painel/'ml/pesos/e_m3_2026s2.json').read_text())
    if names != baseline['signals']:
        raise ValueError('signal order mismatch')
    groups=[[names.index(k) for k in g['signals']] for g in baseline['groups']]
    frozen=dict(mu=[baseline['slice_mean'][k] for k in names],
                escala=[baseline['slice_scale'][k] for k in names]+[g['unread_scale'] for g in baseline['groups']],
                coef=[baseline['coef_std'][k] for k in names]+[g['unread_coef_std'] for g in baseline['groups']],
                L=baseline['scale']['L'],U=baseline['scale']['U'])
    e=exposure(frozen,X,O,groups)
    if not np.allclose(e,frozen_e,rtol=0,atol=1e-12):
        raise ValueError('frozen E does not match the producer')
    score,q,x=ieq(v,e,h,theta,formula)
    order = np.lexsort((host,~apex,-x,-score,ci))
    first = order[np.r_[True,np.diff(ci[order])!=0]]
    same = (np.isclose(e[first],ref_e,atol=1e-12,rtol=0) & (v[first] == ref_v))
    if not np.allclose(q[first][same], ref_q[same], rtol=0, atol=1e-12) or not np.array_equal(score[first][same],ref_max[same]):
        raise ValueError('frozen Q/IEQ mismatch among matching reference inputs')
    coverage.update(empresas_com_host_elegivel=int(len(comp)), hosts_elegiveis=int(len(X)),
                    empresas_sem_candidato_elegivel=coverage['empresas_campanha'] - int(len(comp)),
                    empresas_com_mesmo_maximo_do_quadro_integral=int(np.sum(score[first] == ref_max)),
                    empresas_com_V_E_do_host_de_referencia_integral=int(np.sum(same)))
    matches = []
    scores = []
    selection_freq=np.zeros(len(ci))
    n_ties=[]
    valid=[]
    frozen_e_all = frozen_e
    host_e = []
    host_ieq = []
    fits = []
    for i in range(a.fim+1):
        r=json.loads((a.refits/f'rep{i:03d}.json').read_text())
        if not r['admitida']:
            continue
        e=exposure(r,X,O,groups)
        s,_,_=ieq(v,e,h,theta,formula)
        host_e.append(e.astype(np.float32))
        host_ieq.append(s.astype(np.float32))
        fits.append(r)
        maxima=np.full(len(comp),-np.inf)
        np.maximum.at(maxima,ci,s)
        selected=(s == maxima[ci])
        count=np.bincount(ci,weights=selected,minlength=len(comp))
        share=selected/count[ci]
        selection_freq += share
        matches.append(np.mean(share[first]))
        scores.append(maxima)
        valid.append(i)
        n_ties.append(np.mean(count>1))
    if not valid:
        raise ValueError('no admitted fits')
    scores=np.asarray(scores)
    bounds=np.quantile(scores,[.025,.975],axis=0)
    width=bounds[1]-bounds[0]
    freq=selection_freq/len(valid)
    maxfreq=np.zeros(len(comp)); np.maximum.at(maxfreq,ci,freq)
    normalization=np.bincount(ci,weights=freq)
    if not np.allclose(normalization,1.):
        raise ValueError('fractional tie weights did not sum to one per company')
    def summary(v, quantiles=(.1,.5,.9)):
        return {str(q): float(np.quantile(v,q)) for q in quantiles}
    def intervals(draws, point):
        # column by column blocks keep the sort copy small
        q = np.concatenate([np.quantile(draws[:, i:i+20000], [.025, .5, .975], axis=0)
                            for i in range(0, draws.shape[1], 20000)], axis=1)
        tol = 1e-4  # draws are stored in single precision
        return dict(largura_95=summary(q[2]-q[0], (.1,.25,.5,.75,.9,.95)),
                    mediana_das_replicas_menos_congelado=summary(q[1]-point, (.1,.5,.9)),
                    fracao_congelado_abaixo_do_intervalo=float(np.mean(point < q[0]-tol)),
                    fracao_congelado_acima_do_intervalo=float(np.mean(point > q[2]+tol)))
    host_e = np.asarray(host_e)
    host_ieq = np.asarray(host_ieq)
    host_summary = dict(E=intervals(host_e, frozen_e_all), IEQ=intervals(host_ieq, score))
    frozen_maxima = score[first]
    maxima_summary = intervals(scores, frozen_maxima)
    n_hosts = np.bincount(ci, minlength=len(comp))
    multi = n_hosts >= 2
    frozen_top = score == frozen_maxima[ci]
    frozen_share = 1. / np.bincount(ci, weights=frozen_top, minlength=len(comp))
    selection = dict(empresas_com_2_ou_mais_hosts=int(multi.sum()),
                     media_congelada_do_host_de_referencia=float(np.mean(frozen_share[multi])),
                     media_nas_replicas_do_host_de_referencia=float(np.mean(freq[first][multi])),
                     quantis_do_host_de_referencia=summary(freq[first][multi], (.1,.25,.5,.75,.9)),
                     fracao_referencia_abaixo_de_0_5=float(np.mean(freq[first][multi] < .5)),
                     fracao_referencia_pelo_menos_0_95=float(np.mean(freq[first][multi] >= .95)),
                     fracao_maior_frequencia_abaixo_de_0_5=float(np.mean(maxfreq[multi] < .5)))
    qs = (.025, .5, .975)
    coefficient_names = names + ['nao_lido_%d' % i for i in range(len(groups))]
    parameters = dict(L=summary(np.array([r['L'] for r in fits]), qs), U=summary(np.array([r['U'] for r in fits]), qs),
                      coeficientes_padronizados={name: dict(congelado=frozen['coef'][j], **summary(
                          np.array([r['coef'][j] for r in fits]), qs)) for j, name in enumerate(coefficient_names)})
    info=dict(hosts=host_summary, maximos=maxima_summary, selecao_host_critico=selection, parametros=parameters,
              cobertura=coverage, sha256=dict(hosts=HOST_HASH, xo=XO_HASH, congelado=NPZ_HASH,campanha=RUN_HASH,linhagem=MAP_HASH),
              replicas_planejadas=200, replicas_examinadas=a.fim+1,replicas_admitidas=len(valid),
              max_erro_E_congelado=float(np.max(np.abs(exposure(frozen,X,O,groups)-frozen_e))),
              mediana_maximos_congelados=float(np.median(score[first])),
              mediana_dos_maximos_por_replica_quantiles=summary(np.median(scores,axis=1),(.025,.5,.975)),
              largura_intervalo_individual_95=summary(width,(0,.25,.5,.75,.9,.95,1)),
              empresas_largura_zero=int(np.sum(width==0)),
              frequencia_selecao_referencia_s2_no_quadro_restrito=summary(freq[first]),
              media_frequencia_selecao_referencia_s2_no_quadro_restrito=float(np.mean(freq[first])),
              maior_frequencia_selecao_por_empresa=summary(maxfreq),
              fracao_com_empate_por_replica=summary(n_ties))

    # --- added by the audit: Monte Carlo error of the median width (bootstrap of the replicates) ---
    rng=np.random.default_rng(20261213)
    B=len(valid); med_obs=float(np.median(width))
    def medwidth(idx):
        sub=scores[idx]
        q=np.concatenate([np.quantile(sub[:, i:i+20000],[.025,.975],axis=0) for i in range(0,sub.shape[1],20000)],axis=1)
        return float(np.median(q[1]-q[0]))
    boots=np.array([medwidth(rng.integers(0,B,B)) for _ in range(300)])
    halves=[]
    for _ in range(30):
        perm=rng.permutation(B); h1,h2=perm[:B//2],perm[B//2:2*(B//2)]
        halves.append((medwidth(h1),medwidth(h2)))
    halves=np.array(halves)
    mc=dict(B=B,mediana_largura_observada=med_obs,boot_n=300,boot_media=float(boots.mean()),boot_dp=float(boots.std(ddof=1)),
            boot_ic95=[float(np.quantile(boots,.025)),float(np.quantile(boots,.975))],
            metades_n=30,metades_B=B//2,metades_media=float(halves.mean()),metades_dp=float(halves.std(ddof=1)),
            metades_dif_abs_media=float(np.mean(np.abs(halves[:,0]-halves[:,1]))))
    a.saida.write_text(json.dumps(dict(info=info,mc=mc),indent=2,allow_nan=False)+'\n')

if __name__ == '__main__':
    main()
