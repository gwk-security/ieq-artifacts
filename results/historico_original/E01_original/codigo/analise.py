#!/usr/bin/env python3
"""Acceptance gate and pre-registered plug-in MI/bootstrap for E01.

Input arrays are host/winner outputs from the read-only producer replay. The
script refuses to estimate any MI unless the NPZ alignment and exact-match
thresholds pass. Per-host inputs belong in the protected external directory.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

NPZ_DEFAULT = Path("<local-path>")
HOSTS_DEFAULT = Path("<local-path>")
WINNERS_DEFAULT = Path("<local-path>")
OUT_DEFAULT = Path("<local-path>")
EXPECTED_SHA256 = "0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20"
BOOTSTRAPS = 2000
SEED = 20261212


def entropy(counts: np.ndarray) -> float:
    p = counts[counts > 0].astype(np.float64)
    p /= p.sum()
    return float(-(p * np.log2(p)).sum())


def mi(v: np.ndarray, e: np.ndarray, z: np.ndarray | None = None,
       weights: np.ndarray | None = None) -> tuple[float, float | None]:
    if weights is None:
        weights = np.ones(len(v), dtype=np.int64)
    nv, ne = int(v.max()) + 1, int(e.max()) + 1
    if z is None:
        h_v = entropy(np.bincount(v, weights=weights))
        h_e = entropy(np.bincount(e, weights=weights))
        h_ve = entropy(np.bincount(v * ne + e, weights=weights))
        return h_v + h_e - h_ve, None
    nz = int(z.max()) + 1
    h_vz = entropy(np.bincount(v * nz + z, weights=weights))
    h_ez = entropy(np.bincount(e * nz + z, weights=weights))
    h_z = entropy(np.bincount(z, weights=weights))
    h_vez = entropy(np.bincount((v * ne + e) * nz + z, weights=weights))
    return 0.0, h_vz + h_ez - h_z - h_vez


def encode(values: np.ndarray) -> np.ndarray:
    return np.unique(values.astype(str), return_inverse=True)[1].astype(np.int32)


def percentile_ci(values: list[float]) -> list[float]:
    return [float(x) for x in np.percentile(np.asarray(values), [2.5, 97.5])]


def acceptance(npz_path: Path, winner_path: Path) -> tuple[dict, dict | None]:
    import hashlib

    digest = hashlib.sha256(npz_path.read_bytes()).hexdigest()
    if digest != EXPECTED_SHA256:
        return {"accepted": False, "reason": "npz_sha256_mismatch", "sha256": digest}, None
    reference = np.load(npz_path, allow_pickle=True)
    winner = np.load(winner_path, allow_pickle=True)
    target_ref = reference["ref"]
    winner_ref = winner["ref"]
    if len(np.unique(target_ref)) != len(target_ref) or len(np.unique(winner_ref)) != len(winner_ref):
        return {"accepted": False, "reason": "duplicate_reference", "npz_rows": len(target_ref),
                "winner_rows": len(winner_ref)}, None
    common, i_npz, i_win = np.intersect1d(target_ref, winner_ref, assume_unique=True, return_indices=True)
    v_expected, v_actual = reference["max_ieq__m3__V"][i_npz], winner["V"][i_win]
    e_expected, e_actual = reference["max_ieq__m3__E"][i_npz], winner["E"][i_win]
    v_exact = np.isclose(v_expected, v_actual, rtol=0, atol=0, equal_nan=True)
    e_exact = np.isclose(e_expected, e_actual, rtol=0, atol=0, equal_nan=True)
    e_tol = np.isclose(e_expected, e_actual, rtol=1e-10, atol=1e-12, equal_nan=True)
    result = {
        "accepted": bool(len(common) == len(target_ref) == len(winner_ref)
                         and v_exact.mean() >= 0.999 and e_exact.mean() >= 0.999),
        "sha256": digest, "npz_companies": int(len(target_ref)), "winner_companies": int(len(winner_ref)),
        "matched_companies": int(len(common)), "unmatched_npz": int(len(target_ref) - len(common)),
        "unmatched_winners": int(len(winner_ref) - len(common)),
        "V_exact_count": int(v_exact.sum()), "V_exact_rate": float(v_exact.mean()) if len(common) else 0.0,
        "E_exact_count": int(e_exact.sum()), "E_exact_rate": float(e_exact.mean()) if len(common) else 0.0,
        "E_tolerance_count": int(e_tol.sum()), "E_tolerance_rate": float(e_tol.mean()) if len(common) else 0.0,
        "V_exact_failures": int((~v_exact).sum()), "E_exact_failures": int((~e_exact).sum()),
    }
    # Associations use only companies with an aligned, reproduced winner.
    win_aligned = {"ref": common, "V": v_actual, "E": e_actual}
    return result, win_aligned


def summarize(pop: dict[str, np.ndarray], e_edges: np.ndarray,
              company_weights: np.ndarray | None = None) -> dict:
    v = encode(pop["V"])
    e = np.digitize(pop["E"], e_edges[1:-1], right=False).astype(np.int32)
    sector = pop["sector"].astype(str)
    isic = pop["isic"].astype(str)
    z = encode(np.char.add(np.char.add(sector, "\x1f"), isic))
    if company_weights is None:
        w = np.ones(len(v), dtype=np.int64)
    else:
        w = company_weights
    unconditional, _ = mi(v, e, weights=w)
    _, conditional = mi(v, e, z=z, weights=w)
    tab_v = np.bincount(v, weights=w)
    tab_e = np.bincount(e, weights=w)
    # Sparse-stratum diagnostics are computed on the unweighted original sample.
    _, z_counts = np.unique(z, return_counts=True)
    return {"I_V_E_bits": float(unconditional), "I_V_E_given_sector_ISIC_bits": float(conditional),
            "strata": int(len(z_counts)), "strata_n_lt_20": int((z_counts < 20).sum()),
            "observations_in_strata_n_lt_20": int(z_counts[z_counts < 20].sum()),
            "sparse_observation_fraction": float(z_counts[z_counts < 20].sum() / len(v)),
            "stratum_size_distribution": {
                "n_1": int((z_counts == 1).sum()),
                "n_2_4": int(((z_counts >= 2) & (z_counts <= 4)).sum()),
                "n_5_9": int(((z_counts >= 5) & (z_counts <= 9)).sum()),
                "n_10_19": int(((z_counts >= 10) & (z_counts <= 19)).sum()),
                "n_20_99": int(((z_counts >= 20) & (z_counts <= 99)).sum()),
                "n_100_plus": int((z_counts >= 100).sum()),
            },
            "V_states": int(len(tab_v)), "E_bins": int(len(tab_e))}


def run(host_path: Path, winner_path: Path, npz_path: Path, output: Path) -> dict:
    gate, winners = acceptance(npz_path, winner_path)
    if not gate["accepted"]:
        result = {"acceptance": gate, "estimation": "not_run_acceptance_gate_failed"}
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return result

    hosts_file = np.load(host_path, allow_pickle=True)
    hosts = {k: hosts_file[k] for k in ("ref", "V", "E_m3", "sector", "isic")}
    hosts["E"] = hosts.pop("E_m3")
    winners["sector"] = np.asarray(["" for _ in winners["ref"]], dtype=object)
    winners["isic"] = np.asarray(["" for _ in winners["ref"]], dtype=object)
    # Winner Z values are joined from the same per-company host export.
    uniq_ref, host_idx = np.unique(hosts["ref"], return_index=True)
    hlookup = {int(ref): int(idx) for ref, idx in zip(uniq_ref, host_idx)}
    wi = np.asarray([hlookup[int(ref)] for ref in winners["ref"]], dtype=np.int64)
    winners["sector"], winners["isic"] = hosts["sector"][wi], hosts["isic"][wi]

    e_edges = np.unique(np.quantile(hosts["E"], np.linspace(0, 1, 11)))
    if len(e_edges) < 2:
        raise ValueError("E quantiles collapse to a single value")
    ids = np.unique(hosts["ref"])
    id_to_pos = {int(ref): i for i, ref in enumerate(ids)}
    host_company = np.asarray([id_to_pos[int(ref)] for ref in hosts["ref"]], dtype=np.int32)
    winner_company = np.asarray([id_to_pos[int(ref)] for ref in winners["ref"]], dtype=np.int32)
    host_summary = summarize(hosts, e_edges)
    winner_summary = summarize(winners, e_edges)
    rng = np.random.default_rng(SEED)
    host_boot, winner_boot, delta_boot = [], [], []
    invalid_replicates = 0
    n_companies = len(ids)
    for _ in range(BOOTSTRAPS):
        multiplicity = np.bincount(rng.integers(0, n_companies, n_companies), minlength=n_companies)
        hstats = summarize(hosts, e_edges, multiplicity[host_company])
        wstats = summarize(winners, e_edges, multiplicity[winner_company])
        if not all(np.isfinite(hstats[k]) and np.isfinite(wstats[k])
                   for k in ("I_V_E_bits", "I_V_E_given_sector_ISIC_bits")):
            invalid_replicates += 1
            continue
        host_boot.append(hstats)
        winner_boot.append(wstats)
        delta_boot.append({k: wstats[k] - hstats[k] for k in ("I_V_E_bits", "I_V_E_given_sector_ISIC_bits")})
    result = {"acceptance": gate, "estimation": {"units": "bits", "e_bin_edges": e_edges.tolist(),
              "host_eligible": host_summary, "winners": winner_summary,
              "selection_effect_winners_minus_hosts": {
                  k: winner_summary[k] - host_summary[k]
                  for k in ("I_V_E_bits", "I_V_E_given_sector_ISIC_bits")},
              "bootstrap_replicates": BOOTSTRAPS, "bootstrap_seed": SEED,
              "bootstrap_invalid_replicates": invalid_replicates,
              "bootstrap_invalid_rate": invalid_replicates / BOOTSTRAPS,
              "host_CI95": {k: percentile_ci([x[k] for x in host_boot])
                            for k in ("I_V_E_bits", "I_V_E_given_sector_ISIC_bits")},
              "winner_CI95": {k: percentile_ci([x[k] for x in winner_boot])
                              for k in ("I_V_E_bits", "I_V_E_given_sector_ISIC_bits")},
              "selection_effect_CI95": {k: percentile_ci([x[k] for x in delta_boot])
                                        for k in ("I_V_E_bits", "I_V_E_given_sector_ISIC_bits")}}}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hosts", type=Path, default=HOSTS_DEFAULT)
    ap.add_argument("--winners", type=Path, default=WINNERS_DEFAULT)
    ap.add_argument("--npz", type=Path, default=NPZ_DEFAULT)
    ap.add_argument("--output", type=Path, default=OUT_DEFAULT)
    args = ap.parse_args()
    result = run(args.hosts, args.winners, args.npz, args.output)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["acceptance"]["accepted"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
