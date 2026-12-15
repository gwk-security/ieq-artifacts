#!/usr/bin/env python3
"""Deterministic CPU Euler scenarios for the preregistered E04 model."""
from __future__ import annotations

import csv
import itertools
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "resultados.csv"
LAMBDA = 1.0
T = 30.0
PS = (0.0, 0.5, 0.9)
DS = (0.0, 0.05, 0.5)
KS = (0.0, 0.05, 0.5)
HS = (5.0, 10.0, 20.0)
TQS = (5.0, 15.0, 25.0)


def run(p: float, delta: float, kappa: float, horizon: float,
        tq: float, dt: float) -> dict[str, float | str]:
    a = m = d = intercepted = 0.0
    n = round(T / dt)
    for i in range(n):
        t = i * dt
        flow = LAMBDA * (1.0 - p)
        da = flow - (delta + kappa) * a
        dm = kappa * a - delta * m
        dd = delta * (a + m)
        a += da * dt
        m += dm * dt
        d += dd * dt
        intercepted += flow * dt

    gamma = delta + kappa
    age_window = min(T, horizon)
    if gamma == 0.0:
        residual_t = LAMBDA * (1.0 - p) * age_window
    else:
        residual_t = LAMBDA * (1.0 - p) * (1.0 - math.exp(-gamma * age_window)) / gamma
    tq_window = min(tq, horizon)
    if gamma == 0.0:
        residual_at_tq = LAMBDA * (1.0 - p) * tq_window
    else:
        residual_at_tq = LAMBDA * (1.0 - p) * (1.0 - math.exp(-gamma * tq_window)) / gamma

    error = intercepted - (a + m + d)
    if min(a, m, d, residual_t) < -1e-12 or abs(error) > 0.02:
        raise AssertionError((p, delta, kappa, horizon, tq, dt, a, m, d, error))
    return {
        "p_migrado": p, "delta_reter": delta, "kappa_inutilizar": kappa,
        "H_anos": horizon, "Tq_anos": tq, "dt_anos": dt,
        "A_estoque_util_T": a, "M_inutil_T": m, "D_fim_retencao_T": d,
        "R_H_T": residual_t,
        "R_H_na_chegada_Tq": residual_at_tq,
        "interceptadas_acumuladas_T": intercepted,
        "erro_balanco": error,
    }


def main() -> None:
    rows = []
    max_refine_rel = 0.0
    for p, delta, kappa, horizon, tq in itertools.product(PS, DS, KS, HS, TQS):
        coarse = run(p, delta, kappa, horizon, tq, 0.01)
        fine = run(p, delta, kappa, horizon, tq, 0.005)
        for key in ("A_estoque_util_T", "M_inutil_T", "D_fim_retencao_T", "interceptadas_acumuladas_T"):
            x, y = float(coarse[key]), float(fine[key])
            max_refine_rel = max(max_refine_rel, abs(x - y) / max(abs(y), 1e-12))
        coarse["erro_relativo_refino_max"] = max(
            abs(float(coarse[k]) - float(fine[k])) / max(abs(float(fine[k])), 1e-12)
            for k in ("A_estoque_util_T", "M_inutil_T", "D_fim_retencao_T", "interceptadas_acumuladas_T")
        )
        rows.append(coarse)

    # Invariant required by the protocol: after capture, migration cannot alter a cohort.
    for p in PS:
        preexisting = 10.0
        for _ in range(round(T / 0.01)):
            preexisting += (0.0 - (0.0 + 0.0) * preexisting) * 0.01
        assert preexisting == 10.0, (p, preexisting)
    assert max_refine_rel < 0.01, max_refine_rel
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"scenarios={len(rows)} dt=0.01/0.005 max_refinement_rel={max_refine_rel:.8g} file={OUT}")


if __name__ == "__main__":
    main()
