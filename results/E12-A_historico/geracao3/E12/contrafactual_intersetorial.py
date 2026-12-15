#!/usr/bin/env python3
"""E12-A profile counterfactuals; writes aggregate outputs only.

Reproduction environment: `uv run --offline --with numpy --with scipy python ...`.
SciPy supplies efficient tie-aware rank statistics; no network is used.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau, rankdata

NPZ = Path("<local-path>")
ENGINE = Path("<local-path>")
TD = ENGINE / "<private-source-path>"
THETA = ENGINE / "<private-source-path>"
STRUCT = ENGINE / "core/config/isic/isic_rev4_structure.csv"
EXPECTED = {
    "npz": "0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20",
    "td": "5061f16a78d1c86f606837e4adf1a52f29ae21c52d7d06ffe05622556068cb2b",
    "theta": "f93ee5d42984a4579d0f9668988acd5081929936222b3a67faa034979d488a3c",
    "struct": "18b645efc5a0b001fda5852cfd0690eb579011651e405631e50cb2d271ee2cc6",
}
N_EXPECTED = 248_317
EPS, M, C = 0.05, 1.15, 1.0
HERE = Path(__file__).resolve().parent
LINEAGE = HERE / "saidas/linhagem-agregado.json"
LINEAGE_SHA256 = "6ccec0076bffaafe7bd253b090873a0377c5b0df9befb603419767a7d7fd4e6f"
CHECKPOINT = HERE / "contrafactual-agregado.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def verify_saved_lineage(npz_hash):
    if sha(LINEAGE) != LINEAGE_SHA256:
        raise SystemExit("Hash do checkpoint de linhagem divergente")
    audit = json.loads(LINEAGE.read_text(encoding="utf-8"))
    if not (
        audit["npz_sha256"] == npz_hash
        and audit["aceite_100_porcento"]
        and audit["populacao_npz"] == audit["coincidencia_conjuntos_linhas"]
        == audit["igualdade_textual_exata_linhas"] == N_EXPECTED
    ):
        raise SystemExit("Lineage checkpoint does not attest full textual identity of the ISIC")


def source_tables():
    paths = {"npz": NPZ, "td": TD, "theta": THETA, "struct": STRUCT}
    hashes = {k: sha(v) for k, v in paths.items()}
    if hashes != EXPECTED:
        raise SystemExit("Input hash diverges from the pre-registration; calculation cancelled")
    trows, lrows, srows = read_csv(TD), read_csv(THETA), read_csv(STRUCT)
    td = {r["isic4"]: r for r in trows}
    lam = {r["isic4"]: (float(r["lambda0_idx"]), float(r["d_ext"])) for r in lrows}
    if set(td) != set(lam) or len(td) != 142:
        raise SystemExit("Tabelas de perfis inconsistentes")
    sections: dict[str, list[str]] = defaultdict(list)
    section_by_div: dict[str, str] = {}
    active = None
    code_title = {}
    for r in srows:
        code = r["Code"].strip()
        code_title[code] = r.get("Title", "")
        if code.isalpha():
            active = code.upper()
            sections[active]
        elif len(code) == 2 and active:
            sections[active].append(code)
            section_by_div[code] = active
    # Map descendants to their division and then section for sector summaries.
    section_by_code = {}
    for r in srows:
        code = r["Code"].strip()
        if code.isdigit() and len(code) >= 2:
            div = code[:2]
            if div in section_by_div:
                section_by_code[code] = section_by_div[div]
    return td, lam, sections, section_by_code, code_title, hashes


def profiles_for(code: str, td: dict, sections: dict[str, list[str]]) -> list[str]:
    code = code.strip()
    if code.isalpha():
        return [d for d in sections.get(code.upper(), []) if d in td]
    for n in (4, 3, 2):
        if len(code) >= n and code[:n] in td:
            return [code[:n]]
    return []


def profile_parameters(profiles, td, lam, eps=EPS):
    # Engine rules: maximum TD over profiles with horizons; minimum operational theta.
    horizon_profiles = [p for p in profiles if td[p]["td_central"].strip()]
    tds = {}
    for scenario, field in (("low", "td_baixo"), ("central", "td_central"), ("high", "td_alto")):
        vals = []
        for p in horizon_profiles:
            value = td[p][field].strip()
            if not value and scenario == "high":
                value = td[p]["td_estresse_alto"].strip()
            if value:
                vals.append(float(value))
        tds[scenario] = max(vals) if vals else np.nan
    theta_values = []
    for p in profiles:
        rate, ext = lam[p]
        theta_values.append(max(eps, ((1 / (2035 - 2026)) / (rate * (1 + 0.3 * ext))) * 4.1))
    theta = min(theta_values) if theta_values else np.nan
    return tds, theta, len(profiles) > 0 and len(horizon_profiles) > 0


def band(x):
    return np.minimum((x // 20).astype(np.int8), 4)


def pair_ties(a):
    _, counts = np.unique(a, return_counts=True)
    return int(np.sum(counts.astype(np.int64) * (counts - 1) // 2))


def metrics(base, scenario):
    if len(base) < 2:
        return {"n": int(len(base)), "inversion_fraction": None, "kendall_tau_b": None,
                "spearman": None, "class_change": None, "ties_base_pct": None,
                "ties_scenario_pct": None}
    tau = float(kendalltau(base, scenario, variant="b").statistic)
    spearman = float(np.corrcoef(rankdata(base), rankdata(scenario))[0, 1])
    n0 = len(base) * (len(base) - 1) // 2
    ties_x, ties_y = pair_ties(base), pair_ties(scenario)
    _, joint_counts = np.unique(np.column_stack((base, scenario)), axis=0, return_counts=True)
    ties_xy = int(np.sum(joint_counts.astype(np.int64) * (joint_counts - 1) // 2))
    comparable = n0 - ties_x - ties_y + ties_xy
    denom = math.sqrt((n0 - ties_x) * (n0 - ties_y))
    inv = int(round((comparable - tau * denom) / 2))
    invfrac = float(inv / (n0 - ties_x)) if n0 > ties_x else 0.0
    return {"n": int(len(base)), "inversions": int(inv), "inversion_fraction": float(invfrac),
            "kendall_tau_b": float(tau), "spearman": spearman,
            "class_change": float(np.mean(band(base) != band(scenario))),
            "ties_base_pct": float(pair_ties(base) / n0),
            "ties_scenario_pct": float(pair_ties(scenario) / n0)}


def summarize_delta(base, scenario):
    d = scenario - base
    return {"delta_ieq_p05": float(np.quantile(d, .05)), "delta_ieq_p50": float(np.quantile(d, .5)),
            "delta_ieq_p95": float(np.quantile(d, .95)), "mean_delta_ieq": float(np.mean(d))}


def write_supplement(path, base, scenarios, mask, no_code, incomplete_profiles):
    checkpoint = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
    saved_metrics = checkpoint["metricas_populacao_estimavel"]
    if checkpoint["npz_sha256"] != EXPECTED["npz"] or int(mask.sum()) != checkpoint["cobertura"]["estimaveis"]:
        raise SystemExit("Coverage or hash incompatible with the saved counterfactual")
    matrices = {}
    for name, scores in scenarios.items():
        reference, estimate = base[mask], scores[mask]
        if not np.isfinite(estimate).all():
            raise SystemExit(f"Scenario with non-estimable values in the common cohort: {name}")
        observed = {**metrics(reference, estimate), **summarize_delta(reference, estimate)}
        previous = saved_metrics.get("central_vs_npz" if name == "td_central_theta_x1" else name)
        if previous is not None:
            for key, value in observed.items():
                if not math.isclose(value, previous[key], rel_tol=1e-12, abs_tol=1e-14):
                    raise SystemExit(f"Metric differs from the checkpoint: {name}, {key}")
        counts = np.bincount(5 * band(reference) + band(estimate), minlength=25).reshape(5, 5)
        total_pairs = math.comb(len(reference), 2)
        matrices[name] = {
            **observed,
            "pairs_base_strictly_ordered": total_pairs - pair_ties(reference),
            "class_changes": int(len(reference) - np.trace(counts)),
            "class_transition_matrix": counts.tolist(),
            "checkpoint_metrics_verified": previous is not None,
        }
    result = {
        "npz_sha256": EXPECTED["npz"],
        "lineage_sha256": LINEAGE_SHA256,
        "counterfactual_checkpoint_sha256": sha(CHECKPOINT),
        "target_population": len(base),
        "without_isic": int(no_code.sum()),
        "s2_estimable": int(mask.sum()),
        "s2_estimable_with_any_profile_without_horizon": int((mask & incomplete_profiles).sum()),
        "all_profiles_require_horizon_eligible": int((mask & ~incomplete_profiles).sum()),
        "reference": "max_ieq__m3__IEQ",
        "matrix_axes": "rows: frozen IEQ bands; columns: scenario IEQ bands; edges: 0,20,40,60,80,100",
        "scenarios": matrices,
    }
    with path.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", type=Path)
    ap.add_argument("--saida-publica", type=Path)
    ap.add_argument("--mapa-perfis", type=Path)
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--suplemento", type=Path, help="Writes a new 3x3 aggregate; reuses the saved CIs")
    args = ap.parse_args()
    full_outputs = [args.saida, args.saida_publica, args.mapa_perfis]
    if args.suplemento:
        if any(full_outputs):
            ap.error("--suplemento is incompatible with the outputs of the complete execution")
        outputs = [args.suplemento]
    else:
        if not all(full_outputs) or args.bootstrap < 1:
            ap.error("The complete execution requires the three outputs and at least one replicate")
        outputs = full_outputs
    if len(set(path.resolve() for path in outputs)) != len(outputs) or any(path.exists() for path in outputs):
        ap.error("Use new and distinct output paths")
    td, lam, sections, section_by_code, code_title, hashes = source_tables()
    verify_saved_lineage(hashes["npz"])
    z = np.load(NPZ, allow_pickle=True)
    if len(z["ref"]) != N_EXPECTED:
        raise SystemExit("Unexpected population")
    V = np.asarray(z["max_ieq__m3__V"], dtype=float)
    E = np.asarray(z["max_ieq__m3__E"], dtype=float)
    base = np.asarray(z["max_ieq__m3__IEQ"], dtype=float)
    h0 = np.asarray(z["max_ieq__m3__H"], dtype=float)
    theta0 = np.asarray(z["max_ieq__m3__theta"], dtype=float)
    x = V * np.sqrt(E)
    isic = ["" if q is None else str(q) for q in z["isic"]]
    sectors = ["" if q is None else str(q) for q in z["setor"]]
    n = len(base)
    codes_by_row, profiles_by_row, sector_by_row = [], [], []
    tdv = {s: np.full(n, np.nan) for s in ("low", "central", "high")}
    thv, first_tdv, first_thv = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    complete = np.zeros(n, dtype=bool)
    no_code = np.zeros(n, dtype=bool)
    unresolved = np.zeros(n, dtype=bool)
    no_horizon = np.zeros(n, dtype=bool)
    incomplete_profiles = np.zeros(n, dtype=bool)
    profile_counts = Counter()
    profiles_by_row = []
    sector_by_row = []
    for i, raw in enumerate(isic):
        codes = [c.strip() for c in raw.split("|") if c.strip()]
        codes_by_row.append(codes)
        no_code[i] = not codes
        resolved_by_code = [profiles_for(c, td, sections) for c in codes]
        profs = sorted({p for pp in resolved_by_code for p in pp})
        profiles_by_row.append(profs)
        unresolved[i] = bool(codes and any(not pp for pp in resolved_by_code))
        ps = {s for c in codes for s in ((c.upper(),) if c.isalpha() else (section_by_code.get(c[:2], ""),)) if s}
        sector_by_row.append(sorted(ps))
        profile_counts.update(profs)
        if profs and not unresolved[i]:
            incomplete_profiles[i] = any(not td[p]["td_central"].strip() for p in profs)
            tds, theta, has_td = profile_parameters(profs, td, lam)
            for s in tds: tdv[s][i] = tds[s]
            thv[i] = theta
            no_horizon[i] = not has_td
            complete[i] = has_td and np.isfinite(theta)
        if codes:
            first = profiles_for(codes[0], td, sections)
            if first:
                tfirst, theta_first, ok = profile_parameters(first, td, lam)
                if ok:
                    first_tdv[i] = tfirst["central"]
                    first_thv[i] = theta_first

    # Formula helpers; use the original arrays for one-factor components only.
    def calc_h(h, theta_arr, m=M, c=C):
        expo = theta_arr / (x + theta_arr)
        q = h * np.power(V, expo) * np.power(E, .5 * expo)
        return 100 * np.minimum(c, m * q)

    def calc(td_arr, theta_arr, m=M, c=C):
        h = 1 / (1 + np.exp(-.2197 * (2026 + td_arr - 2038)))
        return calc_h(h, theta_arr, m=m, c=c)

    central = calc(tdv["central"], thv)
    joint = {}
    for ts, tda in (("low", tdv["low"]), ("high", tdv["high"])):
        for mult in (.5, 1, 2):
            joint[f"td_{ts}_theta_x{mult:g}"] = calc(tda, thv * mult)
    mask = complete & np.isfinite(base) & np.isfinite(central)
    if args.suplemento:
        for mult in (.5, 1, 2):
            joint[f"td_central_theta_x{mult:g}"] = calc(tdv["central"], thv * mult)
        write_supplement(args.suplemento, base, joint, mask, no_code, incomplete_profiles)
        return

    args.mapa_perfis.parent.mkdir(parents=True, exist_ok=True)
    with args.mapa_perfis.open("x", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["isic4", "td_baixo", "td_central", "td_alto_resolvido", "lambda0_idx", "d_ext", "theta_base", "fonte_commit"])
        for p in sorted(td):
            q = td[p]; rate, ext = lam[p]
            high = q["td_alto"].strip() or q["td_estresse_alto"].strip()
            th = max(EPS, ((1 / 9) / (rate * (1 + .3 * ext))) * 4.1)
            w.writerow([p, q["td_baixo"], q["td_central"], high, rate, ext, f"{th:.12g}", "private revision"])
    # Factorial attribution: leave the other historical NPZ parameter fixed.
    td_only = calc(tdv["central"], theta0)
    theta_only = calc_h(h0, thv)

    n_est = int(mask.sum())
    full_stats = {"central_vs_npz": {**metrics(base[mask], central[mask]), **summarize_delta(base[mask], central[mask])},
                  "td_only_vs_npz": {**metrics(base[mask], td_only[mask]), **summarize_delta(base[mask], td_only[mask])},
                  "theta_only_vs_npz": {**metrics(base[mask], theta_only[mask]), **summarize_delta(base[mask], theta_only[mask])}}
    for name, a in joint.items():
        full_stats[name] = {**metrics(base[mask], a[mask]), **summarize_delta(base[mask], a[mask])}

    # Multi-code aggregation vs first code, same rows only.
    multi_mask = mask & np.isfinite(first_tdv) & np.isfinite(first_thv)
    first_score = calc(first_tdv, first_thv)
    multi_stats = {"n": int(multi_mask.sum()),
                   "full_set_vs_first_code": {**metrics(first_score[multi_mask], central[multi_mask]),
                                              **summarize_delta(first_score[multi_mask], central[multi_mask])}}

    # Univariate sensitivities around the profile central scenario.
    sens = {"floor_theta": {}, "multiplier": {}, "cap": {}}
    for eps in (.01, .05, .10):
        th_e = np.full(n, np.nan)
        for i, profs in enumerate(profiles_by_row):
            if complete[i]: th_e[i] = profile_parameters(profs, td, lam, eps=eps)[1]
        sens["floor_theta"][str(eps)] = metrics(central[mask], calc(tdv["central"], th_e)[mask])
    for m in (1, 1.15, 1.30): sens["multiplier"][str(m)] = metrics(central[mask], calc(tdv["central"], thv, m=m)[mask])
    for c in (.90, 1, 1.10): sens["cap"][str(c)] = metrics(central[mask], calc(tdv["central"], thv, c=c)[mask])

    # Section memberships and percentile bootstrap of companies within each section.
    sector_ids = sorted({s for ss in sector_by_row for s in ss})
    rng = np.random.default_rng(120126)
    by_sector = {}
    for sec in sector_ids:
        idx = np.array([i for i, ss in enumerate(sector_by_row) if sec in ss], dtype=np.int64)
        eligible = idx[mask[idx]]
        base_s, score_s = base[eligible], central[eligible]
        observed = metrics(base_s, score_s)
        observed["population_n"] = int(len(idx))
        observed["eligible_n"] = int(len(eligible))
        boot = np.empty((args.bootstrap, 2), dtype=float)
        for b in range(args.bootstrap):
            draw = rng.integers(0, len(eligible), size=len(eligible)) if len(eligible) else np.array([], dtype=int)
            bm = metrics(base_s[draw], score_s[draw]) if len(eligible) else {}
            boot[b, 0] = bm.get("inversion_fraction", np.nan)
            boot[b, 1] = bm.get("class_change", np.nan)
        observed["ci95_bootstrap"] = {
            "inversion_fraction": [float(v) for v in np.nanquantile(boot[:, 0], [.025, .975])] if len(eligible) else [None, None],
            "class_change": [float(v) for v in np.nanquantile(boot[:, 1], [.025, .975])] if len(eligible) else [None, None],
            "replicates": args.bootstrap, "seed": 120126,
        }
        by_sector[sec] = observed

    reasons = {"sem_isic": int(no_code.sum()), "com_algum_codigo_nao_resolvido": int(unresolved.sum()),
               "sem_horizonte_apos_resolucao": int(no_horizon.sum()), "estimaveis": n_est,
               "nao_estimaveis": int(n - n_est)}
    result = {
        "protocolo": "E12-A; pre-registration private revision and extension private revision",
        "npz_sha256": hashes["npz"], "fontes_sha256": hashes, "n_populacao": n,
        "perfil_table_n": len(td), "perfil_counts_any_company": dict(sorted(profile_counts.items())),
        "cobertura": reasons, "referencia_ieq": "max_ieq__m3__IEQ",
        "estimand": "estimable only; conditional ranking and bands, integral denominator visible",
        "metricas_populacao_estimavel": full_stats,
        "efeito_agregacao_multicodigo": multi_stats,
        "sensibilidade_univariada": sens,
        "por_secao_isic_rev4": by_sector,
        "metodo_setor": "multi-membership by ISIC Rev.4 section; percentile bootstrap CI by company; legacy sector fields not used",
        "circularidade": "internal sensitivity of the IEQ; profiles and weights are inputs of the IEQ itself; without external validation of risk/efficacy",
    }
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
    with args.saida.open("x", encoding="utf-8") as f:
        f.write(rendered)
    args.saida.chmod(0o600)
    args.saida_publica.parent.mkdir(parents=True, exist_ok=True)
    with args.saida_publica.open("x", encoding="utf-8") as f:
        f.write(rendered)
    print(json.dumps({"arquivo_agregado": str(args.saida), "populacao": n, "estimaveis": n_est,
                      "secoes": len(sector_ids), "bootstrap": args.bootstrap}, ensure_ascii=False))


if __name__ == "__main__":
    main()
