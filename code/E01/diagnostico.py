"""E01 diagnostics: plug-in bias, sparsity, bootstrap shape and weighting. Aggregates only.

Supplements dependence.json and never replaces it: the preregistered point estimates and
percentile intervals are recomputed here and required to match exactly.
"""
from __future__ import annotations

import json

import numpy as np
from scipy.sparse import csr_matrix, vstack

from analise import (OUTPUT, REPLICATES, SEED, categories, cells, information, measures,
                     require, verify_selection, write)

GROUPS, NULL_REPLICATES = 200, 1000
STATS = ("MI", "CMI_sector_ISIC")
TABLES = ("hosts", "selected", "equal_company_weight", "selected_host_count_weight")
CONTRASTS = {
    "selected_minus_hosts": (1, 0),
    "equal_company_weight_minus_hosts": (2, 0),
    "selected_minus_equal_company_weight": (1, 2),
    "selected_host_count_weight_minus_hosts": (3, 0),
    "selected_minus_selected_host_count_weight": (1, 3),
}
NAMES = TABLES + tuple(CONTRASTS)


def occupied_df(table):
    """Miller-Madow degrees of freedom, summed over occupied strata."""
    used = table[table.sum((1, 2)) > 0]
    return int(np.sum((used > 0).sum((1, 2)) - (used.sum(2) > 0).sum(1) - (used.sum(1) > 0).sum(1) + 1))


def stratum_information(table):
    return np.array([information(t[None]) if t.sum() else 0.0 for t in table])


def null_distribution(table, rng):
    """Plug-in values with V shuffled within stratum: independence holds, margins are kept."""
    counts = np.rint(table).astype(np.int64)
    used = counts[counts.sum((1, 2)) > 0]
    pooled = counts.sum(0, keepdims=True)
    out = np.empty((NULL_REPLICATES, 2))
    for r in range(NULL_REPLICATES):
        for j, source in enumerate((pooled, used)):
            sim = np.empty_like(source)
            for i, t in enumerate(source):
                colors = t.sum(0)
                sim[i, 1] = rng.multivariate_hypergeometric(colors, t[1].sum(), method="marginals")
                sim[i, 0] = colors - sim[i, 1]
            out[r, j] = information(sim)
    return {stat: {"mean": float(out[:, j].mean()), "q97.5": float(np.quantile(out[:, j], 0.975))}
            for j, stat in enumerate(STATS)}


def main():
    data = verify_selection()
    comp, sizes, sector, isic, v, e, selected = data[2:-1]
    published = json.loads((OUTPUT / "dependence.json").read_text())
    z = categories(sector, isic)
    n, nz = len(sizes), int(z.max() + 1)
    edges = np.unique(np.quantile(e, np.linspace(0, 1, 11)))
    require(edges.tolist() == published["host_edges"], "Edges differ")
    shape = (nz, 2, len(edges) - 1)
    cell = cells(v, e, edges, z, comp)

    def matrix(idx, clients):
        return csr_matrix((np.ones(len(idx)), (idx, clients)), shape=(np.prod(shape), n))

    hosts, chosen = matrix(cell, comp), matrix(cell[selected], comp[selected])
    stack = vstack((hosts, chosen, hosts.multiply(1 / sizes), chosen.multiply(sizes)), format="csr")

    def tables(weights):
        return (stack @ weights).reshape(len(TABLES), *shape)

    def estimates(t):
        values = np.array([measures(table) for table in t])
        return np.vstack((values, [values[a] - values[b] for a, b in CONTRASTS.values()]))

    original = tables(np.ones(n))
    point = estimates(original)
    rng = np.random.default_rng(SEED)
    draws = np.array([estimates(tables(np.bincount(rng.integers(n, size=n), minlength=n)))
                      for _ in range(REPLICATES)])
    require(np.isfinite(draws).all(), "Invalid replicate")
    q = np.quantile(draws, [0.025, 0.975], axis=0)
    for i, name in enumerate(NAMES):
        if name in published["estimates"]:
            for j, stat in enumerate(STATS):
                old = published["estimates"][name][stat]
                require(np.allclose([point[i, j], *q[:, i, j]], [old["point"], *old["CI95"]], rtol=0, atol=1e-12),
                        f"Published result not reproduced: {name} {stat}")

    # Delete-a-group jackknife over companies, a second bias estimate that keeps host clustering.
    group = np.random.default_rng(SEED).permutation(n) % GROUPS
    leave = np.array([estimates(tables((group != g).astype(float))) for g in range(GROUPS)])
    jack_bias = (GROUPS - 1) * (leave.mean(0) - point)
    jack_se = np.sqrt((GROUPS - 1) / GROUPS * ((leave - leave.mean(0)) ** 2).sum(0))

    mean, sd = draws.mean(0), draws.std(0, ddof=1)
    bias = mean - point
    summary = {}
    for i, name in enumerate(NAMES):
        summary[name] = {}
        for j, stat in enumerate(STATS):
            d, p = draws[:, i, j], float(point[i, j])
            centred = d - mean[i, j]
            summary[name][stat] = {
                "point": p,
                "percentile_CI95_original": q[:, i, j].tolist(),
                "bootstrap": {"mean": float(mean[i, j]), "sd": float(sd[i, j]), "bias": float(bias[i, j]),
                              "skewness": float(np.mean(centred ** 3) / np.mean(centred ** 2) ** 1.5),
                              "fraction_of_draws_le_point": float(np.mean(d <= p)),
                              "quantiles_0_0.5_50_99.5_100": np.quantile(d, [0, .005, .5, .995, 1]).tolist()},
                "jackknife": {"bias": float(jack_bias[i, j]), "se": float(jack_se[i, j])},
                "alternative_basic_CI95": [2 * p - float(q[1, i, j]), 2 * p - float(q[0, i, j])],
                "alternative_bias_corrected_point": p - float(bias[i, j]),
                "alternative_bias_corrected_normal_CI95": [float(p - bias[i, j] + s * 1.959964 * sd[i, j])
                                                           for s in (-1, 1)]}

    rng_null = np.random.default_rng(SEED)
    bias_and_sparsity = {}
    for i, name in ((0, "hosts"), (1, "selected")):
        t = original[i]
        total, sizes_z = t.sum(), t.sum((1, 2))
        iz, small = stratum_information(t), sizes_z < 20
        pooled = t.sum(0, keepdims=True)
        bias_and_sparsity[name] = {
            "occupied_df_marginal_and_conditional": [occupied_df(pooled), occupied_df(t)],
            "miller_madow_bias": {s: occupied_df(x) / (2 * total * np.log(2)) for s, x in zip(STATS, (pooled, t))},
            "independence_null_iid_units": null_distribution(t, rng_null),
            "CMI_contribution_of_strata_lt20": float((sizes_z[small] * iz[small]).sum() / total),
            "miller_madow_bias_from_strata_lt20": occupied_df(t[small]) / (2 * total * np.log(2)),
            "CMI_strata_ge20_only": information(t[~small]),
            "occupied_cells_with_count_lt5": int(((t > 0) & (t < 5)).sum()),
            "observations_in_cells_with_count_lt5": int(t[(t > 0) & (t < 5)].sum())}

    share = lambda t: t.sum((1, 2)) / t.sum()
    company_share = share(original[2])
    require(np.allclose(company_share, share(original[1]), rtol=0, atol=1e-12), "Company strata differ")
    host_rows = [np.ones(len(v)), None, 1 / sizes[comp], None]
    weighting = {
        "companies_in_every_population": int(n), "strata": nz,
        "stratum_share_total_variation_hosts_vs_companies": float(np.abs(share(original[0]) - company_share).sum() / 2),
        "largest_company_host_share": float(sizes.max() / sizes.sum()),
        "top_1_percent_companies_host_share": float(np.sort(sizes)[-n // 100:].sum() / sizes.sum()),
        "share_V_1": {}, "mean_E": {},
        "hosts_CMI_at_company_stratum_shares": float(company_share @ stratum_information(original[0]))}
    for i, name in enumerate(TABLES):
        weighting["share_V_1"][name] = float(original[i][:, 1].sum() / original[i].sum())
        if host_rows[i] is not None:
            weighting["mean_E"][name] = float(np.average(e, weights=host_rows[i]))
    weighting["mean_E"]["selected"] = float(e[selected].mean())
    weighting["mean_E"]["selected_host_count_weight"] = float(np.average(e[selected], weights=sizes))

    write("diagnostics.json", {
        "units": "bits", "replicates": REPLICATES, "seed": SEED, "jackknife_groups": GROUPS,
        "null_replicates": NULL_REPLICATES, "published_points_and_percentile_CIs_reproduced": True,
        "note": "Alternative intervals are exploratory, added after seeing the results; "
                "the preregistered percentile intervals stand beside them.",
        "estimates": summary, "bias_and_sparsity": bias_and_sparsity, "weighting": weighting})


if __name__ == "__main__":
    main()
