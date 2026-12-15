#!/usr/bin/env python3
"""E10: try to link the unmatched companies of the 52-company cohort without assignment by similarity.
Slugs are read from the earlier run record and are never written out. Read only; aggregates only.

Usage: recuperar.py --campanha <populacao_hosts.jsonl> --execucao <private source revision execucao.json> --archive <empresas/>
                    --saida resultados/recuperacao.json
"""
import argparse
import hashlib
import json
import subprocess
import unicodedata
from pathlib import Path

import pyarrow as pa

RUN_SHA = '842d3cdb8377ea2c9d3d7f4c9c67e3dd31969ed1eb462120ab2aedbe61791cf1'


def lit(s):
    return "'" + s.replace("'", "''") + "'"


def q(sql):
    return subprocess.run(['docker', 'exec', '-i', 'registry-db-container', 'sh', '-c',
                           'psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At'],
                          input=('set default_transaction_read_only=on;\n' + sql).encode(),
                          capture_output=True, check=True).stdout.decode().strip()


def lines(path):
    with pa.input_stream(str(path), compression='zstd') as f:
        return [json.loads(x) for x in f.read().decode('utf-8', 'replace').split('\n') if x.strip()]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('campanha', 'execucao', 'archive', 'saida'):
        p.add_argument('--' + k, type=Path, required=True)
    a = p.parse_args()
    if hashlib.sha256(a.campanha.read_bytes()).hexdigest() != RUN_SHA:
        raise SystemExit('campaign population hash mismatch')
    slugs = json.loads(a.execucao.read_text())['r_cohort_unmapped_slugs']
    rows = {}
    with a.campanha.open() as f:
        for line in f:
            r = json.loads(line)
            if r['slug'] in slugs:
                rows[r['slug']] = r
    cases = []
    for s in slugs:
        r = rows[s]
        apex = r['host'].lower()
        hosts = sorted({c['host'].lower() for c in r['candidatos_r']})
        arr = ','.join(map(lit, hosts))
        forms = ','.join(map(lit, {unicodedata.normalize(n, s) for n in ('NFC', 'NFD', 'NFKC')}))
        d = a.archive / s
        main_file, peri = d / (s + '.jsonl.zst'), d / (s + '.periferia.jsonl.zst')
        archive_apex, archive_hosts = False, set()
        if main_file.is_file():
            archive_apex = any((x.get('cliente') or {}).get('dominio_principal', '').lower() == apex
                               for x in lines(main_file))
        if peri.is_file():
            archive_hosts = {x.get('host', '').lower() for x in lines(peri)}
        cases.append(dict(
            campaign_hosts=len(hosts),
            legacy_map_rows_by_slug=int(q(f'select count(*) from registry.legacy_company_map where legacy_slug in ({forms})')),
            registry_targets_matching_hosts=int(q(f'select count(*) from registry.targets where lower(host) = any(array[{arr}]::text[])')),
            signal_value_rows_matching_hosts=int(q(f'select count(*) from registry.signal_values where set_id=1 and host = any(array[{arr}]::text[])')),
            registry_companies_sharing_apex_domain=int(q(f'select count(*) from public.companies_current where lower(domain) = {lit(apex)}')),
            archive_file_with_exact_slug=main_file.is_file(), archive_apex_equals_campaign=archive_apex,
            campaign_hosts_found_in_archive=len(set(hosts) & (archive_hosts | {apex}))))
    total = {k: int(sum(c[k] for c in cases)) for k in cases[0]}  # boolean fields become company counts
    total['companies_with_apex_domain_shared_in_registry'] = sum(
        c['registry_companies_sharing_apex_domain'] > 0 for c in cases)
    a.saida.write_text(json.dumps(dict(unmatched=len(slugs), totals=total), indent=2) + '\n')
    print(json.dumps(total))


if __name__ == '__main__':
    main()
