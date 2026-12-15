"""E01 host and critical-host dependence. Publish only aggregate estimates."""
from __future__ import annotations

import argparse
import json
import platform

import numpy as np
import scipy
from scipy.sparse import csr_matrix, vstack
from scipy.special import xlogy

from inputs import (CACHE, HOSTS, MATRIX, MODEL_SHA, NPZ, NPZ_SHA, PANEL_SHA, PRODUCER_SHA, ROOT,
                    SELECTED, producer, require, sha)

OUTPUT = ROOT / "outputs"
SEED, REPLICATES = 20261212, 2000
PREREG = "5cf411c7a184c22c2fa34075dbc0fc88ad62884cbcd4eb04d35a8e24061f5dfd"
HISTORY = "3c1ed9b40ea45f4a0e21b5ba537ed9e68fbf50926779ec6c195f0080629c46d4"


def write(name, result):
    (OUTPUT / name).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


def verify_selection():
    prod, core, model = producer()
    from isic import parametros_por_registro
    from setor_comparacao import grupo

    require(sha(ROOT / "protocolo.md") == PREREG, "Preregistration changed")
    require(sha(OUTPUT / "selected_.json") == HISTORY, "Historical output changed")
    replay = json.loads((CACHE / "replay.json").read_text())
    require(replay["eligible_host_sha256"] == sha(HOSTS), "Wrong host file")
    with np.load(HOSTS, allow_pickle=True) as h:
        ref, apex, host, v, e = (h[k] for k in ("ref", "raiz", "host", "V", "E_m3"))
        ids, comp, sizes = np.unique(ref, return_inverse=True, return_counts=True)
        require(len(ids) == 248317 and len(v) == 1502930, "Incomplete population")
        with np.load(NPZ, allow_pickle=True) as frozen:
            require(np.array_equal(ids, frozen["ref"]), "Ambiguous company alignment")
            sector, isic = frozen["setor"], frozen["isic"]
            expected = {k: frozen[f"max_ieq__m3__{k}"] for k in ("V", "E", "IEQ", "Q", "H", "theta", "x")}
        require(np.array_equal(h["isic"], isic[comp]) and np.array_equal(h["sector"], sector[comp]),
                "Host stratum disagreement")
    require(np.array_equal([grupo(code)["setor"] or "default" for code in isic], sector),
            "Sector grouping changed")
    require(np.array_equal(np.unique(v), [0.35, 1.0]) and np.isfinite(e).all(), "Invalid V/E")
    params = parametros_por_registro([{"isic4": code} for code in isic])
    formula = core.carregar_priors_ieq_v2_publico()["formula"]
    a, b, floor = formula["a"], formula["b"], core._EPSILON
    priority = np.unique(host, return_inverse=True)[1]
    pairs = np.lexsort((priority, comp))
    require(not np.any((np.diff(priority[pairs]) == 0) & (np.diff(comp[pairs]) == 0)),
            "Duplicate eligible company-host pair")
    del pairs

    def select(score):
        components = core.calcular_ieq_v2_publico_batch(
            v, score, sector[comp], 2026, td=params["td"][comp], mu_s_h=params["mu_s"][comp],
            lambda0_idx=params["lambda0_idx"][comp], d_ext=params["d_ext"][comp],
            ano_migracao=params["ano_migracao"])
        x = np.maximum(v, floor) ** a * np.maximum(score, floor) ** b
        company, selected = prod._eleger(comp, (-components["IEQ"], -x, (~apex).astype(np.int8), priority))
        require(np.array_equal(company, np.arange(len(ids))), "Incomplete company selection")
        return selected, {"V": v, "E": score, "x": x, **components}

    selected, components = select(e)
    equality = {}
    for key, target in expected.items():
        actual = components[key][selected]
        exact = int(np.count_nonzero(actual == target))
        equality[key] = {"exact": exact, "rate": exact / len(ids),
                         "max_abs_difference": float(np.max(np.abs(actual - target))),
                         "within_tolerance": int(np.isclose(actual, target, atol=1e-12, rtol=1e-10).sum())}
    cached = None
    if SELECTED.exists():
        with np.load(SELECTED, allow_pickle=True) as prior:
            require(np.array_equal(prior["ref"], ids), "Misaligned recovered selection")
            cached = {"sha256": sha(SELECTED), "exact_host_names": int(np.sum(host[selected] == prior["host"])),
                      "V_exact": int(np.sum(v[selected] == prior["V"])), "E_exact": int(np.sum(e[selected] == prior["E"]))}
            require(min(cached[k] for k in ("exact_host_names", "V_exact", "E_exact")) == len(ids),
                    "Recovered selection differs")
    at_max = components["IEQ"] == components["IEQ"][selected][comp]
    at_max_x = at_max & (components["x"] == components["x"][selected][comp])
    tie = lambda mask: int(np.sum(np.bincount(comp[mask], minlength=len(ids)) > 1))
    stats = {"registry_replay": replay, "panel_commit": PANEL_SHA, "producer_sha256": PRODUCER_SHA,
             "model_sha256": MODEL_SHA, "frozen_npz_sha256": NPZ_SHA, "protocol_sha256": PREREG,
             "historical_output_sha256": HISTORY, "recovered_selection": cached, "matched_companies": len(ids),
             "duplicate_eligible_keys": 0, "components": equality, "companies_tied_at_max_IEQ": tie(at_max),
             "companies_tied_at_max_IEQ_and_x": tie(at_max_x),
             "companies_with_one_host": int(np.sum(sizes == 1)), "companies_with_many_hosts": int(np.sum(sizes > 1)),
             "host_count_maximum": int(sizes.max()), "E_tolerance": {"atol": 1e-12, "rtol": 1e-10},
             "pre_registered_V_E_min_rate": 0.999, "python": platform.python_version(),
             "numpy": np.__version__, "scipy": scipy.__version__}
    stats["accepted"] = all(equality[k]["rate"] >= 0.999 for k in ("V", "E"))
    write("acceptance.json", stats)
    require(stats["accepted"], "V/E acceptance failed")
    require(all(obj["exact"] == len(ids) for obj in equality.values()), "Inspect residuals before interpretation")
    return (prod, model, comp, sizes, sector, isic, v, e, selected, select)


def cells(v, e, edges, z, comp):
    """Linearised (stratum, V, E-bin) cell indices."""
    codes = np.searchsorted(edges[1:-1], e, side="right")
    return (z[comp] * 2 + (v == 1.0)) * (len(edges) - 1) + codes


def information(table):
    """Plug-in I(V; E | Z) in bits. Use a single stratum to get marginal I."""
    total = table.sum()
    if total <= 0:
        return np.nan
    def f(x):
        return xlogy(x, x).sum()
    value = f(table) + f(table.sum(axis=(1, 2))) - f(table.sum(axis=1)) - f(table.sum(axis=2))
    return float(value / (total * np.log(2)))


def measures(table):
    return np.array([information(table.sum(axis=0, keepdims=True)), information(table)])


def occupancy(table):
    counts = table.sum(axis=(1, 2))
    sparse = counts < 20
    return {"n": int(counts.sum()), "strata": len(counts), "strata_lt20": int(sparse.sum()),
            "observations_in_strata_lt20": int(counts[sparse].sum()),
            "fraction_in_strata_lt20": float(counts[sparse].sum() / counts.sum()),
            "size_ranges": dict(zip(("1", "2-4", "5-9", "10-19", "20-99", "100+"),
                                    np.histogram(counts, bins=[1, 2, 5, 10, 20, 100, np.inf])[0].tolist())),
            "strata_with_both_V_levels": int(np.sum((table.sum(2) > 0).all(1))),
            "occupied_joint_cells": int(np.count_nonzero(table)), "possible_joint_cells": int(table.size),
            "aggregate_table_by_V": table.sum(0).astype(int).tolist()}


def categories(sector, isic):
    # Preserve the original string for every combination, including empty ISIC.
    return np.unique(np.array([f"{s}\x1f{i}" for s, i in zip(sector, isic)]), return_inverse=True)[1]


def tables(index, comp, selected, shape, weights=None):
    m = np.prod(shape)
    return [np.bincount(index, weights=weights, minlength=m).reshape(shape),
            np.bincount(index[selected], minlength=m).reshape(shape)]


def dependence(comp, sizes, sector, isic, v, e, selected):
    z = categories(sector, isic)
    n, nz = len(sizes), int(z.max() + 1)
    edges = np.unique(np.quantile(e, np.linspace(0, 1, 11)))
    nb = len(edges) - 1
    shape = (nz, 2, nb)
    cell = cells(v, e, edges, z, comp)
    # Column j contains the company's entire fixed stratum x V x E table.
    # Repeating a column repeats its deterministically selected host as well.
    def matrix(idx, clients):
        return csr_matrix((np.ones(len(idx)), (idx, clients)), shape=(nz * 2 * nb, n))
    hosts = matrix(cell, comp)
    chosen = matrix(cell[selected], comp[selected])
    balanced = hosts.multiply(1 / sizes)
    all_tables = vstack((hosts, chosen, balanced), format="csr")
    original = (all_tables @ np.ones(n)).reshape(3, *shape)
    require(np.array_equal(original[:2], tables(cell, comp, selected, shape)), "Count check failed")
    names = ["hosts", "selected", "equal_company_weight", "selected_minus_hosts",
             "selected_minus_equal_company_weight", "equal_company_weight_minus_hosts"]

    def estimates(t):
        h, s, b = (measures(table) for table in t)
        return np.array([h, s, b, s - h, s - b, b - h])

    point = estimates(original)
    historical = json.loads((OUTPUT / "selected_.json").read_text())["resultados"]["max_ieq__m3"]
    cuts = np.quantile(e[selected], np.arange(1, 10) / 10)
    h = np.histogram2d(v[selected], e[selected], bins=([0, 0.5, 1], np.r_[-np.inf, cuts, np.inf]))[0]
    check = information(h[None])
    require(abs(check - historical["I_V_Ebin_bits_plugin"]) < 1e-12, "Historical estimate differs")
    require(np.array_equal(cuts, historical["E_decis_limites"]), "Historical thresholds differ")
    mean_shift = lambda x, y: float(y[x == 1].mean() - y[x == 0.35].mean())
    result = {"units": "bits", "V_levels": [0.35, 1.0], "host_edges": edges.tolist(),
              "historical_selected_MI_own_cutpoints": check,
              "mean_E_1_minus_035": {"hosts": mean_shift(v, e), "selected": mean_shift(v[selected], e[selected])},
              "occupancy": {names[i]: occupancy(original[i]) for i in (0, 1)},
              "sensitivity": {}, "replicates": REPLICATES, "seed": SEED}
    # Supplementary summaries for the earlier protocols. Keep the primary strata intact.
    for q in (4, 20):
        qedges = np.unique(np.quantile(e, np.linspace(0, 1, q + 1)))
        idx = cells(v, e, qedges, z, comp)
        tt = tables(idx, comp, selected, (nz, 2, len(qedges) - 1))
        result["sensitivity"][f"host_quantiles_{q}"] = {
            "edges": qedges.tolist(), "hosts_MI_CMI": measures(tt[0]).tolist(),
            "selected_MI_CMI": measures(tt[1]).tolist()}
    group = np.unique(sector, return_inverse=True)[1]
    first = np.unique(z, return_index=True)[1]
    by_sector = np.eye(group.max()+1)[group[first]].T
    supports = {"joint_ge30_companies": original[1].sum((1, 2)) >= 30,
                "known_ISIC": isic[first] != ""}
    for i in (0, 1):
        for key, support in supports.items():
            subset = original[i, support]
            result["sensitivity"].setdefault(key, {})[names[i]] = {
                "n": int(subset.sum()), "strata": int(support.sum()), "CMI": information(subset)}
        sector_table = (by_sector @ original[i].reshape(nz, -1)).reshape(-1, 2, nb)
        result["sensitivity"].setdefault("sector_CMI", {})[names[i]] = information(sector_table)
    rng = np.random.default_rng(SEED)
    draws = []
    for _ in range(REPLICATES):
        multiplicity = np.bincount(rng.integers(n, size=n), minlength=n)
        current = estimates((all_tables @ multiplicity).reshape(3, *shape))
        if np.isfinite(current).all():
            draws.append(current)
    result.update(invalid=REPLICATES - len(draws), invalid_rate=(REPLICATES - len(draws)) / REPLICATES)
    require(draws, "No valid bootstrap replicates")
    pct = np.quantile(draws, [0.025, 0.975], axis=0)
    result["estimates"] = {
        name: {stat: {"point": float(point[i, j]), "CI95": pct[:, i, j].tolist()}
               for j, stat in enumerate(("MI", "CMI_sector_ISIC"))}
        for i, name in enumerate(names)}
    write("dependence.json", result)
    print(json.dumps(result["estimates"]), flush=True)
    return edges


def ablations(prod, model, comp, sizes, sector, isic, v, e, selected, select):
    """Leave each complete acquisition group out of the host score, without refitting."""
    with np.load(MATRIX) as data:
        require(str(data["host_sha256"]) == sha(HOSTS), "Matrix order not certified")
        names = data["names"].tolist()
        require(names == model["sinais"], "Signal order differs")
        x, o = data["X"], data["O"]
    require(np.array_equal(e, prod.e_artefato_vetor(x, o, names, model)), "M3 reconstruction failed")
    z = categories(sector, isic)
    edges = np.unique(np.quantile(e, np.linspace(0, 1, 11)))
    shape = (int(z.max()) + 1, 2, len(edges) - 1)
    outcomes = []
    for group in model["grupos"]:
        altered = {**model, "grupos": [g for g in model["grupos"] if g["name"] != group["name"]]}
        score = prod.e_artefato_vetor(x, o, names, altered)
        new_selected, components = select(score)
        del components
        idx = cells(v, score, edges, z, comp)
        host_table, fixed_table = tables(idx, comp, selected, shape)
        new_table = np.bincount(idx[new_selected], minlength=np.prod(shape)).reshape(shape)
        # Same grid rule applied to the ablated score: separates scale shift from lost association.
        own = np.unique(np.quantile(score, np.linspace(0, 1, 11)))
        own_idx = cells(v, score, own, z, comp)
        own_shape = (shape[0], 2, len(own) - 1)
        own_host = np.bincount(own_idx, minlength=np.prod(own_shape)).reshape(own_shape)
        own_new = np.bincount(own_idx[new_selected], minlength=np.prod(own_shape)).reshape(own_shape)
        outcomes.append({
            "own_edges_host_MI_CMI": measures(own_host).tolist(),
            "own_edges_reselected_MI_CMI": measures(own_new).tolist(),
            "removed": group["name"], "signals": group["signals"],
            "fully_observed_hosts": int(o[:, [names.index(key) for key in group["signals"]]].all(1).sum()),
            "changed_critical_host": int(np.sum(new_selected != selected)),
            "host_MI_CMI": measures(host_table).tolist(), "fixed_selected_MI_CMI": measures(fixed_table).tolist(),
            "reselected_MI_CMI": measures(new_table).tolist()})
        print(f"{group['name']} complete", flush=True)
    write("ablations.json", {"matrix_sha256": sha(MATRIX), "n_companies": len(sizes), "n_hosts": len(v),
                             "host_edges": edges.tolist(), "scale_L_U_epsilon": [model[k] for k in ("L", "U", "epsilon")],
                             "units": "bits", "results": outcomes})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=("acceptance", "dependence", "ablations"))
    args = parser.parse_args()
    data = verify_selection()
    if args.only in (None, "dependence"):
        dependence(*data[2:-1])
    if args.only in (None, "ablations"):
        ablations(*data)
