"""S2: reverse-causality check. REACH positives are split by the time between the first REACH publication and the
company's first collection; the AUC of the bagged E model (slice-only fit) against all held-out negatives is
computed per group (development part of the held-out base; the confirmatory set is excluded).
Inputs: <saida>/reach_datas.tsv (gwk_id, min, max first_published_on) and coleta_datas.tsv (gwk_id, first, last
collection date), both exported from the registry. Run: python ml/s2_temporal.py <saida> -> <saida>/temporal.json"""
import json, sys
from datetime import date
from pathlib import Path
import numpy as np
from sklearn.metrics import roc_auc_score
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ML_fechamento as F
saida = Path(sys.argv[1])
ler = lambda f: {l.split("\x02")[0]: l.rstrip("\n").split("\x02")[1:] for l in open(saida / f) if l.strip()}
reach, col = ler("reach_datas.tsv"), ler("coleta_datas.tsv")
b = F._base(saida)
gids = np.load(saida / "base.npz")["gwk_ids"]
reps = F._reps(saida)
p = F.sigmoid(b.logits_base(np.array([x["w"] for x in reps]), np.array([x["m"] for x in reps]))).mean(1)
conf = set(np.load(saida / "confirmatoria_ids.npy").tolist())
dev = np.array([(not b.fatia[i]) and (i not in conf) for i in range(b.N)])
lag = np.full(b.N, np.nan)
for i, g in enumerate(gids):
    if g in reach and g in col:
        lag[i] = (date.fromisoformat(col[g][0]) - date.fromisoformat(reach[g][0])).days
neg = dev & (b.y == 0)
grupos = {"depois_da_coleta": lag <= 0, "ate_1_ano_antes": (lag > 0) & (lag <= 365),
          "1_a_2_anos_antes": (lag > 365) & (lag <= 730), "2_a_4_anos_antes": (lag > 730) & (lag <= 1461),
          "mais_de_4_anos_antes": lag > 1461}
out = {"modelo": "bagged E (30 members, slice-only), no size covariates", "negativos_dev": int(neg.sum()), "grupos": {}}
for n, m in grupos.items():
    pos = dev & (b.y == 1) & m
    if pos.sum() < 5:
        out["grupos"][n] = {"positivos": int(pos.sum())}; continue
    sel = pos | neg
    auc = roc_auc_score(b.y[sel], p[sel])
    # bootstrap SE of the AUC over positives
    rng = np.random.default_rng(1); ip = np.flatnonzero(pos); ineg = np.flatnonzero(neg)
    bs = [roc_auc_score(np.r_[np.ones(len(ip)), np.zeros(len(ineg))], np.r_[p[rng.choice(ip, len(ip))], p[ineg]]) for _ in range(200)]
    out["grupos"][n] = {"positivos": int(pos.sum()), "AUC": float(auc), "AUC_ep": float(np.std(bs)),
                        "p_medio_positivos": float(p[pos].mean())}
    print(n, int(pos.sum()), round(auc, 3), "+-", round(float(np.std(bs)), 3), flush=True)
out["p_medio_negativos"] = float(p[neg].mean())
F._gravar(saida / "temporal.json", out)
