#!/usr/bin/env python3
"""Aggregate-only case-placement diagnostic for the E02 frozen protocol.

Input incident linkage stays in the restricted oracle directory. No row-level
company identifiers or scores are written to this repository.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

NPZ = Path("<local-path>")
PRIVATE = Path("<local-path>")
OUT = Path(__file__).parent / "saidas" / "analise_agregada.json"
EXPECTED_SHA256 = "0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20"
BOOTSTRAPS = 2000
SEED = 20261212
EPS = 1e-8


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_linkage(path: Path) -> dict[int, tuple[int, int, int, str, str]]:
    # Private, identity-linked data: never print or copy rows to Git.
    out = {}
    with path.open(newline="") as f:
        for line in f:
            fields = line.rstrip("\n").split("|")
            if len(fields) != 6 or not fields[0].isdigit():  # psql's SET status
                continue
            ref, n_reach, n_public, n_undated = map(int, fields[:4])
            if ref in out:
                raise ValueError("company_ref duplicado no agregado privado")
            out[ref] = (n_reach, n_public, n_undated, fields[4], fields[5])
    return out


def scores(v: np.ndarray, e: np.ndarray) -> dict[str, np.ndarray]:
    v = np.clip(v.astype(float), EPS, 1.0)
    e = np.clip(e.astype(float), EPS, 1.0)
    out = {
        "produto_operacional": v * np.sqrt(e),
        "aditivo": (v + e) / 2,
        "minimo": np.minimum(v, e),
        "harmonico": 2 * v * e / (v + e),
    }
    for rho in (-4, -2, -1, -0.5, 0, 0.5, 1, 2):
        label = f"ces_rho_{rho:g}"
        out[label] = (np.exp((np.log(v) + np.log(e)) / 2) if rho == 0 else
                      ((v**rho + e**rho) / 2) ** (1 / rho))
    return out


def midrank_percentile(population: np.ndarray, cases: np.ndarray) -> np.ndarray:
    ordered = np.sort(population)
    left = np.searchsorted(ordered, cases, side="left")
    right = np.searchsorted(ordered, cases, side="right")
    return (left + right) / (2 * len(ordered))


def main() -> None:
    if sha256(NPZ) != EXPECTED_SHA256:
        raise SystemExit("SHA-256 of the NPZ does not match the protocol")
    if not PRIVATE.is_file():
        raise SystemExit("private aggregated linkage file not found")
    z = np.load(NPZ, allow_pickle=True)
    ref = z["ref"].astype(np.int64)
    v = z["max_ieq__m3__V"].astype(float)
    e = z["max_ieq__m3__E"].astype(float)
    if len(np.unique(ref)) != len(ref) or not np.isfinite(v).all() or not np.isfinite(e).all():
        raise SystemExit("population does not satisfy the frozen uniqueness/finiteness rule")
    if np.any((v < 0) | (v > 1) | (e < 0) | (e > 1)):
        raise SystemExit("V/E outside the frozen domain")

    linked = read_linkage(PRIVATE)
    positive = np.isin(ref, np.fromiter(linked.keys(), dtype=np.int64))
    case_ref = ref[positive]
    if not positive.any():
        raise SystemExit("no positive record linked to the population")
    case_meta = [linked[int(r)] for r in case_ref]
    case_reach = sum(x[0] > 0 for x in case_meta)
    case_public = sum(x[1] > 0 for x in case_meta)
    case_overlap = sum(x[0] > 0 and x[1] > 0 for x in case_meta)
    case_undated_records = sum(x[2] for x in case_meta)
    dated_min = min((x[3] for x in case_meta if x[3]), default=None)
    dated_max = max((x[4] for x in case_meta if x[4]), default=None)

    all_scores = scores(v, e)
    case_ix = np.flatnonzero(positive)
    rng = np.random.default_rng(SEED)
    rows: dict[str, dict[str, float]] = {}
    percentile_arrays: dict[str, np.ndarray] = {}
    for name, score in all_scores.items():
        p = midrank_percentile(score, score[case_ix])
        percentile_arrays[name] = p
        samples = np.empty(BOOTSTRAPS)
        for b in range(BOOTSTRAPS):
            draw = rng.integers(0, len(p), size=len(p))
            samples[b] = p[draw].mean()
        rows[name] = {
            "mean_percentile_of_recorded_cases": float(p.mean()),
            "bootstrap_95ci_low": float(np.quantile(samples, .025)),
            "bootstrap_95ci_high": float(np.quantile(samples, .975)),
        }

    baseline = percentile_arrays["produto_operacional"]
    for name, p in percentile_arrays.items():
        diff = p - baseline
        samples = np.empty(BOOTSTRAPS)
        for b in range(BOOTSTRAPS):
            draw = rng.integers(0, len(diff), size=len(diff))
            samples[b] = diff[draw].mean()
        rows[name]["paired_difference_vs_product"] = float(diff.mean())
        rows[name]["paired_difference_95ci_low"] = float(np.quantile(samples, .025))
        rows[name]["paired_difference_95ci_high"] = float(np.quantile(samples, .975))

    result = {
        "protocol": "E02/protocolo.md; pre-registered in 0bcb49d and addendum in c4ca04e",
        "npz_sha256": EXPECTED_SHA256,
        "population_n": int(len(ref)),
        "registry_incident_company_refs_matched_to_population_n": int(positive.sum()),
        "registry_companies_with_any_incident_record_n": int(len(linked)),
        "recorded_positive_companies_in_population_n": int(positive.sum()),
        "reach_v1_positive_companies_in_population_n": int(case_reach),
        "public_incidents_positive_companies_in_population_n": int(case_public),
        "positive_in_both_sources_n": int(case_overlap),
        "undated_incident_rows_among_population_cases_n": int(case_undated_records),
        "dated_record_range_among_population_cases": {"min": dated_min, "max": dated_max},
        "validation_metrics": {
            "deviance": "not estimable: without confirmed negatives or validated censoring/coverage mechanism",
            "auc": "not estimable: absences are censored, not negative controls",
            "calibration": "not estimable: prevalence and negative status not identified",
            "bootstrap_unit": "company; 2000 replicates, seed 20261212",
        },
        "case_placement_diagnostic_only": rows,
        "interpretation_limit": "Percentiles of scores among observed cases against the score distribution of the population; they do not measure discrimination, risk, efficacy, nor validity gain. Differential registration can invert or induce any pattern.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "case_placement_diagnostic_only"}, indent=2, ensure_ascii=False))
    for name, row in rows.items():
        print(f"{name}: {row['mean_percentile_of_recorded_cases']:.6f} "
              f"[{row['bootstrap_95ci_low']:.6f}, {row['bootstrap_95ci_high']:.6f}] "
              f"Δproduto={row['paired_difference_vs_product']:.6f} "
              f"[{row['paired_difference_95ci_low']:.6f}, {row['paired_difference_95ci_high']:.6f}]")


if __name__ == "__main__":
    main()
