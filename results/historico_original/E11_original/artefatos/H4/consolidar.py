import json, statistics as st, os
import sys
D = sys.argv[1] if len(sys.argv) > 1 else "artefatos"
SIZES = [5000, 10000, 19000, 40000, 80000]
SEEDS = [20261108, 1, 2, 3, 4]

def ld(p):
    with open(os.path.join(D, p)) as f:
        return json.load(f)

def sd(xs):
    return st.stdev(xs) if len(xs) > 1 else 0.0

out = {}
for n in SIZES:
    m3 = {}
    for s in SEEDS:
        p = f"m3_{n}_{s}.json" if s != 20261108 else f"m3_{n}_20261108.json"
        if not os.path.exists(os.path.join(D, p)):
            continue
        d = ld(p)
        m3[s] = d
    bag = ld(f"bag_{n}_20261108.json")
    aucs = [m3[s]["b"]["AUC"] for s in m3]
    devs = [m3[s]["b"]["desvio"] for s in m3]
    # coefficient stability across seeds (SD per coefficient, averaged)
    cols = len(next(iter(m3.values()))["theta_padronizado"])
    coef_sd = st.mean(sd([m3[s]["theta_padronizado"][j] for s in m3]) for j in range(cols))
    out[n] = dict(
        n_seeds=len(m3), empresas_fatia=bag["empresas_fatia"], hosts_fatia=bag["hosts_fatia"],
        positivos_fatia=bag["positivos_fatia"],
        lambda_por_seed={s: m3[s]["lambda"] for s in m3},
        m3_auc_seed0=m3[20261108]["b"]["AUC"], m3_auc_mean=st.mean(aucs), m3_auc_sd=sd(aucs),
        m3_auc_min=min(aucs), m3_auc_max=max(aucs),
        m3_dev_seed0=m3[20261108]["b"]["desvio"], m3_dev_mean=st.mean(devs), m3_dev_sd=sd(devs),
        m3_dev_por_empresa_mean=st.mean(devs)/138614,
        m3_hl_seed0=m3[20261108]["b"]["hosmer_lemeshow_decis"],
        bag_auc=bag["b"]["AUC"], bag_dev=bag["b"]["desvio"], bag_hl=bag["b"]["hosmer_lemeshow_decis"],
        par_bag_minus_m3_auc_seed0=bag["b"]["AUC"]-m3[20261108]["b"]["AUC"],
        par_bag_minus_m3_dev_seed0=bag["b"]["desvio"]-m3[20261108]["b"]["desvio"],
        coef_sd_medio_m3_entre_seeds=coef_sd,
        bag_membros=bag["membros"],
        segundos_m3_seed0=m3[20261108]["segundos"], segundos_bag=bag["segundos"],
    )

print("common (all executions):", ld("m3_19000_20261108.json")["comum"])
for n in SIZES:
    o = out[n]
    print(f"\n== n={n}  slice: companies={o['empresas_fatia']} hosts={o['hosts_fatia']} pos={o['positivos_fatia']}  seeds={o['n_seeds']}")
    for k, v in o.items():
        if k in ("n_seeds","empresas_fatia","hosts_fatia","positivos_fatia"): continue
        print(f"   {k}: {v}")
print("\nMarginal M3 gains (mean AUC) between sizes:")
prev = None
for n in SIZES:
    if prev: print(f"   {prev}->{n}: {out[n]['m3_auc_mean']-out[prev]['m3_auc_mean']:+.4f}   bag: {out[n]['bag_auc']-out[prev]['bag_auc']:+.4f}")
    prev = n
