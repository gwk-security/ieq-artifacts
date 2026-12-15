#!/usr/bin/env python3
"""Rebuild aggregate ISIC lineage check; never writes row-level data or prints identities."""
from __future__ import annotations

import hashlib
import json
import argparse
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np

NPZ = Path("<local-path>")
MAP = Path("<local-path>")
EXPECTED_NPZ_SHA256 = "0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20"

# These reproduce SQL_REFS and SQL_EMPRESAS from private engine repository/ml/ML_postgres.py@private source revision.
SQL_REFS = """SET default_transaction_read_only = on;
SELECT json_build_array(q.gwk_id, q.company_ref, q.legacy_slug)::text
FROM (
    SELECT o.gwk_id, m.company_ref, m.legacy_slug
      FROM registry.observed_companies o JOIN registry.legacy_company_map m USING (company_ref)
     WHERE o.gwk_id IS NOT NULL
) q;
"""

SQL_EMPRESAS = """SET default_transaction_read_only = on;
WITH vivos AS (
    SELECT s.gwk_id, s.attribute, s.value, s.id
      FROM public.statements s
     WHERE s.attribute IN ('size', 'isic') AND s.value IS NOT NULL
       AND NOT EXISTS (SELECT FROM public.statements c WHERE c.corrects_statement_id = s.id)
), por_empresa AS (
    SELECT gwk_id,
           (array_agg(value ORDER BY id DESC) FILTER (WHERE attribute = 'size'))[1] AS porte,
           string_agg(value, '|' ORDER BY id) FILTER (WHERE attribute = 'isic') AS isic
      FROM vivos GROUP BY gwk_id
)
SELECT json_build_array(o.gwk_id, coalesce(p.porte, ''), coalesce(p.isic, ''))::text
  FROM (SELECT DISTINCT gwk_id FROM registry.observed_companies WHERE gwk_id IS NOT NULL) o
  LEFT JOIN por_empresa p USING (gwk_id)
 ORDER BY o.gwk_id;
"""


def psql(sql: str) -> list[list[object]]:
    # Credentials stay inside the container's existing environment and are never emitted.
    p = subprocess.run(
        ["docker", "exec", "-i", "registry-db-container", "sh", "-c",
         'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At'],
        input=sql.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    )
    lines = p.stdout.decode("utf-8").splitlines()
    # SET emits a command tag; the data query emits one JSON value per line.
    return [json.loads(line) for line in lines if line.startswith("[")]


def codes(value: object) -> tuple[str, ...]:
    if value is None:
        return ()
    return tuple(sorted(set(part.strip() for part in str(value).split("|") if part.strip())))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    npz_hash = hashlib.sha256(NPZ.read_bytes()).hexdigest()
    if npz_hash != EXPECTED_NPZ_SHA256:
        raise SystemExit("NPZ SHA-256 differs from the frozen value")
    z = np.load(NPZ, allow_pickle=True)
    refs = z["ref"]
    npz_isic = z["isic"]
    if len(refs) != 248_317 or len(npz_isic) != len(refs):
        raise SystemExit("Unexpected NPZ population shape")

    # Check the restricted local map's row count and bijection without retaining or emitting slugs.
    map_rows = 0
    map_refs: set[int] = set()
    map_slugs: set[str] = set()
    with MAP.open(encoding="utf-8") as stream:
        for line in stream:
            fields = line.rstrip("\n").split("\t")
            if len(fields) != 2:  # header
                continue
            slug, ref = fields
            map_rows += 1
            map_slugs.add(slug)
            map_refs.add(int(ref))

    ref_rows = psql(SQL_REFS)
    gid_by_ref: dict[int, str] = {}
    ref_row_counts = Counter()
    for gid, ref, _slug in ref_rows:
        ref = int(ref)
        ref_row_counts[ref] += 1
        gid_by_ref[ref] = str(gid)
    isic_rows = psql(SQL_EMPRESAS)
    isic_by_gid = {str(gid): str(isic or "") for gid, _size, isic in isic_rows}

    npz_strata = Counter()
    recon_strata = Counter()
    causes = Counter({
        "aceito": 0,
        "sem_ligacao_company_ref_gwk_id": 0,
        "sem_isic_reconstruido": 0,
        "npz_vazio_reconstrucao_preenchida": 0,
        "conjunto_isic_divergente": 0,
    })
    exact = 0
    set_equal = 0
    both_present = 0
    npz_populated = 0
    recon_populated = 0
    for ref_raw, original in zip(refs, npz_isic):
        ref = int(ref_raw)
        original = "" if original is None else str(original)
        original_codes = codes(original)
        gid = gid_by_ref.get(ref)
        reproduced = isic_by_gid.get(gid, "") if gid is not None else ""
        reproduced_codes = codes(reproduced)

        npz_strata[{0: "vazio", 1: "unico", 2: "multiplo"}[min(len(original_codes), 2)]] += 1
        recon_strata[{0: "vazio", 1: "unico", 2: "multiplo"}[min(len(reproduced_codes), 2)]] += 1
        npz_populated += bool(original_codes)
        recon_populated += bool(reproduced_codes)
        exact += original == reproduced
        same = original_codes == reproduced_codes
        set_equal += same
        both_present += bool(original_codes and reproduced_codes)
        if same:
            causes["aceito"] += 1
        elif gid is None:
            causes["sem_ligacao_company_ref_gwk_id"] += 1
        elif not reproduced_codes:
            causes["sem_isic_reconstruido"] += 1
        elif not original_codes:
            causes["npz_vazio_reconstrucao_preenchida"] += 1
        else:
            causes["conjunto_isic_divergente"] += 1

    result = {
        "npz_sha256": npz_hash,
        "populacao_npz": len(refs),
        "mapa_restrito": {
            "linhas": map_rows, "refs_distintas": len(map_refs), "slugs_distintos": len(map_slugs),
            "cobertura_refs_npz": sum(int(r) in map_refs for r in refs),
        },
        "sql_refs": {"linhas": len(ref_rows), "refs_distintas": len(gid_by_ref),
                     "refs_com_multiplas_linhas": sum(v > 1 for v in ref_row_counts.values())},
        "sql_empresas": {"linhas": len(isic_rows), "gids_distintos": len(isic_by_gid)},
        "estratos_npz": dict(sorted(npz_strata.items())),
        "estratos_reconstrucao": dict(sorted(recon_strata.items())),
        "isic_npz_nao_vazio": int(npz_populated),
        "isic_reconstruido_nao_vazio": int(recon_populated),
        "igualdade_textual_exata_linhas": int(exact),
        "coincidencia_conjuntos_linhas": int(set_equal),
        "coincidencia_conjuntos_taxa": set_equal / len(refs),
        "aceite_100_porcento": set_equal == len(refs),
        "ambos_isic_nao_vazios": int(both_present),
        "divergencias_por_causa": dict(sorted(causes.items())),
    }
    rendered = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if args.saida:
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        args.saida.write_text(rendered, encoding="utf-8")
        args.saida.chmod(0o600)
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
