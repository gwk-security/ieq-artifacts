"""Reconstruct the full eligible host population with one read-only SQL_PARTE."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.csv as pc

from inputs import (CACHE, HOSTS, MATRIX, NPZ, PRIVATE, ROOT, positions, producer,
                    registry, require, rows, sha)


def extract(path):
    prod, _, art = producer()
    pos = positions(art["sinais"])
    lo, hi, n, distinct_ref = map(int, rows("SELECT min(company_ref), max(company_ref), count(*), "
                                          "count(DISTINCT company_ref) FROM registry.signal_values "
                                          "WHERE set_id=1")[0])
    require((lo, hi, n, distinct_ref) == (1, 284188, 3061897, 284188), "Unexpected population")
    sql = prod.SQL_PARTE.format(
        tls=",".join(f"'{key}'" for key in prod.TLS_KEYS), lo=lo, hi=hi, sid=1,
        valores=",".join(f's."values"[{p}]' for p in pos),
        lidos=",".join(f"s.read[{p}]" for p in pos))
    with path.open("xb") as stream:
        registry(sql, stream)
    print("Completed full SQL_PARTE export", flush=True)


def read_batches(path, nsignals):
    types = {"ref": pa.int64(), "raiz": pa.int8(), "host": pa.string(),
             **{key: pa.string() for key in ["tls_max", "st_tls_max", "kex_group", "kex_client", "st_kex", "precheck"]},
             "falha_tls": pa.bool_(), "tem_tls": pa.bool_(),
             **{f"x{i}": pa.float64() for i in range(nsignals)},
             **{f"o{i}": pa.bool_() for i in range(nsignals)}}
    return pc.open_csv(
        path, read_options=pc.ReadOptions(column_names=list(types), block_size=8 << 20),
        parse_options=pc.ParseOptions(delimiter="\x02", quote_char="\x01"),
        convert_options=pc.ConvertOptions(column_types=types, true_values=["t"], false_values=["f"],
                                          null_values=[""], strings_can_be_null=True))


def reconstruct(path):
    prod, core, model = producer()
    import kex_estado
    from materializacao_registry import ERRO_MODULO

    p0 = float(core.carregar_v_producao()["p0"])
    signals = model["sinais"]
    k = len(signals)
    cohorts = json.loads((ROOT.parent / "resultados/exploratorio/impacto_regra.json").read_text())
    n = cohorts["hosts"]["hosts_com_kex"]
    columns = {key: np.empty(n, dtype=dtype) for key, dtype in
               [("ref", np.int64), ("raiz", bool), ("host", object), ("V", float), ("E_m3", float)]}
    count = {key: 0 for key in cohorts["hosts"]}
    for batch in read_batches(path, k):
        ref = batch["ref"].to_numpy()
        apex = batch["raiz"].to_numpy() == 1
        x = np.column_stack([batch[f"x{j}"].to_numpy(False) for j in range(k)])
        o = np.column_stack([batch[f"o{j}"].to_numpy(False) for j in range(k)]) & np.isfinite(x)
        candidate = apex | o.any(1)
        count["hosts_registry"] += len(batch)
        count["hosts_candidatos"] += int(candidate.sum())
        v = np.full(len(batch), np.nan)
        fields = {key: batch[key].to_pylist() for key in
                  ("tls_max", "st_tls_max", "kex_group", "kex_client", "st_kex", "precheck", "falha_tls", "tem_tls")}
        for j in np.flatnonzero(candidate):
            args = {"versao_maxima": fields["tls_max"][j], "tls_erro": ERRO_MODULO if fields["falha_tls"][j] else None,
                    "kex_negociado": fields["kex_group"][j], "openssl_cliente": fields["kex_client"][j],
                    "tem_tls": bool(fields["tem_tls"][j]), "precheck_443": fields["precheck"][j],
                    "tls_pendente": fields["st_tls_max"][j] == "not_run",
                    "pqc_pendente": fields["st_kex"][j] == "not_run"}
            state = kex_estado.estado_kex_campos(**args)
            if state is None:
                pending = kex_estado.modulo_kex_pendente_campos(args)
                count["hosts_modulo_kex_pendente" if pending else "hosts_kex_nao_lido"] += 1
            else:
                v[j] = kex_estado.v_do_estado(state, p0)
        use = candidate & np.isfinite(v)
        start = count["hosts_com_kex"]
        count["hosts_com_kex"] += int(use.sum())
        count["hosts_V_035"] += int((v[use] < 0.5).sum())
        loc = slice(start, count["hosts_com_kex"])
        columns["ref"][loc] = ref[use]
        columns["raiz"][loc] = apex[use]
        columns["host"][loc] = batch["host"].to_numpy(False)[use]
        columns["V"][loc] = v[use]
        columns["E_m3"][loc] = prod.e_artefato_vetor(x[use], o[use], signals, model)
    require(count == cohorts["hosts"], f"Unexpected eligibility counts: {count}")
    ids, comp = np.unique(columns["ref"], return_inverse=True)
    with np.load(NPZ, allow_pickle=True) as reference:
        require(np.array_equal(ids, reference["ref"]), "Company coverage mismatch")
        columns["isic"] = reference["isic"][comp]
        columns["sector"] = reference["setor"][comp]
    require(tuple(map(int, rows("SELECT count(*),count(DISTINCT company_ref),count(DISTINCT legacy_slug) "
                                "FROM registry.legacy_company_map")[0])) == (284188, 284188, 284188),
            "Ambiguous registry linkage")
    missing, = rows("SELECT count(*) FROM registry.signal_values s LEFT JOIN registry.legacy_company_map m "
                    "USING (company_ref) WHERE s.set_id=1 AND m.company_ref IS NULL")
    require(missing == ["0"], "Missing company reference")
    if HOSTS.exists():
        with np.load(HOSTS, allow_pickle=True) as h:
            index = {(int(r), host): i for i, (r, host) in enumerate(zip(h["ref"], h["host"]))}
            require(len(index) == n, "Duplicate or missing eligible hosts")
            order = np.fromiter((index.pop((int(r), host), -1) for r, host in
                                 zip(columns["ref"], columns["host"])), dtype=np.int64)
            require(not index and np.all(order >= 0), "Eligible host coverage differs")
            for key in columns:
                require(np.array_equal(h[key][order], columns[key]), f"Recovered host mismatch: {key}")
        print(f"Verified all {n} recovered host pairs, including V, E, role and strata.")
    else:
        with HOSTS.open("xb") as stream:
            np.savez_compressed(stream, **columns)
    evidence = {"signal_value_set": 1, "registry_companies": 284188, "unique_legacy_links": 284188,
                "missing_registry_links": 0, "scored_companies": int(len(ids)), "p0": p0, "counts": count,
                "M3_signals": k, "auxiliary_KEX_signals": 1, "eligible_host_sha256": sha(HOSTS)}
    (CACHE / "replay.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", action="store_true", help="Export SQL_PARTE once to private storage")
    parser.add_argument("--reconstruct", action="store_true", help="Reconstruct and check all host scores")
    args = parser.parse_args()
    if not (args.extract or args.reconstruct):
        parser.error("Choose --extract and/or --reconstruct")
    os.umask(0o077)
    CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = PRIVATE / "observations-e01.csv"
    if args.extract:
        extract(path)
    if args.reconstruct:
        reconstruct(path)
