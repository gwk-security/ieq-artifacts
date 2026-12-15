#!/usr/bin/env python3
"""Descriptive E01 analysis of frozen company-winner arrays; never writes to input."""
from __future__ import annotations

import argparse
import hashlib
import json
import csv
from pathlib import Path

import numpy as np

EXPECTED_SHA = "0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20"
POPULATIONS = ("max_ieq__m3", "eleicao_r__m3", "max_ieq__sobol", "eleicao_r__sobol")
FACTORS = ("isic", "setor")
N_BOOT = 2000
SEED = 20261212


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def codes(values: np.ndarray) -> tuple[np.ndarray, list[str]]:
    labels, inverse = np.unique(values.astype(str), return_inverse=True)
    return inverse.astype(np.int64), labels.tolist()


def entropy(counts: np.ndarray) -> float:
    c = counts.astype(float).ravel()
    c = c[c > 0]
    if c.size == 0:
        return 0.0
    p = c / c.sum()
    return float(-np.sum(p * np.log2(p)))


def cmi_table(count: np.ndarray) -> float:
    """I(V;E|Z) from count tensor [z,v,e], in bits."""
    total = count.sum()
    if total == 0:
        return float("nan")
    result = 0.0
    for table in count:
        nz = table.sum()
        if nz == 0:
            continue
        nv = table.sum(axis=1)
        ne = table.sum(axis=0)
        nzv, nze = np.nonzero(table)
        n = table[nzv, nze].astype(float)
        result += np.sum((n / total) * np.log2(n * nz / (nv[nzv] * ne[nze])))
    return float(max(0.0, result))


def make_counts(v: np.ndarray, ebin: np.ndarray, z: np.ndarray | None, n_z: int | None = None) -> np.ndarray:
    if z is None:
        z = np.zeros(v.size, dtype=np.int64)
        n_z = 1
    code = (z * 20 + v * 10 + ebin).astype(np.int64)
    return np.bincount(code, minlength=int(n_z) * 20).reshape(int(n_z), 2, 10)


def bootstrap_cmi(count: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    flat = count.ravel().astype(np.int64)
    probs = flat / flat.sum()
    vals = np.empty(N_BOOT)
    for i in range(N_BOOT):
        vals[i] = cmi_table(rng.multinomial(int(flat.sum()), probs).reshape(count.shape))
    return vals


def ci(vals: np.ndarray) -> list[float]:
    return [float(x) for x in np.quantile(vals, [0.025, 0.975])]


def factor_result(name: str, raw: np.ndarray, v: np.ndarray, ebin: np.ndarray,
                  rng: np.random.Generator) -> dict:
    labels = raw.astype(str)
    valid = labels != ""
    factor_codes, factor_labels = codes(labels[valid])
    sizes = np.bincount(factor_codes, minlength=len(factor_labels))
    result = {
        "n": int(valid.sum()), "n_excluidos_vacios": int((~valid).sum()),
        "n_estratos": int(len(factor_labels)),
        "estratos_n_lt_20": int(np.sum(sizes < 20)),
        "tamanho_estrato_min": int(sizes.min()) if sizes.size else None,
        "tamanho_estrato_mediana": float(np.median(sizes)) if sizes.size else None,
        "tamanho_estrato_max": int(sizes.max()) if sizes.size else None,
    }
    count = make_counts(v[valid], ebin[valid], factor_codes, len(factor_labels))
    val = cmi_table(count)
    boots = bootstrap_cmi(count, rng)
    result.update({"I_V_E_dado_Z_bits_plugin": val, "IC95_bootstrap_empresa": ci(boots),
                   "bootstrap_n": N_BOOT, "bootstrap_semente": SEED})
    return result


def analyze(pop: str, data: np.lib.npyio.NpzFile, rng: np.random.Generator) -> dict:
    v = data[f"{pop}__V"].astype(float)
    e = data[f"{pop}__E"].astype(float)
    valid = np.isfinite(v) & np.isfinite(e)
    v, e = v[valid], e[valid]
    vu, vi = np.unique(v, return_inverse=True)
    if len(vu) != 2:
        raise ValueError(f"Expected two V categories for {pop}, found {vu.tolist()}")
    cuts = np.quantile(e, np.arange(1, 10) / 10)
    ebin = np.searchsorted(cuts, e, side="right").astype(np.int64)
    count = make_counts(vi, ebin, None, 1)
    marg = cmi_table(count)
    marg_boot = bootstrap_cmi(count, rng)
    raw_diff = float(e[vi == 1].mean() - e[vi == 0].mean())
    # Resample company-level E values within each observed V category.
    dboot = np.empty(N_BOOT)
    for b in range(N_BOOT):
        means = []
        for k in range(2):
            vals = e[vi == k]
            means.append(float(rng.choice(vals, size=vals.size, replace=True).mean()))
        dboot[b] = means[1] - means[0]
    out = {
        "n_empresas": int(v.size), "V_valores": [float(x) for x in vu],
        "n_por_V": {str(float(x)): int(np.sum(v == x)) for x in vu},
        "E_decis_limites": [float(x) for x in cuts],
        "E_mean_por_V": {str(float(vu[k])): float(e[vi == k].mean()) for k in range(2)},
        "E_mediana_por_V": {str(float(vu[k])): float(np.median(e[vi == k])) for k in range(2)},
        "I_V_Ebin_bits_plugin": marg, "IC95_bootstrap_empresa": ci(marg_boot),
        "diferenca_media_E_V_alto_menos_baixo": raw_diff,
        "IC95_diferenca_media_bootstrap_empresa": ci(dboot),
    }
    factors = {}
    for name in FACTORS:
        factors[name] = factor_result(name, data[name][valid], vi, ebin, rng)
    # Joint conditional estimate only if every occupied joint stratum has n >= 20.
    raw_isic = data["isic"][valid].astype(str)
    raw_sector = data["setor"][valid].astype(str)
    jvalid = (raw_isic != "") & (raw_sector != "")
    ic, ilabs = codes(raw_isic[jvalid]); sc, slabs = codes(raw_sector[jvalid])
    joint = ic * len(slabs) + sc
    ju, jc = np.unique(joint, return_inverse=True)
    jsizes = np.bincount(jc)
    joint_info = {"n": int(jvalid.sum()), "n_estratos": int(len(ju)),
                  "estratos_n_lt_20": int(np.sum(jsizes < 20)),
                  "estimavel_segundo_protocolo": bool(np.all(jsizes >= 20))}
    if np.all(jsizes >= 20):
        tab = make_counts(vi[jvalid], ebin[jvalid], jc, len(ju))
        jboot = bootstrap_cmi(tab, rng)
        joint_info.update({"I_V_Ebin_dado_isic_setor_bits_plugin": cmi_table(tab),
                           "IC95_bootstrap_empresa": ci(jboot)})
    else:
        joint_info["motivo"] = "at least one occupied joint stratum has fewer than 20 companies; estimate omitted by pre-registered rule"
    out["condicional_por_fator"] = factors
    out["condicional_conjunta_isic_setor"] = joint_info
    out["nota"] = "Plug-in entropies have finite bias; the bootstrap quantifies sampling variation, it does not correct this bias."
    return out


def write_stratum_distributions(data: np.lib.npyio.NpzFile, output_dir: Path) -> None:
    """Point summaries of E within V by stored factor, for the primary population."""
    v = data["max_ieq__m3__V"].astype(float)
    e = data["max_ieq__m3__E"].astype(float)
    vu = np.unique(v)
    for factor in FACTORS:
        raw = data[factor].astype(str)
        valid = np.isfinite(v) & np.isfinite(e) & (raw != "")
        rows = []
        for stratum in np.unique(raw[valid]):
            m_z = valid & (raw == stratum)
            for value in vu:
                vals = e[m_z & (v == value)]
                rows.append({"fator": factor, "estrato": stratum, "V": float(value), "n": int(vals.size),
                             "E_mean": float(vals.mean()) if vals.size else None,
                             "E_median": float(np.median(vals)) if vals.size else None,
                             "E_p10": float(np.quantile(vals, .10)) if vals.size else None,
                             "E_p90": float(np.quantile(vals, .90)) if vals.size else None})
        with (output_dir / f"distribuicao_E_por_{factor}.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("npz", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    digest = sha256(args.npz)
    if digest != EXPECTED_SHA:
        raise SystemExit(f"SHA mismatch; got {digest}, expected {EXPECTED_SHA}")
    data = np.load(args.npz, allow_pickle=True)
    rng = np.random.default_rng(SEED)
    results = {pop: analyze(pop, data, rng) for pop in POPULATIONS}
    result = {"npz_sha256": digest, "npz_mutado": False, "unidade": "empresa vencedora preservada",
              "estimador": "plug-in MI/CMI, log2; nonparametric bootstrap by company, 95% percentile",
              "bootstrap_replicas": N_BOOT, "seed": SEED,
              "primaria": "max_ieq__m3", "alternativas_exploratorias": list(POPULATIONS[1:]),
              "resultados": results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_stratum_distributions(data, args.output.parent)
    print(f"sha256={digest}; primary_n={results['max_ieq__m3']['n_empresas']}; output={args.output}")


if __name__ == "__main__":
    main()
