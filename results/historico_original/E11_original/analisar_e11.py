#!/usr/bin/env python3
"""CPU-only summaries/fits from immutable H4 output JSONs; no resampling or retraining."""
import csv
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "artefatos/H4/artefatos"
OUT = ROOT / "saidas"
T95 = {2: 4.302653, 4: 2.776445, 22: 2.073873}


def entropy(p):
    if p <= 0 or p >= 1:
        return 0.0
    return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def wilson(k, n):
    z = 1.959963984540054
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return mid - half, mid + half


def read_all():
    rows = []
    for path in sorted(DATA.glob("*.json")):
        d = json.loads(path.read_text())
        b = d["b"]
        n = int(b["n"])
        rows.append({"file": path.name, "family": "M3" if path.name.startswith("m3_") else "bagging",
                     "N": int(d["empresas_fatia"]), "n_eval": n, "positive": int(b["positivos"]),
                     "auc": float(b["AUC"]), "deviance": float(b["desvio"]),
                     "loss": float(b["desvio"]) / (2 * n * math.log(2))})
    if len([r for r in rows if r["family"] == "M3"]) != 25 or len(rows) != 30:
        raise ValueError(f"Esperados 25 M3 + 5 bagging, encontrados {len(rows)} arquivos JSON")
    if len({(r["n_eval"], r["positive"]) for r in rows}) != 1:
        raise ValueError("The files do not share an evaluation set")
    return rows


def inverse3(a):
    aug = [list(map(float, row)) + [float(i == j) for j in range(3)] for i, row in enumerate(a)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda i: abs(aug[i][col]))
        if abs(aug[pivot][col]) < 1e-24:
            raise ValueError("Singular matrix in the covariance of the curve")
        aug[col], aug[pivot] = aug[pivot], aug[col]
        d = aug[col][col]
        aug[col] = [v / d for v in aug[col]]
        for i in range(3):
            if i != col:
                f = aug[i][col]
                aug[i] = [x - f * y for x, y in zip(aug[i], aug[col])]
    return [row[3:] for row in aug]


def fit_power(rows):
    """Grid profile over alpha, linear LS for L_inf/A; nominal Gauss-Newton CI."""
    ns = [r["N"] for r in rows]
    ys = [r["loss"] for r in rows]
    best = None
    for j in range(1, 10001):
        alpha = j / 2000  # 0.0005 through 5
        xs = [n ** (-alpha) for n in ns]
        xm, ym = statistics.mean(xs), statistics.mean(ys)
        den = sum((x - xm) ** 2 for x in xs)
        amp = sum((x - xm) * (y - ym) for x, y in zip(xs, ys)) / den if den else 0.0
        if amp < 0:
            continue
        linf = ym - amp * xm
        pred = [linf + amp * x for x in xs]
        sse = sum((y - p) ** 2 for y, p in zip(ys, pred))
        if best is None or sse < best[0]:
            best = (sse, linf, amp, alpha, pred)
    if best is None:
        raise ValueError("No fit with A >= 0")
    sse, linf, amp, alpha, pred = best
    nobs, df = len(ys), len(ys) - 3
    sigma2 = sse / df
    jac = [[1.0, n ** (-alpha), -amp * n ** (-alpha) * math.log(n)] for n in ns]
    jtj = [[sum(row[i] * row[k] for row in jac) for k in range(3)] for i in range(3)]
    cov0 = inverse3(jtj)
    se = [math.sqrt(max(0.0, cov0[i][i] * sigma2)) for i in range(3)]
    crit = T95[2] if df == 2 else T95[22] if df == 22 else 1.96
    params = [linf, amp, alpha]
    ci = [[v - crit * e, v + crit * e] for v, e in zip(params, se)]
    return {"L_infty": linf, "A": amp, "alpha": alpha, "sse": sse, "df_residual": df,
            "nominal_95_ci": {k: v for k, v in zip(("L_infty", "A", "alpha"), ci)},
            "nominal_se": {k: v for k, v in zip(("L_infty", "A", "alpha"), se)},
            "fit_scope": "nominal Gauss-Newton t interval; residual model, not population CI"}


def main():
    OUT.mkdir(exist_ok=True)
    rows = read_all()
    n_eval, positives = rows[0]["n_eval"], rows[0]["positive"]
    p = positives / n_eval
    p_lo, p_hi = wilson(positives, n_eval)
    hy = entropy(p)
    summary = []
    for family in ("M3", "bagging"):
        for N in sorted({r["N"] for r in rows}):
            run = [r for r in rows if r["family"] == family and r["N"] == N]
            losses = [r["loss"] for r in run]
            devs = [r["deviance"] for r in run]
            aucs = [r["auc"] for r in run]
            avg = statistics.mean(losses)
            sd = statistics.stdev(losses) if len(losses) > 1 else None
            crit = T95[len(run)-1] if len(run) > 1 else None
            se = sd / math.sqrt(len(run)) if sd is not None else None
            gain = hy - avg
            summary.append({"family": family, "N_train": N, "runs": len(run), "n_eval": n_eval,
                            "positives": positives, "prevalence": p, "H_Y_bits_plugin": hy,
                            "H_Y_95_Wilson_bits_low": entropy(p_lo), "H_Y_95_Wilson_bits_high": entropy(p_hi),
                            "cross_entropy_bits_mean": avg, "cross_entropy_sd_runs": sd or "",
                            "cross_entropy_seed_95_low": avg-crit*se if crit else "",
                            "cross_entropy_seed_95_high": avg+crit*se if crit else "",
                            "gain_H_minus_CE_bits": gain,
                            "gain_seed_95_low": gain-crit*se if crit else "",
                            "gain_seed_95_high": gain+crit*se if crit else "",
                            "auc_mean": statistics.mean(aucs), "auc_sd_runs": statistics.stdev(aucs) if len(run)>1 else "",
                            "deviance_mean": statistics.mean(devs), "deviance_sd_runs": statistics.stdev(devs) if len(run)>1 else ""})
    with (OUT / "curva_info_e11.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]), lineterminator="\n"); w.writeheader(); w.writerows(summary)

    fits = {}
    for family in ("M3", "bagging"):
        fits[family] = fit_power([r for r in rows if r["family"] == family])
    (OUT / "ajuste_potencia_e11.json").write_text(json.dumps(fits, indent=2, ensure_ascii=False) + "\n")

    meta = {"n_eval": n_eval, "positives": positives, "prevalence": p, "H_Y_bits_plugin": hy,
            "prevalence_wilson95": [p_lo, p_hi], "H_Y_wilson95_bits": [entropy(p_lo), entropy(p_hi)],
            "trivial_MI_upper_bound_bits": hy, "trivial_MI_upper_bound_95_bits": [entropy(p_lo), entropy(p_hi)],
            "nontrivial_MI_upper_bound_identified": False,
            "note": "H-CE CIs conditional on the test sample; t CI only between M3 seeds. They are not population CIs of I(X;Y)."}
    (OUT / "limites_marginais_e11.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    print(f"30 frozen JSONs; common evaluation n={n_eval}, positives={positives}; H(Y)={hy:.8f} bits")
    for fam, fit in fits.items():
        print(f"{fam}: L_inf={fit['L_infty']:.8f} (nominal 95% {fit['nominal_95_ci']['L_infty'][0]:.8f}, {fit['nominal_95_ci']['L_infty'][1]:.8f}), A={fit['A']:.8g}, alpha={fit['alpha']:.6f}")


if __name__ == "__main__":
    main()
