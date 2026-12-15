#!/usr/bin/env python3
"""E05: frozen M3 at the pre-registered cutoffs, controls, and the separate label-leakage arm. Aggregates only.

Inputs: reconstruir.py cutoff files, the frozen feature base (E09 derived copy), confirmatory ids, the Sentinela
matches and registry identifiers (read only). Writes saidas/resultados.json.
"""
import datetime as dt
import hashlib
import json
import math
import subprocess
import sys
import types
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PANEL = Path("<local-path>")
DERIVED = Path("<local-path>")
OUT = DERIVED / "E05"
BASE = DERIVED / "E09/base.npz"
CONF = Path("<local-path>")
MATCHES = PANEL / "<private-source-path>"
SLICE20 = PANEL / "<private-source-path>"
M3 = json.loads((HERE.parents[1] / "s2_fechamento/dados/M3_congelado.json").read_text())
CUTS = ["2026-08-31", "2026-09-30", "2026-10-31"]
TODAY = dt.date(2026, 12, 12)
SEED, REPS = 20261212, 10_000
FITTER = "closing-version"

sys.path[:0] = [str(PANEL), str(PANEL / "ml")]
import materializacao_registry as MR  # noqa: E402

OPTS = MR.opcoes_conexao(None)


def query(sql):
    raw = MR.copiar(sql, OPTS, timeout=600).decode()
    return [line.split("\x02") for line in raw.split("\n") if line]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------ scoring
P = len(M3["colunas"])
SIG = len(M3["sinais"])
THETA = np.array(M3["theta_padronizado"])
MU, SCALE = np.array(M3["media_fatia"]), np.array(M3["escala_fatia"])
REP = [M3["sinais"].index(g[0]) for g in M3["grupos_leitura"]]


def company_logit(X, O, comp, n, theta, b0, tau, indicators_only=False):
    a = np.zeros(len(comp))
    for j in range(P):
        if j < SIG:
            if indicators_only:
                continue
            col = np.where(O[:, j], X[:, j].astype(np.float64) - MU[j], 0.0)
        else:
            col = (~O[:, REP[j - SIG]]).astype(np.float64)
        a += col / SCALE[j] * theta[j]
    top = np.full(n, -np.inf)
    np.maximum.at(top, comp, a / tau)
    total = np.zeros(n)
    np.add.at(total, comp, np.exp(a / tau - top[comp]))
    return b0 + tau * (top + np.log(total) - np.log(np.bincount(comp, minlength=n)))


def sigmoid(s):
    return 1 / (1 + np.exp(-s))


# ------------------------------------------------------------------ metrics
class Auc:
    """Company-weighted ROC AUC with ties, fast enough for a company bootstrap."""

    def __init__(self, score, y):
        self.order = np.argsort(score, kind="stable")
        s = score[self.order]
        self.start = np.flatnonzero(np.r_[True, s[1:] != s[:-1]])
        self.y = y[self.order]

    def __call__(self, w):
        w = w[self.order]
        pos = np.add.reduceat(np.where(self.y, w, 0), self.start)
        neg = np.add.reduceat(np.where(self.y, 0, w), self.start)
        den = pos.sum() * neg.sum()
        return float((pos * (np.cumsum(neg) - 0.5 * neg)).sum() / den) if den else float("nan")


def bootstrap(scores, y):
    """AUC and percentile 95% CI of each score; paired differences against the first one."""
    n = len(y)
    f = {k: Auc(v, y) for k, v in scores.items()}
    draws = {k: np.empty(REPS) for k in f}
    rng = np.random.default_rng(SEED)
    for r in range(REPS):
        w = np.bincount(rng.integers(0, n, n), minlength=n)
        for k in f:
            draws[k][r] = f[k](w)
    one = np.ones(n, int)
    ci = lambda x: [round(float(v), 4) for v in np.nanpercentile(x, [2.5, 97.5])]
    first = next(iter(f))
    out = {k: {"auc": round(f[k](one), 4), "ci95": ci(draws[k])} for k in f}
    for k in list(f)[1:]:
        out[k][f"{first}_minus_this"] = {"difference": round(f[first](one) - f[k](one), 4),
                                         "ci95": ci(draws[first] - draws[k])}
    return out


def probability_metrics(p, y):
    q = np.argsort(p, kind="stable")
    bins = np.array_split(q, 10)
    base = y.mean()
    top = np.argsort(-p, kind="stable")[: len(p) // 10]
    return {"brier": float(np.mean((p - y) ** 2)),
            "brier_constant_at_observed_rate_hindsight": float(base * (1 - base)),
            "mean_predicted": float(p.mean()), "observed_rate": float(base),
            "calibration_deciles": [{"mean_predicted": round(float(p[b].mean()), 6),
                                     "observed_rate": round(float(y[b].mean()), 6),
                                     "events": int(y[b].sum()), "companies": len(b)} for b in bins],
            "top_decile_lift": float(y[top].mean() / base) if base else None,
            "top_decile_events": int(y[top].sum())}


# ------------------------------------------------------------------ labels and populations
def labels():
    import pyarrow.parquet as pq
    gwk_of_slug, ref_of = {}, {}
    for slug, ref, gwk in query("SELECT m.legacy_slug, m.company_ref, o.gwk_id FROM registry.legacy_company_map m "
                                "JOIN registry.observed_companies o USING (company_ref) WHERE o.gwk_id IS NOT NULL"):
        gwk_of_slug[slug] = gwk
        ref_of[int(ref)] = gwk
    rows = pq.read_table(MATCHES).to_pylist()
    events, months, days, unlinked = {}, {}, {}, 0
    for r in rows:
        if r["fonte"] not in ("ransomlook", "ransomwatch", "hibp") or r["via"] in ("nome_palavra_unica",
                                                                                   "nome_noticia_curto"):
            continue
        if r["empresas_no_dominio"] != 1 or not r["data_publicacao"]:
            continue
        day = dt.date.fromisoformat(str(r["data_publicacao"])[:10])
        if r["slug"] not in gwk_of_slug:
            unlinked += 1
            continue
        events.setdefault(gwk_of_slug[r["slug"]], set()).add(day)
        days.setdefault(r["fonte"], set()).add(day)
        if day >= dt.date(2026, 6, 1):
            months.setdefault(r["fonte"], {}).setdefault(str(day)[:7], 0)
            months[r["fonte"]][str(day)[:7]] += 1
    gaps = {}
    for source, ds in days.items():
        recent = sorted(d for d in ds if d >= dt.date(2026, 8, 1))
        gaps[source] = {"last_match_date": str(max(ds)),
                        "longest_gap_days_since_2026_08_01": max((b - a).days for a, b in zip(recent, recent[1:]))
                        if len(recent) > 1 else None}
    info = {"matches_sha256": sha(MATCHES), "runs": sorted({r["run_id"] for r in rows}),
            "eligible_matches_by_source_and_month_since_2026_06": months, "source_continuity": gaps,
            "eligible_matches_without_registry_link": unlinked}
    return events, ref_of, gwk_of_slug, info


def has(events, gwk, lo, hi):
    return any((lo is None or d > lo) and d <= hi for d in events.get(gwk, ()))


# ------------------------------------------------------------------ leakage arm
def fitter():
    """ML_fechamento.py and the L2 penalty of round 2, read from the private engine repository private branch froze M3."""
    mods = {}
    for name in ("ML_fechamento", "s2_rodada2_l2_lib"):
        src = subprocess.run(["git", "-C", str(PANEL), "show", f"{FITTER}:ml/{name}.py"], check=True,
                             capture_output=True, text=True).stdout
        mod = types.ModuleType(name)
        mod.__file__ = str(PANEL / "ml" / f"{name}.py")
        sys.modules[name] = mod
        exec(compile(src, mod.__file__, "exec"), mod.__dict__)
        mods[name] = mod
    return mods["ML_fechamento"], mods["s2_rodada2_l2_lib"]


def refit(F, lib, base_slice, y, lam=0.01):
    """The M3 form on the slice with given labels (same starts and Newton as ajusta_l2, lambda fixed)."""
    path = OUT / "fatia_reajuste.npz"
    np.savez(path, **base_slice, y=y)
    b = F.Base(path, dev="cuda")
    assert np.allclose(b.mu, MU) and np.allclose(b.escala, SCALE), "standardisation differs from frozen M3"
    lib._penaliza(F, b)
    b.lam = lam
    m = b.mascara(tuple(range(b.p)), False)
    w = np.ones((b.nF, 1))
    apex = b.ajustar_apex(m[None], None, w)
    prev = y.mean()
    w0 = np.zeros(2 + b.P)
    w0[0] = math.log(prev / (1 - prev))
    a = w0.copy()
    a[0], a[2:], a[1] = apex[0, 0], apex[0, 1:], math.log(0.05)
    W0 = np.array([w0, a * np.r_[1, 1, m]])
    M = np.tile(m, (2, 1))
    f = b.ajustar_newton(W0, M, None, w[:, [0, 0]])
    th = f["W"][:, 2:2 + b.P] * M
    best = int(np.argmin(-f["lnL_fatia"] / b.nF + lam * (th * th).sum(1)))
    path.unlink()
    W = f["W"][best]
    P_, gmax = b.P, float(f["grad_max"][best])
    del b
    import gc, torch
    gc.collect()
    torch.cuda.empty_cache()
    return {"b0": float(W[0]), "tau": float(max(math.exp(W[1]), 1e-4)), "theta": W[2:2 + P_] * m,
            "max_gradient": gmax}


def main():
    events, ref_of, gwk_of_slug, label_info = labels()
    z = np.load(BASE, allow_pickle=False)
    gids = z["gwk_ids"].astype(str)
    Xb, Ob, comp, fatia, yb = z["X"], z["O"], z["comp"], z["fatia"].astype(bool), z["y"].astype(bool)
    names = z["nomes"].astype(str).tolist()
    cols = [names.index(s) for s in M3["sinais"]]
    Xb, Ob = Xb[:, cols], Ob[:, cols]
    root = z["raiz"]
    conf_idx = np.load(CONF)
    conf, slice_fit = set(gids[conf_idx].tolist()), set(gids[fatia].tolist())
    frozen20 = set()
    n20 = 0
    for line in SLICE20.open():
        r = json.loads(line)
        if r.get("calibracao"):
            n20 += 1
            if r["slug"] in gwk_of_slug:
                frozen20.add(gwk_of_slug[r["slug"]])

    # gate (b): the scorer reproduces the published confirmatory AUC
    p_base = sigmoid(company_logit(Xb, Ob, comp, len(gids), THETA, M3["intercepto"], M3["tau"]))
    gate = Auc(p_base[conf_idx], yb[conf_idx])(np.ones(len(conf_idx), int))
    published = json.loads((HERE.parents[1] / "s2_fechamento/dados/confirmatoria.json").read_text())
    published = published["modelos"]["M3"]["AUC"]
    assert abs(gate - published) < 2e-4, (gate, published)
    del p_base
    print("gate confirmatory AUC", gate, published, flush=True)

    reach = {g: dt.date.fromisoformat(d) for g, d in
             query("SELECT gwk_id, first_published_on FROM registry.reach_v1")}
    out = {"study": "E05", "labels": label_info,
           "gate_confirmatory_auc": {"rebuilt": round(gate, 6), "published": published},
           "inputs": {"base_npz_sha256": sha(BASE), "confirmatory_ids_sha256": sha(CONF),
                      "frozen_slice_companies_flagged": n20},
           "excluded": {"fit_slice": len(slice_fit), "confirmatory": len(conf), "frozen_20000_slice": len(frozen20)}}

    # leakage description of the frozen fit
    pos = [g for g, p, f in zip(gids, yb, fatia) if p and f]
    out["frozen_fit_labels"] = {
        "slice_positives": len(pos), "base_positives": int(yb.sum()),
        "positives_not_in_current_view": sum(g not in reach for g in gids[yb]),
        "by_cutoff": {c: {"slice_positives_first_published_after": sum(reach[g] > dt.date.fromisoformat(c)
                                                                      for g in pos if g in reach),
                          "base_positives_first_published_after": sum(reach[g] > dt.date.fromisoformat(c)
                                                                      for g in gids[yb] if g in reach)}
                      for c in CUTS}}

    # leakage arm fits (slice only, frozen features)
    F, lib = fitter()
    ids_f = np.flatnonzero(fatia)
    rows = fatia[comp]
    remap = -np.ones(len(gids), int)
    remap[ids_f] = np.arange(len(ids_f))
    base_slice = dict(X=Xb[rows], O=Ob[rows], comp=remap[comp[rows]], raiz=root[rows],
                      fatia=np.ones(len(ids_f), bool), porte=z["porte"][ids_f], nomes=np.array(M3["sinais"]))
    porte_unused = None
    del Xb, Ob, z
    import gc
    gc.collect()
    fits = {"all": refit(F, lib, base_slice, yb[ids_f])}
    out["leakage_arm"] = {"gate_max_abs_difference_to_frozen_theta_all_labels":
                          float(np.abs(fits["all"]["theta"] - THETA).max()), "by_cutoff": {}}
    print("refit gate", out["leakage_arm"]["gate_max_abs_difference_to_frozen_theta_all_labels"], flush=True)
    for c in CUTS:
        d = dt.date.fromisoformat(c)
        y = np.array([g in reach and reach[g] <= d for g in gids[ids_f]])
        fits[c] = refit(F, lib, base_slice, y)
        a, b = fits[c]["theta"], THETA
        out["leakage_arm"]["by_cutoff"][c] = {
            "training_positives": int(y.sum()), "max_gradient": fits[c]["max_gradient"],
            "cosine_with_frozen_theta": float(a @ b / np.linalg.norm(a) / np.linalg.norm(b)),
            "signals_changing_sign": int((np.sign(a[:SIG]) != np.sign(b[:SIG])).sum())}
    del base_slice

    out["cutoffs"] = {}
    for c in CUTS:
        cut = dt.date.fromisoformat(c)
        f = np.load(OUT / f"corte_{c}.npz")
        refs, X, O = f["ref"], f["X"], f["O"]
        u, cidx = np.unique(refs, return_inverse=True)
        n = len(u)
        gwk = np.array([ref_of[int(r)] for r in u])
        readable = np.zeros(n, bool)
        np.logical_or.at(readable, cidx, O.any(1))
        hosts = np.bincount(cidx, minlength=n)
        frozen = company_logit(X, O, cidx, n, THETA, M3["intercepto"], M3["tau"])
        miss = company_logit(X, O, cidx, n, THETA, M3["intercepto"], M3["tau"], indicators_only=True)
        leak = fits[c]
        early = company_logit(X, O, cidx, n, leak["theta"], leak["b0"], leak["tau"])
        excluded = slice_fit | conf | frozen20
        primary = readable & np.array([g not in excluded for g in gwk])
        confirm = readable & np.array([g in conf for g in gwk])
        naive = primary & np.array([not has(events, g, None, cut) for g in gwk])

        anyread = np.zeros((n, SIG), bool)
        for j in range(SIG):
            np.logical_or.at(anyread[:, j], cidx, O[:, j])
        row = {"companies_with_rows": n, "companies_with_a_read_signal": int(readable.sum()),
               "hosts": len(refs), "primary_companies": int(primary.sum()),
               "primary_mean_signals_read_per_company": float(anyread[primary].sum(1).mean()),
               "primary_share_reading_signal": {s: round(float(anyread[primary, j].mean()), 4)
                                                for j, s in enumerate(M3["sinais"])},
               "windows": {}}
        for horizon, kind in ((60, "preregistered"), (30, "exploratory")):
            end = cut + dt.timedelta(days=horizon)
            key = f"{horizon}_days"
            if end >= TODAY:
                row["windows"][key] = {"kind": kind, "end": str(end), "status": "not estimable: window incomplete"}
                continue
            y = np.array([has(events, g, cut, end) for g in gwk])
            w = {"kind": kind, "end": str(end), "populations": {}}
            for pname, mask in (("primary", primary), ("confirmatory_only", confirm),
                                ("no_publication_up_to_cutoff", naive)):
                yy = y[mask]
                res = {"companies": int(mask.sum()), "events": int(yy.sum())}
                if 0 < yy.sum() < len(yy):
                    scores = {"frozen_m3": frozen[mask], "labels_up_to_cutoff_refit": early[mask],
                              "not_read_indicators_only": miss[mask], "number_of_hosts": hosts[mask].astype(float)}
                    res["auc"] = bootstrap(scores, yy)
                    res["frozen_m3_probabilities"] = probability_metrics(sigmoid(frozen[mask]), yy)
                w["populations"][pname] = res
                print(c, key, pname, res["companies"], res["events"],
                      res.get("auc", {}).get("frozen_m3"), flush=True)
            row["windows"][key] = w
        out["cutoffs"][c] = row

    prim = {c: out["cutoffs"][c]["windows"]["60_days"].get("populations", {}).get("primary", {}).get("auc")
            for c in CUTS}
    ok = [v["frozen_m3"] for v in prim.values() if v]
    out["preregistered_decision"] = {
        "cutoffs_estimable": len(ok),
        "confirm": len(ok) == 3 and all(a["auc"] >= 0.65 and a["ci95"][0] > 0.50 for a in ok)
        and all(x["auc"] - y["auc"] <= 0.05 for x, y in zip(ok, ok[1:])),
        "refute": sum(a["ci95"][1] < 0.55 for a in ok) >= 2}
    d = out["preregistered_decision"]
    d["result"] = "confirmed" if d["confirm"] else "refuted" if d["refute"] else "inconclusive"
    (HERE / "saidas/resultados.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(d))


if __name__ == "__main__":
    main()
