#!/usr/bin/env python3
"""Aggregates timing/linkage metadata from frozen Sentinela artifacts.

No network, Sentinela execution, or record-level output. Per-company values are
never written to this repository; only source-level aggregates are emitted.
"""
import csv
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path('<local-path>')
OUT = Path(__file__).parent / 'resultados'
OUT.mkdir(exist_ok=True)


def parse_date(value):
    if not value:
        return None
    s = str(value).strip()
    # Salesforce date fields in the TX archive are milliseconds since epoch.
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(value / 1000, tz=timezone.utc).date()
        except (OverflowError, OSError, ValueError):
            return None
    # ISO timestamps and dates.
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        pass
    # US dates, including timestamps.
    for fmt in ('%m/%d/%Y', '%m/%d/%y', '%Y/%m/%d'):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    # Date ranges: use the first declared endpoint, preserving no fabricated day.
    m = re.search(r'(?<!\d)(\d{1,2}/\d{1,2}/\d{2,4})(?!\d)', s)
    if m:
        for fmt in ('%m/%d/%Y', '%m/%d/%y'):
            try:
                return datetime.strptime(m.group(1), fmt).date()
            except ValueError:
                pass
    return None


def quantile(xs, q):
    if not xs:
        return ''
    ys = sorted(xs)
    return ys[max(0, min(len(ys) - 1, int((len(ys) - 1) * q + 0.5)))]


def latency_row(source, definition, pub_proxy, rows, pairs):
    vals = [(b - a).days for a, b in pairs if a and b]
    nonnegative = [x for x in vals if x >= 0]
    return {
        'fonte': source,
        'data_ocorrencia_proxy': definition,
        'data_publicacao_proxy': pub_proxy,
        'registros_fonte': rows,
        'pares_validos': len(vals),
        'latencias_negativas': len(vals) - len(nonnegative),
        'n_latencia_nao_negativa': len(nonnegative),
        'q25_dias': quantile(nonnegative, .25),
        'mediana_dias': quantile(nonnegative, .5),
        'q75_dias': quantile(nonnegative, .75),
    }


# Linkage records: use source/method/date fields only; no slug or organization data.
sql = f"""SELECT fonte, count(*) n_registros,
  count(data_publicacao) n_data_publicacao,
  count(*) - count(data_publicacao) n_sem_data_publicacao,
  min(data_publicacao) primeira_data_publicacao,
  max(data_publicacao) ultima_data_publicacao
FROM read_parquet('{ROOT}/casamentos.parquet') GROUP BY fonte ORDER BY fonte"""
rows = json.loads(subprocess.check_output(['duckdb', '-json', '-c', sql], text=True))
with (OUT / 'temporalidade_vinculos.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
    w.writeheader(); w.writerows(rows)

# Raw-source date pairs. These aggregates are not joined to matched companies;
# proxy definitions are explicit because a source's reported date is not always
# the date its webpage first became public.
latencies = []
for source, occurrence, publication, ofield, pfield in [
    ('ca_ag', 'Date(s) of Breach (first endpoint when interval)', 'Reported Date (reporting, not web timestamp)', 'Date(s) of Breach  (if known)', 'Reported Date'),
    ('wa_ag', 'DateStart (reported start)', 'DateSubmitted (submission, not web timestamp)', 'DateStart', 'DateSubmitted'),
]:
    with (ROOT / 'registros' / f'{source}.csv').open(encoding='utf-8-sig', newline='') as f:
        data = list(csv.DictReader(f))
    pairs = [(parse_date(r.get(ofield)), parse_date(r.get(pfield))) for r in data]
    latencies.append(latency_row(source, occurrence, publication, len(data), pairs))


class Tables(HTMLParser):
    def __init__(self):
        super().__init__(); self.in_row = False; self.in_cell = False
        self.cell = []; self.row = []; self.rows = []
    def handle_starttag(self, tag, attrs):
        if tag == 'tr': self.in_row = True; self.row = []
        elif tag in ('td', 'th') and self.in_row: self.in_cell = True; self.cell = []
    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.in_cell:
            self.row.append(' '.join(''.join(self.cell).split())); self.in_cell = False
        elif tag == 'tr' and self.in_row:
            self.rows.append(self.row); self.in_row = False
    def handle_data(self, data):
        if self.in_cell: self.cell.append(data)


# Delaware archive table: same date semantics as CA (reported date proxy).
de_parser = Tables()
de_parser.feed((ROOT / 'registros' / 'de_ag.html').read_text(errors='ignore'))
de_headers = de_parser.rows[0]
de_data = [dict(zip(de_headers, r)) for r in de_parser.rows[1:] if len(r) == len(de_headers)]
de_pairs = [(parse_date(r.get('Date(s) of Breach')),
             parse_date(r.get('Reported Date'))) for r in de_data]
latencies.append(latency_row('de_ag', 'Date(s) of Breach (first endpoint when interval)',
                             'Reported Date (reporting, not web timestamp)', len(de_data), de_pairs))

# Texas records are repeated across daily snapshots. Deduplicate locally by the
# source record key; do not emit that key or any entity fields.
tx = {}
for path in sorted((ROOT / 'registros' / 'tx_ag').glob('*.json')):
    for envelope in json.loads(path.read_text()):
        for record in envelope.get('result', []):
            key = record.get('Id')
            if key:
                tx[key] = record
pairs = [(parse_date(r.get('Start_Breach_Date__c')),
          parse_date(r.get('Published_at_AG_website_Date__c'))) for r in tx.values()]
latencies.append(latency_row('tx_ag', 'Start_Breach_Date__c (reported start)',
                             'Published_at_AG_website_Date__c (declared publication)',
                             len(tx), pairs))

# HIBP is an exposure/breach register, not a ransomware observer.
hibp = json.loads((ROOT / 'hibp_breaches.json').read_text())
pairs = [(parse_date(r.get('BreachDate')), parse_date(r.get('AddedDate'))) for r in hibp]
latencies.append(latency_row('hibp_exposicao', 'BreachDate (declared breach date)',
                             'AddedDate (entry into the service; not ransomware)', len(hibp), pairs))

# Sources with publication/discovery only: include explicit zero estimability.
source_counts = json.loads((ROOT / 'resumo.json').read_text())['postagens']
for source, publication in [
    ('ransomlook', 'discovered (discovery/post date)'),
    ('ransomwatch', 'discovered (discovery/post date)'),
    ('noticia', 'pubDate (feed publication date)'),
    ('vt_ag', 'Date Reported to AGO (no structured occurrence date)'),
]:
    latencies.append(latency_row(source, 'ausente', publication,
                                 source_counts.get(source, 0), []))

with (OUT / 'latencia_proxies_fontes.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=latencies[0].keys(), lineterminator='\n')
    w.writeheader(); w.writerows(latencies)

# Method-level counts are candidate counts, never correctness probabilities.
summary = json.loads((ROOT / 'resumo.json').read_text())
groups = {
    'dominio': ('dominio_titulo', 'dominio_descricao', 'rotulo_dominio'),
    'nome': ('nome', 'nome_prefixo'),
    'palavra_unica': ('nome_palavra_unica',),
    'noticia': ('nome_noticia', 'nome_noticia_curto'),
}
method_rows = []
for method, vias in groups.items():
    n = sum(summary['empresas_por_via'].get(v, 0) for v in vias)
    method_rows.append({'metodo': method, 'candidatos_reportados_no_resumo': n,
                        'adjudicados_independentemente': 0,
                        'vinculos_corretos': '', 'probabilidade_correta': '',
                        'estado': 'nao_identificavel_sem_referencia_independente'})
with (OUT / 'validacao_vinculo.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=method_rows[0].keys(), lineterminator='\n')
    w.writeheader(); w.writerows(method_rows)

# A single run timestamp is the finest available linkage-time metadata.
run = json.loads((ROOT / 'registro.json').read_text())
end = datetime.fromtimestamp(run['fim']).astimezone()
(OUT / 'metadata_execucao.txt').write_text(
    f"run_id={run.get('run_id','')}\n"  # non-personal run metadata only
    f"fim_execucao_local={end.isoformat()}\n"
    "data_vinculacao_individual=ausente; timestamp only per execution\n"
)
print(f"fontes_com_datas_agregadas={len(rows)}; pares_proxy={sum(r['pares_validos'] for r in latencies)}; "
      f"metodos_sem_adjudicacao={len(method_rows)}")
