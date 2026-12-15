#!/usr/bin/env python3
"""E03-A ranking sensitivity and E03-B NPZ inventory; read-only input."""
from __future__ import annotations

import csv
import ctypes
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np


EXPECTED_SHA = "0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20"
DEFAULT_NPZ = Path("<local-path>")
A_GRID = (0, .25, .5, .75, 1, 1.25, 1.5, 2)
B_GRID = (0, .125, .25, .375, .5, .625, .75, 1)
BANDS = ("0-50", "50-90", "90-99", "99-100")


def midranks(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="mergesort")
    sx = x[order]
    starts = np.r_[0, np.flatnonzero(sx[1:] != sx[:-1]) + 1]
    ends = np.r_[starts[1:], len(x)]
    ranks = (starts + 1 + ends) / 2.0
    out = np.empty(len(x), dtype=float)
    out[order] = np.repeat(ranks, ends - starts)
    return out


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def native_metrics(base: np.ndarray, candidate: np.ndarray, lib) -> tuple[float, float, int, int, float]:
    n = len(base)
    out = np.zeros(5, dtype=np.int64)
    ptr = ctypes.POINTER(ctypes.c_double)
    lib.e03_kendall(base.ctypes.data_as(ptr), candidate.ctypes.data_as(ptr), n,
                    out.ctypes.data_as(ctypes.POINTER(ctypes.c_longlong)))
    discordant, comparable, tied_x, tied_y, tied_both = map(int, out)
    total_pairs = n * (n - 1) / 2
    tied_in_either = total_pairs - comparable
    tau_denom = math.sqrt((comparable + tied_x - tied_both) * (comparable + tied_y - tied_both))
    tau = ((comparable - 2 * discordant) / tau_denom) if tau_denom else math.nan
    return (discordant / comparable if comparable else math.nan,
            tied_in_either / total_pairs if total_pairs else math.nan,
            discordant, comparable, tau)


def far_percentile_pair_fraction(pct: np.ndarray, threshold: float = 5.0) -> float:
    ordered = np.sort(pct)
    j = 0
    far = 0
    n = len(ordered)
    for i in range(n):
        j = max(j, i + 1)
        while j < n and ordered[j] - ordered[i] <= threshold:
            j += 1
        far += n - j
    return far / (n * (n - 1) / 2) if n > 1 else math.nan


def pair_delta_exceed_fraction(delta: np.ndarray, threshold: float = 5.0) -> float:
    """Share of pairs whose relative percentile separation changes by > threshold."""
    ordered = np.sort(delta)
    j = 0
    far = 0
    n = len(ordered)
    for i in range(n):
        j = max(j, i + 1)
        while j < n and ordered[j] - ordered[i] <= threshold:
            j += 1
        far += n - j
    return far / (n * (n - 1) / 2) if n > 1 else math.nan


def as_text(x: object) -> str:
    if isinstance(x, bytes):
        return x.decode("utf-8", "replace")
    return str(x)


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_NPZ
    outdir = Path(__file__).resolve().parent / "resultados"
    outdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="e03-native-") as build_dir:
        library = Path(build_dir) / "libe03kendall.so"
        subprocess.run(["g++", "-O3", "-std=c++17", "-shared", "-fPIC",
                        str(Path(__file__).with_name("kendall.cpp")), "-o", str(library)], check=True)
        lib = ctypes.CDLL(str(library))
        lib.e03_kendall.argtypes = [ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
                                    ctypes.c_longlong, ctypes.POINTER(ctypes.c_longlong)]
        lib.e03_kendall.restype = None
        _run_analysis(src, outdir, lib)


def _run_analysis(src: Path, outdir: Path, lib) -> None:
    actual_sha = sha256(src)
    if actual_sha != EXPECTED_SHA:
        raise SystemExit(f"SHA mismatch: {actual_sha}")

    # The frozen source is hash-pinned. Object arrays are identifiers/categories.
    z = np.load(src, allow_pickle=True)
    inventory = []
    for key in z.files:
        arr = z[key]
        inventory.append({"name": key, "shape": list(arr.shape), "dtype": str(arr.dtype),
                          "role": ("empresa_id" if key == "ref" else
                                   "categorical_metadata" if key in ("isic", "setor") else
                                   "derived_IEQ_signal_or_score")})
    (outdir / "inventario_npz.json").write_text(json.dumps({
        "file_sha256": actual_sha,
        "arrays": inventory,
        "independent_reference_candidate": None,
        "reason": "The file contains IDs/categories and IEQ signals or scores per configuration; it does not contain an independent outcome of HNDL exposure/damage nor an external measure aligned by company."
    }, ensure_ascii=False, indent=2) + "\n")

    cfg = "max_ieq__m3"
    ids = z["ref"]
    v_all = np.asarray(z[f"{cfg}__V"], dtype=float)
    e_all = np.asarray(z[f"{cfg}__E"], dtype=float)
    valid = np.isfinite(v_all) & np.isfinite(e_all) & (v_all > 0) & (e_all > 0)
    if len(np.unique(ids)) != len(ids):
        raise ValueError("ref is not unique; frozen company-unit assumption needs review")
    ids, v, e = ids[valid], v_all[valid], e_all[valid]
    lv, le = np.log(v), np.log(e)

    log_ref = lv + .5 * le
    base_pct = 100 * (midranks(log_ref) - .5) / len(log_ref)
    base_band = np.digitize(base_pct, [50, 90, 99], right=False)
    host_ref = ids[log_ref == np.max(log_ref)]
    rows, class_rows = [], []
    for a in A_GRID:
        for b in B_GRID:
            # Normalize by the positive common scale when b>0; this is the
            # exact same ordering and makes all points on one ray bit-identical.
            if b > 0:
                log_score = (a / b) * lv + le
            elif a > 0:
                log_score = lv
            else:
                log_score = np.zeros_like(lv)
            pct = 100 * (midranks(log_score) - .5) / len(log_score)
            candidate_band = np.digitize(pct, [50, 90, 99], right=False)
            switched = int(np.count_nonzero(candidate_band != base_band))
            inv_frac, tied_frac, discordant, comparable, tau = native_metrics(log_ref, log_score, lib)
            abs_delta = np.abs(pct - base_pct)
            max_score = np.max(log_score)
            host = ids[log_score == max_score]
            row = {
                "a": a, "b": b, "is_reference": bool(a == 1 and b == .5),
                "inversion_fraction": inv_frac, "discordant_pairs": discordant,
                "pairs_strict_both": comparable, "pairs_tied_in_either_fraction": tied_frac,
                "kendall_tau_b": tau,
                "mean_abs_percentile_delta_pp": float(np.mean(abs_delta)),
                "p95_abs_percentile_delta_pp": float(np.quantile(abs_delta, .95)),
                "pair_fraction_distance_gt_5pp": far_percentile_pair_fraction(pct),
                "pair_relative_percentile_change_gt_5pp": pair_delta_exceed_fraction(pct - base_pct),
                "class_switch_count": switched, "class_switch_fraction": switched / len(ids),
                "critical_host_count": int(len(host)),
                "critical_host_ref": as_text(host[0]) if len(host) == 1 else "",
                "reference_host_preserved": bool(np.array_equal(np.sort(host), np.sort(host_ref))),
            }
            rows.append(row)
            trans = np.zeros((4, 4), dtype=int)
            np.add.at(trans, (base_band, candidate_band), 1)
            for i, src_band in enumerate(BANDS):
                class_rows.append({"a": a, "b": b, "reference_band": src_band,
                                   **{f"candidate_{name}": int(trans[i, j]) for j, name in enumerate(BANDS)}})

    for name, data in (("superficie.csv", rows), ("transicoes_faixas.csv", class_rows)):
        with (outdir / name).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    summary = {
        "npz_sha256": actual_sha, "population": cfg, "unit": "ref company, unique",
        "n_total": int(len(v_all)), "n_included": int(len(v)), "n_excluded_nonfinite_or_nonpositive": int(len(v_all) - len(v)),
        "a_grid": list(A_GRID), "b_grid": list(B_GRID), "reference": {"a": 1, "b": .5},
        "reference_critical_host_count": int(len(host_ref)),
        "reference_critical_host_ref": as_text(host_ref[0]) if len(host_ref) == 1 else "",
        "stats_method": "Exact population statistics; no sampling, bootstrap, or hypothesis test.",
        "score": "log S = a log(V) + b log(E)",
        "ranking_implementation": "For numerical equality along rays, use the equivalent normalized direction (a/b)log(V)+log(E) for b>0; use log(V) for b=0,a>0; all ties for (0,0).",
    }
    (outdir / "resumo.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
