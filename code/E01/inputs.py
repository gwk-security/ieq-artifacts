"""E01 inputs. All individual records stay outside the repository."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = Path(os.environ.get("E01_PRIVATE", "<local-path>"))
CACHE = PRIVATE / "produtor"
PANEL = Path(os.environ.get("E01_PANEL", PRIVATE / "panel-seele")).resolve()
NPZ = Path(os.environ.get("E01_NPZ", "<local-path>"))
PANEL_SHA = "private source revision"
NPZ_SHA = "0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20"
PRODUCER_SHA = "84ce0fdf7d56837b40f6adc5fd0cd07ad9e1ac841785a52253f0a606135cb4d9"
MODEL_SHA = "f7c3bb900e319a99a87301d4ea1ca62e487b87349596704870722b7d6680936d"
MODEL = PANEL / "ml/pesos/e_m3_2026s2.json"
HOSTS = CACHE / "_hosts_elegiveis.npz"
SELECTED = CACHE / "_vencedores_m3.npz"
MATRIX = CACHE / "E01_XO.npz"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def producer():
    require(sha(NPZ) == NPZ_SHA, "Frozen NPZ hash mismatch")
    require(sha(PANEL / "ml/impacto_regra_empresa.py") == PRODUCER_SHA, "Producer hash mismatch")
    require(sha(MODEL) == MODEL_SHA, "M3 hash mismatch")
    git = ["git", "-C", str(PANEL)]
    require(subprocess.check_output(git + ["rev-parse", "HEAD"]).decode().strip() == PANEL_SHA,
            "Wrong panel revision")
    subprocess.run(git + ["diff", "--quiet", "HEAD", "--"], check=True)
    sys.path.insert(0, str(PANEL / "ml"))
    import impacto_regra_empresa as prod
    core = prod._core()
    return prod, core, core.carregar_e_artefato(MODEL)


def registry(sql, output=None):
    """One local, read-only COPY. Never retrieve or print database credentials."""
    command = ["docker", "exec", "-i", "registry-db-container", "sh", "-c",
               'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -XqAt -v ON_ERROR_STOP=1']
    payload = ("SET default_transaction_read_only = on;\n"
               "SET work_mem = '128MB'; SET max_parallel_workers_per_gather = 0; SET enable_nestloop = off;\n"
               "COPY (" + sql + ") TO STDOUT (FORMAT csv, DELIMITER E'\\x02', QUOTE E'\\x01');\n")
    return subprocess.run(command, input=payload.encode(), stdout=output or subprocess.PIPE,
                          check=True).stdout


def rows(sql):
    return [row.split("\x02") for row in registry(sql).decode().splitlines()]


def positions(names):
    current, = rows("SELECT set_id, signal_ids FROM registry.signal_value_sets "
                    "WHERE completed_at IS NOT NULL ORDER BY set_id DESC LIMIT 1")
    sid, ids = current[0], current[1].strip("{}").split(",")
    definitions = dict(rows("SELECT internal_name, signal_id FROM registry.signal_definitions"))
    require(sid == "1" and len(set(ids)) == len(ids) == 22 and len(set(names)) == len(names) == 21,
            "Unexpected signal value set")
    pos = [ids.index(definitions[name]) + 1 for name in names]
    require(set(ids) - {definitions[name] for name in names} == {definitions["pqc_hybrid_kex_ausente"]},
            "Unexpected auxiliary signal")
    return pos


def signal_matrix():
    """Align 21 signal values and observation masks by exact (company_ref, host)."""
    import tempfile
    import pyarrow as pa
    import pyarrow.csv as pc

    os.umask(0o077)
    prod, _, model = producer()
    names = model["sinais"]
    pos = positions(names)
    with np.load(HOSTS, allow_pickle=True) as h:
        ref, host, apex, e = (h[k] for k in ("ref", "host", "raiz", "E_m3"))
    n = len(ref)
    index = {(int(r), name): i for i, (r, name) in enumerate(zip(ref, host))}
    require(len(index) == n == 1_502_930, "Duplicate or missing eligible company-host pairs")
    query = "SELECT company_ref, host, (role = 'apex'), " + ", ".join(
        [f'"values"[{p}]' for p in pos] + [f"read[{p}]" for p in pos]
    ) + " FROM registry.signal_values WHERE set_id = 1"
    kinds = {"ref": pa.int64(), "host": pa.string(), "apex": pa.bool_(),
             **{"x" + str(i): pa.float64() for i in range(len(names))},
             **{"o" + str(i): pa.bool_() for i in range(len(names))}}
    x = np.empty((n, len(names)), dtype=np.float64)
    observed = np.empty_like(x, dtype=bool)
    count = 0
    with tempfile.TemporaryFile(dir=CACHE) as stream:
        registry(query, stream)
        stream.seek(0)
        batches = pc.open_csv(
            stream, read_options=pc.ReadOptions(column_names=list(kinds), block_size=8 << 20),
            parse_options=pc.ParseOptions(delimiter="\x02", quote_char="\x01"),
            convert_options=pc.ConvertOptions(column_types=kinds, true_values=["t"], false_values=["f"],
                                              null_values=[""], strings_can_be_null=True))
        for batch in batches:
            count += len(batch)
            rows_in_batch = zip(batch["ref"].to_pylist(), batch["host"].to_pylist())
            dest = np.fromiter((index.pop(key, -1) for key in rows_in_batch), dtype=np.int64)
            use = dest >= 0
            idx = dest[use]
            require(np.array_equal(batch["apex"].to_numpy(False)[use], apex[idx]), "Apex disagreement")
            for j in range(len(names)):
                x[idx, j] = batch[f"x{j}"].to_numpy(False)[use]
                observed[idx, j] = batch[f"o{j}"].to_numpy(False)[use]
    require(not index and count == 3_061_897, "Incomplete signal lookup")
    observed &= np.isfinite(x)
    require(np.all(apex | observed.any(1)), "Ineligible candidate")
    reproduced = prod.e_artefato_vetor(x, observed, names, model)
    require(np.array_equal(e, reproduced), "Per-host M3 mismatch")
    with MATRIX.open("wb") as out:
        np.savez(out, X=x, O=observed, names=np.array(names), host_sha256=sha(HOSTS))
    print(f"Signal rows: {count}. Exact eligible links and M3 matches: {n}. SHA-256: {sha(MATRIX)}")


if __name__ == "__main__":
    signal_matrix()
