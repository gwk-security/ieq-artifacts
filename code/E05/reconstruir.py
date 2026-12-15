#!/usr/bin/env python3
"""E05: the 21 M3 signals of every company as recorded at a cutoff, from the registry (read only).

  reconstruir.py portao            gate: current state of a random company sample vs registry.signal_values
  reconstruir.py 2026-08-31 ...    state at each cutoff (23:59:59 UTC) -> restricted npz, one per cutoff

Science code is the private engine repository one, unchanged (ML_postgres / materializacao_registry / core IEQ, cuDF); only the
row selection of ml/sql/registry_hosts.sql is made "as of" the cutoff. Per-company outputs stay outside git.
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
PANEL = Path("<local-path>")
sys.path[:0] = [str(PANEL), str(PANEL / "ml")]
import ML_postgres as MP  # noqa: E402

MR = MP.MR
OUT = Path("<local-path>")
M3 = json.loads((Path(__file__).resolve().parents[2] / "s2_fechamento/dados/M3_congelado.json").read_text())
OPTS = MR.opcoes_conexao(None)
BATCH = 2000


def query(sql):
    return MP._linhas(MR.copiar(sql, OPTS, timeout=600))


def hosts_sql(cut):
    """registry_hosts.sql restricted to what was recorded at ``cut`` (None: current state, unchanged)."""
    sql = MR.SQL_HOSTS.read_text(encoding="utf-8")
    if cut is None:
        return sql
    c = f"timestamptz '{cut} 23:59:59+00'"
    read_at = f"(CASE WHEN o.last_confirmed_at <= {c} THEN o.last_confirmed_at ELSE o.observed_at END)"
    swaps = [
        ("(o.last_confirmed_at AT TIME ZONE", f"({read_at} AT TIME ZONE", 1),
        ("- o.last_confirmed_at))", f"- {read_at}))", 1),
        ("WHERE o.superseded_at IS NULL {filtro_obs}",
         f"WHERE o.observed_at <= {c} AND (o.superseded_at IS NULL OR o.superseded_at > {c}) {{filtro_obs}}", 1),
        ("WHERE t.retired_at IS NULL {filtro_alvo}",
         f"WHERE (t.retired_at IS NULL OR t.retired_at > {c}) AND t.first_seen_at <= {c} {{filtro_alvo}}", 1),
    ]
    for old, new, n in swaps:
        if sql.count(old) != n:
            raise RuntimeError(f"registry_hosts.sql changed: {old!r} found {sql.count(old)} times")
        sql = sql.replace(old, new)
    return sql


def compute(refs, sql, isic, reference_date):
    """Yield (company_ref array per host, X, O) per batch, host signals in the M3 column order."""
    import cudf
    import pyarrow as pa
    from setor_comparacao import grupo

    MR._iniciar_worker({"referencia_expiracao": reference_date})
    W, core = MR._W, MR._W["core_ieq"]
    names = list(W["signals_ve"])
    cols = [names.index(n) for n in M3["sinais"]]
    for i in range(0, len(refs), BATCH):
        lst = ",".join(map(str, refs[i:i + BATCH]))
        tab = MR.tabela_hosts(MR.copiar(sql.format(filtro_obs=f"AND o.company_ref = ANY('{{{lst}}}'::bigint[])",
                                                   filtro_alvo=f"AND t.company_ref = ANY('{{{lst}}}'::bigint[])"),
                                        OPTS, timeout=600))
        if tab is None:
            continue
        table = tab[0]
        gids = [str(g) for g in table.column("gwk_id").to_pylist()]
        ref = np.array(table.column("company_ref").to_pylist(), dtype=np.int64)
        hosts = table.column("host").to_pylist()
        sectors = np.array([(grupo(isic.get(g, ""))["setor"] or "default") for g in gids], dtype=object)
        n = len(gids)
        X = np.zeros((n, len(names)), np.float32)
        O = np.zeros((n, len(names)), bool)
        layer = table.select(["camada_publica"])
        for sector in sorted(set(sectors)):
            idx = np.flatnonzero(sectors == sector)
            df = cudf.DataFrame.from_arrow(layer.take(pa.array(idx)))
            det = {}
            # v_kex only feeds V, which M3 does not use
            core.montar_v_e_batch_v2(df, W["signals_ve"], sector, capturar_detalhe=det,
                                     v_kex=[None] * len(idx), calibracao_e=W["calibracao_e"])
            for k, name in enumerate(names):
                X[idx, k] = det[name]["risco"].astype("float64").to_numpy()
                O[idx, k] = det[name]["observado"].fillna(False).astype("bool").to_numpy()
            del df, det
        X, O = X[:, cols], O[:, cols]
        yield ref, hosts, np.where(O & np.isfinite(X), X, 0.0).astype(np.float32), O & np.isfinite(X)
        print(f"  {min(i + BATCH, len(refs))}/{len(refs)}", flush=True)


def gate(isic, n=3000, seed=20261212):
    """Current-state reconstruction vs the value set the frozen base was read from."""
    set_id, ids = query("SELECT set_id, signal_ids FROM registry.signal_value_sets WHERE completed_at IS NOT NULL "
                        "ORDER BY set_id DESC LIMIT 1")[0]
    ids = ids.strip("{}").split(",")
    defs = dict(query("SELECT internal_name, signal_id FROM registry.signal_definitions"))
    pos = [ids.index(defs[s]) + 1 for s in M3["sinais"]]
    refs = sorted(int(r) for _, r, _ in query(MP.SQL_REFS))
    sample = sorted(np.random.default_rng(seed).choice(refs, n, replace=False).tolist())
    stored = {}
    v = ", ".join(f'"values"[{p}]' for p in pos)
    r = ", ".join(f"read[{p}]" for p in pos)
    for row in query(f"SELECT company_ref, host, {v}, {r} FROM registry.signal_values WHERE set_id={set_id} AND "
                     f"company_ref = ANY('{{{','.join(map(str, sample))}}}'::bigint[])"):
        x = np.array(row[2:23], float)
        o = np.array([q == "t" for q in row[23:44]]) & np.isfinite(x)
        stored[(int(row[0]), row[1])] = (np.where(o, x, 0.0), o)
    total = same_mask = same_value = matched = 0
    diff = np.zeros(21, int)
    for ref, hosts, X, O in compute(sample, hosts_sql(None), isic, "2026-12-09"):
        for j, key in enumerate(zip(ref.tolist(), hosts)):
            total += 1
            if key not in stored:
                continue
            matched += 1
            x, o = stored[key]
            bad = (o != O[j]) | (np.abs(x - X[j]) > 1e-5)
            diff += bad
            same_mask += bool((o == O[j]).all())
            same_value += not bad.any()
    return {"companies": n, "hosts_rebuilt": total, "hosts_stored": len(stored), "hosts_matched": matched,
            "hosts_identical_read_mask": same_mask, "hosts_identical_values_and_mask": same_value,
            "cells_differing_by_signal": {s: int(d) for s, d in zip(M3["sinais"], diff) if d}}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    os.chmod(OUT, 0o700)
    os.umask(0o077)
    sha = lambda p: hashlib.sha256((PANEL / p).read_bytes()).hexdigest()
    got = query("SELECT catalog_sha256, code_sha256 FROM registry.signal_value_sets ORDER BY set_id DESC LIMIT 1")[0]
    if got != [sha("scan/signals_v2_calibrado.yaml"), sha("<private-source-path>")] and \
            tuple(got) != (sha("scan/signals_v2_calibrado.yaml"), sha("<private-source-path>")):
        raise RuntimeError("catalogue or IEQ.py differ from the frozen value set")
    isic = {g: x for g, _, x in query(MP.SQL_EMPRESAS)}
    out = Path(__file__).parent / "saidas"
    for arg in sys.argv[1:]:
        t0 = time.time()
        if arg == "portao":
            res = gate(isic)
            (out / "portao_reconstrucao.json").write_text(json.dumps(res, indent=1) + "\n")
            print(json.dumps(res, indent=1))
            continue
        c = f"timestamptz '{arg} 23:59:59+00'"
        refs = sorted(int(x[0]) for x in query(
            f"SELECT DISTINCT company_ref FROM registry.observations WHERE observed_at <= {c}"))
        print(arg, len(refs), "companies with any row", flush=True)
        R, Xs, Os = [], [], []
        for ref, _, X, O in compute(refs, hosts_sql(arg), isic, arg):
            R.append(ref)
            Xs.append(X)
            Os.append(O)
        np.savez(OUT / f"corte_{arg}.npz", ref=np.concatenate(R), X=np.vstack(Xs), O=np.vstack(Os))
        print(arg, "hosts", sum(map(len, R)), "seconds", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
