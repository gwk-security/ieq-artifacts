"""Read only. Pair the same acquisition input on the frozen candidate hosts. Store aggregates only."""
import argparse
import base64
import collections
import csv
import gzip
import hashlib
import itertools
import json
import os
import subprocess
from pathlib import Path

import numpy as np


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def candidate_keys(run, lineage):
    with lineage.open() as f:
        lookup = {r[0]: int(r[1]) for r in csv.reader(f, delimiter='\t') if len(r) == 2 and r[1].isdigit()}
    keys = set()
    slugs = set()
    mapped = set()
    with run.open() as f:
        for line in f:
            row = json.loads(line)
            slug = row['slug']
            slugs.add(slug)
            if slug not in lookup:
                continue
            ref = lookup[slug]
            mapped.add(ref)
            keys.update((ref, host['host']) for host in row['candidatos_r'])
    return keys, {'empresas_campanha': len(slugs), 'empresas_mapeadas': len(mapped), 'candidatos_distintos_mapeados': len(keys)}


PLANNER = ('SET LOCAL enable_nestloop=off; SET LOCAL enable_mergejoin=off; '
           'SET LOCAL enable_indexscan=off; SET LOCAL enable_bitmapscan=off;')


def copy_rows(query, dest, scan=True):
    """COPY one read-only query to a restricted file. Forced hash joins: the planner otherwise walks the whole
    (collection_id, target_id) primary key once per target, which did not finish in 45 minutes."""
    stmt = f"""
    BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
    SET LOCAL work_mem='64MB';
    SET LOCAL statement_timeout='10min';
    SET LOCAL timezone='UTC';
    {PLANNER if scan else ''}
    COPY ({query}) TO STDOUT WITH (FORMAT csv);
    COMMIT;
    """
    cmd = ['docker','exec','-i','registry-db-container','sh','-c',
           'exec psql -q -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At']
    tmp = dest.with_suffix('.tmp')
    with tmp.open('wb') as f:
        subprocess.run(cmd, input=stmt.encode(), stdout=f, check=True)
    tmp.replace(dest)


def export_logs(keys, privado, dest):
    """Two passes: candidate (company, host) to target id, then one sequential scan of the collection log."""
    targets = privado/'alvos_candidatos.csv'
    if not targets.exists():
        encoded = base64.b64encode(json.dumps(sorted(keys), separators=(',', ':')).encode()).decode()
        copy_rows(f"""
          SELECT t.company_ref,t.target_id
          FROM jsonb_array_elements(convert_from(decode('{encoded}','base64'),'UTF8')::jsonb) j
          JOIN registry.targets t ON t.company_ref=(j->>0)::bigint AND t.host=(j->>1) COLLATE "C"
        """, targets)
    with targets.open() as f:
        ids = ','.join(row[1] for row in csv.reader(f))
    unsorted = privado/'coletas_sem_ordem.csv'
    copy_rows(f"""
      SELECT ct.company_ref,ct.target_id,ct.collection_id,ct.checked_at,ct.status,ct.operation_status::text
      FROM registry.collection_targets ct JOIN unnest('{{{ids}}}'::bigint[]) k(id) ON k.id=ct.target_id
    """, unsorted)
    # external sort keeps memory bounded: company, target, time, collection
    subprocess.run(['sort', '-t,', '-k1,1n', '-k2,2n', '-k4,4', '-k3,3n', '-S', '500M', '-T', str(privado),
                    '-o', str(dest), str(unsorted)], check=True, env={**os.environ, 'LC_ALL': 'C'})
    unsorted.unlink()


def summarize(dest, targets):
    # Each target log stores an outcome per operation. A pair needs an earlier successful read (same or changed) of
    # the same operation on the same target: the first "changed" is only the first appearance. The later entry of
    # the pair may be any status. Ties in checked_at are ordered by collection id.
    n = collections.Counter()
    totals = collections.Counter()
    companies = set()
    pairs_by_key = collections.Counter()
    by_company = collections.defaultdict(lambda: np.zeros(3, dtype=np.int64))
    with dest.open() as f:
        for (ref, target), group in itertools.groupby(csv.reader(f), key=lambda r: (int(r[0]), int(r[1]))):
            records = list(group)
            n['alvos_vinculados'] += 1
            companies.add(ref)
            logs = records
            n['registros_coleta_alvo'] += len(logs)
            n['alvos_com_2_coletas'] += len({r[2] for r in logs}) >= 2
            n['alvos_com_2_datas_utc'] += len({r[3][:10] for r in logs if r[3]}) >= 2
            previous = {}
            paired_fields = set()
            for r in logs:
                for key, status in json.loads(r[-1]).items():
                    if key in previous:
                        pr = previous[key]
                        cat = ('mesma_data' if pr[3][:10] == r[3][:10] else 'datas_distintas')
                        totals[(cat, status)] += 1
                        pairs_by_key[(key, cat, status)] += 1
                        paired_fields.add(key)
                        if cat == 'datas_distintas':
                            by_company[ref][0] += status == 'same'
                            by_company[ref][1] += status == 'changed'
                            by_company[ref][2] += status not in ('same','changed')
                    if status in ('same','changed'):
                        previous[key] = r
            n['alvos_com_campo_repetido'] += bool(paired_fields)
    with targets.open() as f:
        linked = [row for row in csv.reader(f)]
    n['alvos_com_registro'] = n.pop('alvos_vinculados')
    n['empresas_com_registro'] = len(companies)
    n['alvos_vinculados'] = len(linked)
    n['empresas_com_alvo_vinculado'] = len({row[0] for row in linked})
    return {'cobertura': dict(n), 'transicoes_entre_coletas': [
        {'datas': k[0], 'status': k[1], 'n': v} for k,v in sorted(totals.items())],
        'por_campo': [{'campo': k[0], 'datas': k[1], 'status': k[2], 'n': v} for k,v in sorted(pairs_by_key.items())],
        'empresas_com_campo_em_datas_distintas': len(by_company)}


def check_semantics(privado, dest, sample_size=5000):
    """What the log entries are: collector of the collections, and, on a random sample of targets, whether the
    value history holds any re-read (last_confirmed_at moved) or predecessor row behind the log flags."""
    with dest.open() as f:
        collections_ids = sorted({int(row[2]) for row in csv.reader(f)})
    with (privado/'alvos_candidatos.csv').open() as f:
        linked = sorted((int(c), int(t)) for c, t in csv.reader(f))
    versions = privado/'versoes.csv'
    copy_rows(f"""
      SELECT c.collector_version,count(*) FROM registry.collections c
      JOIN unnest('{{{','.join(map(str, collections_ids))}}}'::bigint[]) k(id) ON k.id=c.collection_id
      GROUP BY 1 ORDER BY 1
    """, versions)
    rng = np.random.Generator(np.random.PCG64(20261212))
    pick = rng.choice(len(linked), sample_size, replace=False)
    values = ','.join('(%d::bigint,%d::bigint)' % linked[i] for i in sorted(pick))
    history = privado/'historico_amostra.csv'
    copy_rows(f"""
      WITH o AS (
        SELECT o.input_key,o.observed_at,o.last_confirmed_at,
               lag(o.observed_at) OVER (PARTITION BY o.target_id,o.operation,o.input_key ORDER BY o.observed_at) AS previous
        FROM (VALUES {values}) k(c,t) JOIN registry.observations o ON o.company_ref=k.c AND o.target_id=k.t)
      SELECT input_key,count(*),count(previous),
             count(*) FILTER (WHERE previous::date<observed_at::date),
             count(*) FILTER (WHERE last_confirmed_at>observed_at),
             count(*) FILTER (WHERE last_confirmed_at::date>observed_at::date)
      FROM o GROUP BY 1 ORDER BY 1
    """, history, scan=False)
    names = ('linhas', 'com_linha_anterior', 'linha_anterior_em_data_anterior', 'reconfirmadas',
             'reconfirmadas_em_data_posterior')
    with versions.open() as f:
        collectors = {v: int(n) for v, n in csv.reader(f)}
    with history.open() as f:
        fields = {r[0]: dict(zip(names, map(int, r[1:]))) for r in csv.reader(f)}
    return {'coletas_por_coletor': collectors, 'alvos_amostrados': sample_size,
            'historico_de_valores': {'total': {k: sum(v[k] for v in fields.values()) for k in names},
                                     'por_campo': fields}}


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('run', 'linhagem', 'privado', 'saida'):
        p.add_argument('--'+name, type=Path, required=True)
    a=p.parse_args()
    if digest(a.run) != '842d3cdb8377ea2c9d3d7f4c9c67e3dd31969ed1eb462120ab2aedbe61791cf1' or digest(a.linhagem) != '3b5c1778efaf8c167db14563aff2e4e3e3daca70c639e6e32693b7a3eab8c820':
        raise ValueError('candidate input or mapping hash mismatch')
    keys, coverage = candidate_keys(a.run, a.linhagem)
    dest = a.privado/'coletas_candidatos.csv'
    if not dest.exists():
        export_logs(keys, a.privado, dest)
    info=summarize(dest, a.privado/'alvos_candidatos.csv')
    info['cobertura'].update(coverage)
    info['verificacao_semantica'] = check_semantics(a.privado, dest)
    info['sha256_extrato_restrito']=digest(dest)
    a.saida.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')


if __name__ == '__main__':
    main()
