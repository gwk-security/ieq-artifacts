#!/usr/bin/env python3
"""Reproduce the E07 company-level descriptive analysis from the local archive.

Input records and company-level rows are restricted to the Oracle derivatives
directory. Only aggregate tables are written beside this script.
Requires Python 3, numpy, and zstandard.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import zstandard

BASE = Path("<local-path>")
DERIVED = Path("<local-path>")
SEED = 20261212
REPS = 10_000
HYBRID = re.compile(r"ML[-_ ]?KEM|KYBER|HYBRID", re.I)
DEC = zstandard.ZstdDecompressor()


def read_jsonl(path: Path):
    with path.open("rb") as fh:
        with DEC.stream_reader(fh) as stream:
            for raw in stream:
                pass


def records(path: Path):
    with path.open("rb") as fh:
        reader = DEC.stream_reader(fh)
        pending = b""
        while True:
            chunk = reader.read(1024 * 1024)
            if not chunk:
                break
            pending += chunk
            lines = pending.split(b"\n")
            pending = lines.pop()
            for line in lines:
                if line.strip():
                    yield json.loads(line)
        if pending.strip():
            yield json.loads(pending)


def hybrid_group(value):
    if isinstance(value, str):
        return bool(HYBRID.search(value))
    if isinstance(value, list):
        return any(hybrid_group(x) for x in value)
    return False


def observed_state(obj, key, kind):
    layer = obj.get("camada_publica")
    if not isinstance(layer, dict):
        return "ausente"
    pqc = layer.get("pqc_readiness")
    if not isinstance(pqc, dict):
        return "ausente"
    value = pqc.get(key, "__missing__")
    if value == "__missing__":
        return "ausente"
    if value is None:
        return "nulo"
    if kind == "bool":
        return "booleano" if isinstance(value, bool) else "malformado"
    if kind == "group":
        return "grupo" if (isinstance(value, str) and value.strip()) or (isinstance(value, list) and value) else "sem_grupo"
    if kind == "list":
        return "lista" if isinstance(value, list) else "malformado"
    return "presente"


def percentile_ci(success, n, rng):
    if n == 0:
        return None, None
    # A Bernoulli bootstrap for a binary mean is exactly Binomial(n, p_hat).
    draws = rng.binomial(n, success / n, size=REPS) / n
    return float(np.quantile(draws, 0.025, method="linear")), float(np.quantile(draws, 0.975, method="linear"))


def write_csv(path, rows, columns):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    os.chmod(path, 0o644)


def extract(obj, slug):
    layer = obj.get("camada_publica") or {}
    pqc = layer.get("pqc_readiness") if isinstance(layer.get("pqc_readiness"), dict) else {}
    tls = layer.get("tls") if isinstance(layer.get("tls"), dict) else {}
    client = obj.get("cliente") if isinstance(obj.get("cliente"), dict) else {}
    wikidata = client.get("wikidata") if isinstance(client.get("wikidata"), dict) else {}
    meta = obj.get("_meta") if isinstance(obj.get("_meta"), dict) else {}
    infra = layer.get("tecnologias_expostas") if isinstance(layer.get("tecnologias_expostas"), dict) else {}
    cdnwaf = infra.get("cdn_waf_detectados", "__missing__")
    modules = meta.get("_modulos_ok", [])
    pending = meta.get("_modulos_pendentes", [])
    def module_state(name):
        if name in modules: return "sim"
        if name in pending: return "nao"
        return "desconhecido"
    peripheral_path = BASE / slug / (slug + ".periferia.jsonl.zst")
    peripheral_state = "sim" if peripheral_path.exists() else "nao"
    raw_flag = pqc.get("hybrid_kex_suportado", "__missing__")
    raw_group = pqc.get("kex_negociado", "__missing__")
    algs = pqc.get("algoritmos_hibridos_detectados", "__missing__")
    obs = tls.get("kex_observados", "__missing__")
    score = tls.get("kex_score", "__missing__")
    date = (meta.get("_composto_de") or {}).get("pqc_readiness") or meta.get("timestamp_coleta") or meta.get("data_coleta")
    return {
        "slug": slug,
        "timestamp": str(date or ""),
        "date": str(date or "")[:10],
        "setor": str(client.get("setor") or "<ausente>"),
        "localizacao": str(client.get("localizacao") or "<ausente>"),
        "pais": str(wikidata.get("pais") or "<ausente>"),
        "modules": modules if isinstance(modules, list) else [],
        "coverage_tls": module_state("tls"),
        "coverage_pqc": module_state("pqc_readiness"),
        "coverage_peripheral": peripheral_state,
        "coverage3": "/".join([module_state("tls"), module_state("pqc_readiness"), peripheral_state]),
        "cdnwaf": cdnwaf,
        "support": raw_flag if isinstance(raw_flag, bool) else None,
        "support_state": observed_state(obj, "hybrid_kex_suportado", "bool"),
        "group": raw_group if isinstance(raw_group, (str, list)) else None,
        "group_state": observed_state(obj, "kex_negociado", "group"),
        "hybrid": hybrid_group(raw_group) if raw_group != "__missing__" and raw_group is not None else None,
        "algs": algs if isinstance(algs, list) else None,
        "algs_hybrid": any(hybrid_group(x) for x in algs) if isinstance(algs, list) else None,
        "kex_observed": obs if isinstance(obs, list) else None,
        "kex_observed_hybrid": any(hybrid_group(x) for x in obs) if isinstance(obs, list) else None,
        "kex_score": score if isinstance(score, (int, float)) and not isinstance(score, bool) else None,
    }


def run():
    DERIVED.mkdir(parents=True, exist_ok=True)
    os.chmod(DERIVED, 0o700)
    main_files = sorted(p for p in BASE.glob("*/*.jsonl.zst") if not p.name.endswith(".periferia.jsonl.zst"))
    rows = []
    parse_errors = 0
    detail = DERIVED / "empresa_snapshot.tsv"
    with detail.open("w", encoding="utf-8") as out:
        out.write("slug\ttimestamp\tsector\tlocation\tcountry\tsupport\tnegotiated_kex\talgorithms\tkex_observed\tkex_score\tmodules\tcoverage3\tcdn_waf\n")
        for index, path in enumerate(main_files, 1):
            slug = path.parent.name
            try:
                obj = next(records(path))
                row = extract(obj, slug)
            except Exception:
                parse_errors += 1
                continue
            rows.append(row)
            def safe(v):
                return json.dumps(v, ensure_ascii=False, separators=(",", ":")) if v is not None else ""
            out.write("\t".join([slug, row["timestamp"], row["setor"], row["localizacao"], row["pais"], safe(row["support"]), safe(row["group"]), safe(row["algs"]), safe(row["kex_observed"]), safe(row["kex_score"]), safe(row["modules"]), row["coverage3"], safe(row["cdnwaf"])]) + "\n")
            if index % 25000 == 0:
                print(f"lidos {index}/{len(main_files)}", flush=True)
    os.chmod(detail, 0o600)

    rng = np.random.default_rng(SEED)
    def metric_summary(name, values):
        valid = [x for x in values if isinstance(x, (bool, np.bool_))]
        successes, n = sum(bool(x) for x in valid), len(valid)
        lo, hi = percentile_ci(successes, n, rng)
        p = successes / n if n else None
        return {"metrica": name, "sucessos": successes, "n": n, "proporcao": p, "ic95_inf": lo, "ic95_sup": hi,
                "diferenca_p0_065": p - .65 if p is not None else None,
                "p0_065_no_ic": lo <= .65 <= hi if lo is not None else None}

    summaries = [metric_summary("suporte_declarado", [r["support"] for r in rows]),
                 metric_summary("kex_hibrido_negociado", [r["hybrid"] for r in rows]),
                 metric_summary("concordancia_estrita", [bool(r["support"] and r["hybrid"]) if isinstance(r["support"], bool) and isinstance(r["hybrid"], bool) else None for r in rows])]
    write_csv(Path("E07/agregado_principal.csv"), summaries, list(summaries[0]))

    fields = []
    for name, counter in [
        ("estado_hybrid_kex_suportado", Counter(r["support_state"] for r in rows)),
        ("estado_kex_negociado", Counter(r["group_state"] for r in rows)),
        ("valor_kex_negociado", Counter(str(r["group"]) for r in rows if r["group"] is not None)),
        ("kex_observados", Counter(str(r["kex_observed"]) for r in rows if r["kex_observed"] is not None)),
    ]:
        rare = 0
        for value, n in counter.most_common():
            if n < 20:
                rare += n
            else:
                fields.append({"campo": name, "valor": value, "n": n})
        if rare:
            fields.append({"campo": name, "valor": "<20 (supressos)", "n": "<20"})
    write_csv(Path("E07/campos_agregados.csv"), fields, ["campo", "valor", "n"])

    # Compare redundant/cross-layer results field by field. kex_observados is
    # not a substitute for the selected group: TLS 1.3 cipher observations do
    # not encode the key-share group.
    consistency = []
    comparisons = {
        "support_vs_algoritmos_hibridos_detectados": lambda r: (r["support"], r["algs_hybrid"]),
        "support_vs_kex_negociado": lambda r: (r["support"], r["hybrid"]),
        "algoritmos_vs_kex_negociado": lambda r: (r["algs_hybrid"], r["hybrid"]),
        "kex_negociado_vs_tls_kex_observados": lambda r: (r["hybrid"], r["kex_observed_hybrid"]),
    }
    for name, fn in comparisons.items():
        paired = [(a, b) for r in rows for a, b in [fn(r)] if isinstance(a, bool) and isinstance(b, bool)]
        discord = sum(a != b for a, b in paired)
        consistency.append({"comparacao": name, "pareados": len(paired), "concordantes": len(paired)-discord, "divergentes": discord,
                            "pct_divergente": discord/len(paired) if paired else None})
    write_csv(Path("E07/divergencias_campos.csv"), consistency, list(consistency[0]))

    strata_rows = []
    for dimension, categorizer in [
        ("setor", lambda r: r["setor"]),
        ("localizacao", lambda r: r["localizacao"]),
        ("pais", lambda r: r["pais"]),
        ("cobertura_modulos", lambda r: ",".join(sorted(r["modules"])) if r["modules"] else "<desconhecida>"),
        ("cobertura_tls_pqc_periferia", lambda r: r["coverage3"]),
        ("cdn_waf", lambda r: "desconhecido" if r["cdnwaf"] == "__missing__" else "ausente" if r["cdnwaf"] is None or r["cdnwaf"] == [] else "presente" if isinstance(r["cdnwaf"], list) else "malformado"),
    ]:
        groups = defaultdict(list)
        for r in rows:
            groups[categorizer(r)].append(r)
        for category, members in sorted(groups.items()):
            for metric, key in [("hybrid_kex_suportado", "support"), ("kex_negociado_hibrido", "hybrid")]:
                valid = [m[key] for m in members if isinstance(m[key], bool)]
                n = len(valid)
                success = sum(valid)
                if n < 20:
                    strata_rows.append({"estrato": dimension, "categoria": category, "metrica": metric, "sucessos": "<20", "n": "<20", "proporcao": None, "ic95_inf": None, "ic95_sup": None, "status": "n<20 suprimido"})
                else:
                    lo, hi = percentile_ci(success, n, rng)
                    strata_rows.append({"estrato": dimension, "categoria": category, "metrica": metric, "sucessos": success, "n": n, "proporcao": success/n, "ic95_inf": lo, "ic95_sup": hi, "status": "estimado"})
    write_csv(Path("E07/estratos.csv"), strata_rows, list(strata_rows[0]))

    scores = [r["kex_score"] for r in rows if r["kex_score"] is not None]
    score_summary = {"n": len(scores), "ausentes_ou_nao_numericos": len(rows)-len(scores),
                     "mediana": statistics.median(scores) if scores else None,
                     "q1": float(np.quantile(scores, .25)) if scores else None,
                     "q3": float(np.quantile(scores, .75)) if scores else None}
    counts = Counter()
    for r in rows:
        counts["support_" + r["support_state"]] += 1
        counts["group_" + r["group_state"]] += 1
    cdnwaf_counts = Counter(
        "desconhecido" if r["cdnwaf"] == "__missing__" else
        "ausente" if r["cdnwaf"] is None or r["cdnwaf"] == [] else
        "presente" if isinstance(r["cdnwaf"], list) else "malformado"
        for r in rows
    )
    integrity = {
        "archive_base": str(BASE), "company_main_files": len(main_files), "parse_errors": parse_errors,
        "companies_parsed": len(rows), "sha256_arquivo_verificacao": hashlib.sha256(Path("<local-path>").read_bytes()).hexdigest(),
        "sha256_manifest": hashlib.sha256((BASE / "_manifest.jsonl").read_bytes()).hexdigest(),
        "sha256_codigo": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "bootstrap_replicas": REPS, "seed": SEED, "kex_score": score_summary,
        "contagens_estado": dict(counts),
        "cdn_waf_estado": dict(cdnwaf_counts),
        "status_snapshot": "one main record per company; no repeated retest identified in this main file",
    }
    out = Path("E07/linhagem_agregada.json")
    out.write_text(json.dumps({"integridade": integrity, "metricas": summaries, "comparacoes_campo": consistency}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(out, 0o644)
    print(json.dumps(integrity, ensure_ascii=False))


if __name__ == "__main__":
    run()
