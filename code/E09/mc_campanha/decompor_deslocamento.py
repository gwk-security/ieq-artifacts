"""Decomposition of the replicate shift of the company maximum (campaign frame, existing refits, no new fit); aggregates only.

Per company c and admitted replicate b, with h0 the frozen critical host:
  Delta = M_b - M_0 = [S_b(h0) - S_0(h0)] + [max_h S_b(h) - S_b(h0)]   (host term + switch gain, the latter >= 0).
Ties of the frozen maximum are kept two ways: h0 = producer tie-break, and the average over all tied frozen hosts.
Also explains the companies whose campaign-frame maximum differs from the full S2-frame maximum."""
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
    # frozen score of every eligible host of these companies in the full frame (not only campaign candidates)
    with np.load(a.hosts,allow_pickle=True) as z:
        pall=np.flatnonzero(parent)
        ref_all=all_ref[pall]; v_all=z['V'][pall]; e_all=z['E_m3'][pall]; host_all=z['host'][pall]
    with np.load(a.npz) as z:
        rows_all=np.searchsorted(z['ref'],ref_all)
        ok=(rows_all<len(z['ref']))
        ok[ok]=z['ref'][rows_all[ok]]==ref_all[ok]
        h_all=z['max_ieq__m3__H'][rows_all[ok]]; t_all=z['max_ieq__m3__theta'][rows_all[ok]]
    s_all,_,_=ieq(v_all[ok],e_all[ok],h_all,t_all,formula)
    ci_all=np.searchsorted(comp,ref_all[ok]); inc=(ci_all<len(comp))
    inc[inc]=comp[ci_all[inc]]==ref_all[ok][inc]
    full_max=np.full(len(comp),-np.inf); np.maximum.at(full_max,ci_all[inc],s_all[inc])
    camp_max=score[first]
    diff=camp_max!=ref_max
    cand_set=set(zip(ref.tolist(),host.tolist()))
    # host of the full-frame maximum: is it a campaign candidate?
    best_full={}
    for r_,hh,s_ in zip(ref_all[ok][inc],host_all[ok][inc],s_all[inc]):
        if s_==full_max[np.searchsorted(comp,r_)]:
            best_full.setdefault(int(r_),[]).append(hh)
    causes=dict(total=int(diff.sum()),
        campanha_menor=int(np.sum(camp_max<ref_max)), campanha_maior=int(np.sum(camp_max>ref_max)),
        recomputado_integral_igual_referencia=int(np.sum(diff & np.isclose(full_max,ref_max,atol=1e-9))),
        host_maximo_integral_fora_dos_candidatos_da_campanha=int(sum(1 for c in np.flatnonzero(diff)
            if not any((int(comp[c]),hh) in cand_set for hh in best_full.get(int(comp[c]),[])))),
        diferenca_absoluta=dict(mediana=float(np.median(np.abs(camp_max-ref_max)[diff])) if diff.any() else 0.,
                                maxima=float(np.max(np.abs(camp_max-ref_max)[diff])) if diff.any() else 0.),
        n_hosts_campanha_mediana_nas_diferentes=float(np.median(np.bincount(ci,minlength=len(comp))[diff])) if diff.any() else 0.,
        n_hosts_campanha_mediana_nas_iguais=float(np.median(np.bincount(ci,minlength=len(comp))[~diff])))
    # replicate host scores (float64 so the identity is exact)
    reps=[]
    for i in range(a.fim+1):
        r=json.loads((a.refits/f'rep{i:03d}.json').read_text())
        if r['admitida']:
            reps.append(ieq(v,exposure(r,X,O,groups),h,theta,formula)[0])
    S=np.asarray(reps)                                  # replicates x hosts
    B=S.shape[0]; n=len(comp)
    M=np.full((B,n),-np.inf)
    for b in range(B):
        np.maximum.at(M[b],ci,S[b])
    M0=camp_max
    tied=(score==M0[ci])                                # frozen-tied hosts
    k=np.bincount(ci,weights=tied,minlength=n)
    A1=S[:,first]-M0                                    # host term at producer h0
    G1=M-S[:,first]                                     # switch gain at producer h0
    W=tied/k[ci]
    A2=np.stack([np.bincount(ci,weights=W*(S[b]-score),minlength=n) for b in range(B)])
    G2=M-np.stack([np.bincount(ci,weights=W*S[b],minlength=n) for b in range(B)])
    D=M-M0
    ident=dict(max_abs_erro_h0=float(np.max(np.abs(D-(A1+G1)))),max_abs_erro_empates=float(np.max(np.abs(D-(A2+G2)))),
               ganho_negativo_minimo=float(min(G1.min(),G2.min())))
    # mean per-host shift of all hosts, for comparison with the critical host
    allhost=np.bincount(ci,weights=(S-score).mean(axis=0),minlength=n)/np.bincount(ci,minlength=n)
    nh=np.bincount(ci,minlength=n)
    rng=np.random.default_rng(20261213)
    def stat(mask,nb=2000):
        idx=np.flatnonzero(mask)
        cols=dict(delta=D.mean(0),termo_host_h0=A1.mean(0),ganho_troca_h0=G1.mean(0),
                  termo_host_empates=A2.mean(0),ganho_troca_empates=G2.mean(0),deslocamento_medio_todos_hosts=allhost)
        out=dict(empresas=int(len(idx)),fracao_replicas_com_troca=float(np.mean(G1[:,idx]>0)),
                 mediana_por_empresa_da_mediana_de_delta=float(np.median(np.median(D[:,idx],axis=0))))
        draws=rng.integers(0,len(idx),size=(nb,len(idx)))
        for key,v_ in cols.items():
            x=v_[idx]; bm=x[draws].mean(1)
            out[key]=dict(media=float(x.mean()),ic95=[float(np.quantile(bm,.025)),float(np.quantile(bm,.975))])
        return out
    estratos={'1':nh==1,'2-5':(nh>=2)&(nh<=5),'6-20':(nh>=6)&(nh<=20),'>20':nh>20}
    res=dict(replicas_admitidas=int(B),empresas=int(n),hosts=int(len(ci)),empresas_com_empate_no_maximo_congelado=int(np.sum(k>1)),
             identidade=ident,todas=stat(np.ones(n,bool)),por_n_hosts={s:stat(m) for s,m in estratos.items()},
             mesmo_maximo_do_quadro_integral=stat(~diff),maximos_diferentes_do_quadro_integral=causes)
    a.saida.write_text(json.dumps(res,indent=1)+'\n')
    print(json.dumps(res,indent=1))

if __name__ == '__main__':
    main()
