#!/usr/bin/env python3
"""E12-C source dependence, M3 sample overlap and descriptive coverage only."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

DIGESTS = {
    "scores": "0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20",
    "e02": "478ead09a73229c1649021464483fc16230836ea53ec7ce9dfd158e619f57dbb",
    "base": "5f95b7f791e022dcc1b738decf1c3b3f1a86ecb34ab246050b2e44b303c3a748",
    "confirmation": "91d15c32a7d5b5f9109c8a72cb8e3c0a91f62c4e51f50674b564171cd3cb806a",
    "registry": "3fd2a560c3260427a8219848b7e892be32c2ac5f4ae3fdd805f86b2b63d8bcac",
}
PRIMARY = {"ransomlook", "ransomwatch", "hibp"}
STATES = {"ca_ag", "de_ag", "tx_ag", "vt_ag", "wa_ag"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_inputs():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in DIGESTS:
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    for name, expected in DIGESTS.items():
        with getattr(args, name).open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == expected,
                    "Snapshot mismatch for " + name)
    return args


def read_registry(args):
    earlier = {}
    for row in args.e02.read_text().splitlines():
        if row == "SET":
            continue
        key, *rest = row.split("|")
        require(int(key) not in earlier, "Repeated E02 reference")
        earlier[int(key)] = rest
    bridge, cases, labels, state_domain = {}, {}, set(), set()
    with args.registry.open() as f:
        for row in f:
            key, gid, label, n, undated, first, last, sources, domain = row.rstrip("\n").split("|")
            ref = int(key)
            require(gid and gid not in bridge, "Invalid registry key")
            bridge[gid] = ref
            if label == "1":
                labels.add(ref)
            if n != "0" or label == "1":
                require(earlier.get(ref) == [label, n, undated, first, last], "E02 linkage disagreement")
                cases[ref] = set(sources.split(","))
                if domain == "1":
                    state_domain.add(ref)
    require(len(set(bridge.values())) == len(bridge) == 284188, "Registry not bijective")
    require(cases.keys() == earlier.keys() and labels <= cases.keys(), "Record sets differ")
    return bridge, cases, labels, state_domain, earlier


def splits(args, bridge, labels):
    with np.load(args.base) as base:
        gid, y, fit = base["gwk_ids"], base["y"], base["fatia"]
    require(set(gid) == bridge.keys() and len(gid) == len(bridge), "M3 population mismatch")
    refs = np.array([bridge[key] for key in gid], dtype=np.int64)
    require(set(refs[y]) == labels, "Historical and registry labels differ")
    idx = np.load(args.confirmation)
    require(len(idx) == len(set(idx)) == 50000 and 0 <= min(idx) <= max(idx) < len(gid),
            "Invalid confirmatory indices")
    confirm = np.zeros_like(fit)
    confirm[idx] = True
    require(not (fit & confirm).any(), "M3 partitions overlap")
    groups = {"fit": fit, "development": ~(fit | confirm), "confirmation": confirm}
    require([(int(m.sum()), int(y[m].sum())) for m in groups.values()]
            == [(19000, 187), (215188, 2922), (50000, 677)], "M3 partition mismatch")
    return {name: set(refs[m]) for name, m in groups.items()}


def coverage(frame, selected, sectors, records):
    # Each observed sector contributes the expectation under simple random
    # sampling without replacement at its actual allocation, including ties.
    k = len(selected)
    n = len(frame)
    out = {}
    weights = [(group, len(group & selected) / len(group)) for group in sectors.values()]
    for name, records_in_group in records.items():
        cases = frame & records_in_group
        observed = len(cases & selected)
        stratified = sum(len(group & cases) * prob for group, prob in weights)
        out[name] = {
            "recorded_companies": len(cases),
            "observed_in_band": observed,
            "observed_fraction": round(observed / len(cases), 8) if cases else None,
            "expected_uniform": round(k * len(cases) / n, 6),
            "expected_conditional_on_sector_counts": round(stratified, 6),
        }
    return {"eligible": n, "in_band": k, "fraction": round(k / n, 8),
            "strata": len(sectors), "groups": out}


def main():
    args = load_inputs()
    bridge, cases, labels, state_domain, earlier = read_registry(args)
    groups = splits(args, bridge, labels)
    with np.load(args.scores, allow_pickle=True) as z:  # pinned object arrays
        refs, score = z["ref"], z["max_ieq__m3__IEQ"]
        isic, sector = z["isic"], z["setor"]
    scored = set(refs)
    require(len(scored) == len(refs) == 248317 and scored <= set(bridge.values()),
            "Scored frame mismatch")
    require(np.isfinite(score).all() and 0 <= score.min() <= score.max() <= 100, "IEQ scale")
    eligible = {r for r, codes in zip(refs, isic) if codes}
    require(len(eligible) == 236666, "ISIC coverage mismatch")
    selected = set(refs[score >= 80]) & eligible
    sectors = {s: set(refs[sector == s]) & eligible for s in sorted(set(sector))}
    sectors = {s: g for s, g in sectors.items() if g}
    require(sum(map(len, sectors.values())) == len(eligible), "Sector counts mismatch")

    by_source = {s: {r for r, src in cases.items() if s in src}
                 for s in sorted(PRIMARY | STATES | {"noticia"})}
    public = set(cases)
    require(set.union(*by_source.values()) == public, "Unknown source")
    primary = set.union(*(by_source[s] for s in PRIMARY))
    state = set.union(*(by_source[s] for s in STATES))
    require(labels <= primary and state_domain <= state, "Invalid source membership")
    other_only = public - primary
    measures = {"public": public, "reach": labels, "public_outside_reach": public - labels,
                "same_source_family_outside_reach": primary - labels,
                "other_sources_only": other_only,
                "state_notice_no_primary": state - primary,
                "state_title_domain_no_primary": state_domain - primary}
    frames = {"registry": set(bridge.values()), "scored": scored,
              "outside_scores": set(bridge.values()) - scored,
              "scored_without_isic": scored - eligible, "scored_with_isic": eligible}
    for name, group in groups.items():
        frames[name] = group
        frames[name + "_scored"] = group & scored
        frames[name + "_scored_with_isic"] = group & eligible

    def summarize(frame):
        return {"companies": len(frame), **{k: len(frame & v) for k, v in measures.items()}}

    output = {
        "sha256": DIGESTS, "numpy": np.__version__,
        "registry_public_rows": sum(int(v[1]) for v in earlier.values()),
        "e02_disagreements": 0, "m3_label_disagreements": 0,
        "scored_undated_e02_rows": sum(int(earlier[r][2]) for r in public & scored),
        "scored_first_record": min(earlier[r][3] for r in public & scored if earlier[r][3]),
        "scored_last_record": max(earlier[r][4] for r in public & scored if earlier[r][4]),
        "frames": {k: summarize(v) for k, v in frames.items()},
        "sources_nonexclusive": {k: {"registry": len(v), "scored": len(v & scored),
                                      "scored_reach": len(v & scored & labels),
                                      "scored_with_isic": len(v & eligible)}
                                  for k, v in by_source.items()},
        "upper_band_80": coverage(eligible, selected, sectors, measures),
    }
    print(json.dumps(output, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
