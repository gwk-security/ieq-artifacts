#!/usr/bin/env python3
"""E08: pair TLS reads of the same target between the composed archive and the raw results of one later
campaign. Local read only. Pair-level rows go to a restricted directory; only aggregates are published.

Usage: parear_tls.py --archive <dir empresas/> --bruto <campaign dir> --privado <dir> --saida <dir>
"""
import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pyarrow as pa

try:
    import orjson
    loads = orjson.loads
except ImportError:
    loads = json.loads


def texto(path):
    with pa.input_stream(str(path), compression='zstd') as f:
        return f.read().decode('utf-8', 'replace')


def epoch(ts):
    return datetime.fromisoformat(ts).timestamp()


def erro(msg):
    return sys.intern(re.sub(r'[0-9][0-9.:/]*', '#', str(msg).lower())[:30])


def curto(v):
    return None if v is None else hashlib.blake2b(json.dumps(v, sort_keys=True).encode(), digest_size=8).hexdigest()


# state: status, error class, max version, min version, certificate fingerprint, algorithm, key size,
#        issuer, self signed, SAN count, Shor-vulnerable suite set, collection method
CAMPOS = ('status', 'erro', 'versao_maxima', 'versao_minima', 'cert_fingerprint', 'certificado_algoritmo',
          'cert_key_size', 'cert_issuer', 'cert_self_signed', 'cert_san_count', 'suites_shor', 'fonte')


def estado(tls):
    if not isinstance(tls, dict):
        return None
    fonte = sys.intern(str(tls.get('fonte')))
    if '_erro' in tls:
        return ('error', erro(tls['_erro'])) + (None,) * 9 + (fonte,)
    maxv = tls.get('versao_maxima')
    suites = tls.get('cipher_suites_vulneraveis_shor')
    fp = tls.get('cert_fingerprint_sha256')
    return ('ok' if maxv else 'no_session', None,
            sys.intern(maxv) if maxv else None,
            sys.intern(tls['versao_minima']) if tls.get('versao_minima') else None,
            fp[:16] if fp else None,
            sys.intern(str(tls['certificado_algoritmo'])) if tls.get('certificado_algoritmo') else None,
            tls.get('cert_key_size'),
            curto(tls.get('cert_issuer')), tls.get('cert_self_signed'), tls.get('cert_san_count'),
            curto(sorted(suites)) if isinstance(suites, list) else None, fonte)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('archive', 'bruto', 'privado', 'saida'):
        p.add_argument('--' + k, type=Path, required=True)
    a = p.parse_args()
    os.umask(0o077)
    a.privado.mkdir(parents=True, exist_ok=True)
    cont = Counter()
    meta_keys = Counter()
    bruto = {}
    repetidos = []
    manifesto = hashlib.sha256()
    for arq in sorted((a.bruto / 'resultados').glob('*.jsonl.zst')):
        lote, vm = arq.name.split('.')[:2]
        manifesto.update(arq.name.encode() + hashlib.sha256(arq.read_bytes()).digest())
        cont['raw_files'] += 1
        for linha in texto(arq).split('\n'):
            if not linha.strip():
                continue
            try:
                doc = loads(loads(linha)['linha'])
                meta = doc['_meta']
                host = doc['cliente']['dominio_principal'].strip().lower().rstrip('.')
                ts = epoch(meta['timestamp_coleta'])
                e = estado(doc.get('camada_publica', {}).get('tls'))
            except (ValueError, KeyError, TypeError, AttributeError):
                cont['raw_lines_unusable'] += 1
                continue
            cont['raw_lines'] += 1
            meta_keys.update('raw:' + k for k in meta)
            if e is None:
                cont['raw_without_tls_block'] += 1
                continue
            item = (ts, sys.intern(vm), int(lote), e)
            if host in bruto:
                repetidos.append((host, bruto[host], item))
            else:
                bruto[host] = item
    cont['raw_targets'] = len(bruto)
    cont['raw_repeated_lines'] = len(repetidos)
    print('raw done', dict(cont), flush=True)

    pares = a.privado / 'pares_tls.jsonl'
    vistos = set()
    alvos_arquivo = set()
    with pares.open('w') as saida:
        os.chmod(pares, 0o600)
        for n, d in enumerate(os.scandir(a.archive)):
            if not d.is_dir():
                continue
            cont['archive_dirs'] += 1
            for sufixo in ('.jsonl.zst', '.periferia.jsonl.zst'):
                arq = Path(d.path) / (d.name + sufixo)
                if not arq.is_file():
                    continue
                linhas = [x for x in texto(arq).split('\n') if x.strip()]
                principal = sufixo == '.jsonl.zst'
                if principal:
                    cont['main_files'] += 1
                    cont['main_files_lines_%s' % min(len(linhas), 3)] += 1
                datas = {}
                for linha in linhas:
                    try:
                        doc = loads(linha)
                        meta = doc.get('_meta') or {}
                        composto = meta.get('_composto_de') or {}
                        publico = doc.get('camada_publica') or {}
                        host = doc.get('host') if not principal else (doc.get('cliente') or {}).get('dominio_principal')
                    except (ValueError, AttributeError):
                        cont['archive_lines_unusable'] += 1
                        continue
                    cont['archive_lines'] += 1
                    meta_keys.update('archive:' + k for k in meta)
                    if not host:
                        cont['archive_lines_without_host'] += 1
                        continue
                    host = host.strip().lower().rstrip('.')
                    # repeated reads kept inside one archive file (any module)
                    for m in publico:
                        t = composto.get(m)
                        if t:
                            datas.setdefault((host, m), set()).add(t)
                    if 'tls' not in publico:
                        continue
                    t = composto.get('tls') or meta.get('timestamp_coleta')
                    cont['archive_tls_reads'] += 1
                    if not composto.get('tls'):
                        cont['archive_tls_time_from_record'] += 1
                    if host not in bruto:
                        continue
                    ts = epoch(t)
                    chave = (host, ts)
                    if chave in vistos:
                        cont['archive_duplicate_host_time'] += 1
                        continue
                    vistos.add(chave)
                    alvos_arquivo.add(host)
                    tb, vm, lote, eb = bruto[host]
                    if abs(tb - ts) < 1:
                        cont['same_read_merged_into_archive'] += 1
                        continue
                    ea = estado(publico['tls'])
                    if ea is None:
                        cont['archive_tls_block_unusable'] += 1
                        continue
                    saida.write(json.dumps([d.name, host, principal, ts, tb, vm, lote, ea, eb]) + '\n')
                    cont['pairs_written'] += 1
                if any(len(v) > 1 for v in datas.values()):
                    cont['archive_files_with_repeated_reads'] += 1
                    cont['archive_host_module_repeats'] += sum(len(v) > 1 for v in datas.values())
            if n % 20000 == 0:
                print('archive', n, cont['pairs_written'], flush=True)
    cont['raw_targets_found_in_archive'] = len(alvos_arquivo)
    with (a.privado / 'repetidos_bruto.jsonl').open('w') as f:
        for host, x, y in repetidos:
            f.write(json.dumps([host, x, y]) + '\n')
    a.saida.mkdir(parents=True, exist_ok=True)
    info = dict(campaign=a.bruto.name, raw_manifest_sha256=manifesto.hexdigest(), counts=dict(sorted(cont.items())),
                metadata_keys=dict(sorted(meta_keys.items())), state_fields=CAMPOS)
    (a.saida / 'pareamento.json').write_text(json.dumps(info, indent=2) + '\n')
    print('done', dict(cont))


if __name__ == '__main__':
    main()
