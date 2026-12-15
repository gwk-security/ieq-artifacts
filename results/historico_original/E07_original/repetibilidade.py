#!/usr/bin/env python3
"""Check whether the archive contains same-company, same-host KEX repeats."""
from collections import defaultdict
from pathlib import Path
import json
import os
import re
import zstandard

BASE = Path("<local-path>")
OUT = Path("E07/repetibilidade.json")
DEC = zstandard.ZstdDecompressor()
HYBRID = re.compile(r"ML[-_ ]?KEM|KYBER|HYBRID", re.I)


def records(path):
    with path.open("rb") as fh:
        reader = DEC.stream_reader(fh)
        pending = b""
        while True:
            block = reader.read(1024 * 1024)
            if not block:
                break
            pending += block
            lines = pending.split(b"\n")
            pending = lines.pop()
            for line in lines:
                if line.strip():
                    yield json.loads(line)
        if pending.strip():
            yield json.loads(pending)


def classify(value):
    if isinstance(value, str) and value.strip():
        return bool(HYBRID.search(value))
    if isinstance(value, list) and value:
        return any(classify(x) for x in value)
    return None


def main():
    observations = defaultdict(dict)
    n_lines = n_with_host_date_kex = 0
    files = list(BASE.glob("*/*.periferia.jsonl.zst"))
    for i, path in enumerate(files, 1):
        slug = path.parent.name
        try:
            for obj in records(path):
                n_lines += 1
                host = obj.get("host")
                meta = obj.get("_meta") or {}
                pqc_date = (meta.get("_composto_de") or {}).get("pqc_readiness")
                pqc = (obj.get("camada_publica") or {}).get("pqc_readiness") or {}
                state = classify(pqc.get("kex_negociado"))
                if not host or not pqc_date or state is None:
                    continue
                n_with_host_date_kex += 1
                key = (slug, host)
                observations[key][pqc_date] = state
        except Exception:
            continue
        if i % 25000 == 0:
            print(f"arquivos periferia {i}/{len(files)}", flush=True)
    pairs = []
    by_date = defaultdict(lambda: [0, 0])
    for dates in observations.values():
        ordered = sorted(dates.items())
        for i, (date1, state1) in enumerate(ordered):
            for date2, state2 in ordered[i+1:]:
                if date1[:10] == date2[:10]:
                    continue
                pairs.append((state1, state2))
                by_date[(date1[:10], date2[:10])][0] += 1
                by_date[(date1[:10], date2[:10])][1] += state1 == state2
    result = {
        "periferia_files": len(files), "records_read": n_lines,
        "records_with_host_date_and_explicit_kex": n_with_host_date_kex,
        "company_host_keys": len(observations),
        "company_host_with_multiple_distinct_dates": sum(len(v) > 1 for v in observations.values()),
        "cross_date_pairs": len(pairs),
        "agreement_pairs": sum(a == b for a, b in pairs),
        "discordant_pairs": sum(a != b for a, b in pairs),
        "interpretation": "archive cross-date same-host agreement, if pairs exist; observational stability, not controlled test-retest",
        "date_pair_counts": [{"dates": list(k), "pairs": v[0], "agreement": v[1]} for k, v in sorted(by_date.items())],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(OUT, 0o644)
    print(json.dumps({k: v for k, v in result.items() if k != "date_pair_counts"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
