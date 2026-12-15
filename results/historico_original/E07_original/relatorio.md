# E07 — Negotiated hybrid KEX in the per-company archive

## Executive result

In the population of main records per company of the archive, the hybrid group `X25519MLKEM768` was observed in **116,583 of 227,897 companies with explicit KEX (51.16%; 95% bootstrap CI: 50.96%–51.36%)**. The difference to `p0 = 0.65` is **−13.84 percentage points**; 0.65 lies outside the interval. The result refutes the previous conclusion of nonexistence of the negotiated group: it resulted from not reading `camada_publica.pqc_readiness.kex_negociado`.

Isolated classical `X25519` appeared in 90,495 records and `ECDH` in 20,433; groups with fewer than 20 occurrences were suppressed. The primary count uses the company once, by the main record of the archived snapshot, without adding peripheral hosts to the denominator.

## Coverage, unit and integrity

The verification result provided for the archive indicates **562,435 expected objects, zero missing and zero size divergences**. The check was by existence and size; there is no individual SHA-256 of each object. The extraction analyzed the **284,452 main records per company** found, all parseable, without parse errors. The bootstrap and the strata use as denominator only companies with an observable field; missing and null values were not converted into negative.

The pre-registered text still contained a preliminary count of 562,515 objects. The updated inventory of 12/12 specifies 562,435 objects in the folder `empresas/` and the corresponding verification is without missing objects or divergent sizes. I used the complete verified population reported by the inventory; I kept the original pre-registration intact and record here this documentary scope difference.

There are 277,935 periphery files, with 2,830,760 host records read. They served to verify temporal repetition, but do not enter as independent companies in the prevalence. The manifest base has 284,452 companies. The support and negotiation fields are present as boolean/explicit group in 227,897 records; both are missing in 55,765 and null in 790.

## Estimates and strata

The primary outcome is an explicitly hybrid group in `kex_negociado` (identification of ML-KEM/Kyber/hybrid); `X25519` alone is classical. The bootstrap per company has 10,000 replicates and seed 20261212. The declared support has the same proportion, 51.16%, and 95% CI 50.95%–51.36%. The strict concordance between true support and hybrid group is 116,583/227,897 (51.16%; 95% CI 50.95%–51.36%). Cells with fewer than 20 companies/observations do not show counts or estimates.

The complete strata, with numerators, denominators, proportions, bootstrap CI and suppression of cells with `n<20`, are in [`estratos.csv`](estratos.csv). Examples of variation:

| Stratum | Negotiated hybrid | Observable companies |
|---|---:|---:|
| Cloud | 73.66% | 151/205 |
| Payment processing | 72.51% | 182/251 |
| Government | 43.73% | 7,416/16,957 |
| Critical industry | 46.21% | 22,117/47,862 |
| Estonia (declared country) | 79.79% | 75/94 |
| South Korea (declared country) | 11.04% | 55/498 |
| CDN/WAF detected | 82.17% | 66,374/80,778 |
| CDN/WAF not detected | 33.63% | 46,279/137,632 |

Country, location and sector are the recorded categories, without normalization or inference; differences in spelling/capitalization remain separate. The CDN/WAF stratum uses `tecnologias_expostas.cdn_waf_detectados`; there are 9,487 companies with outcome and unknown field status. In module coverage, TLS + PQC + periphery file present: 51.30% (110,267/214,935); TLS + PQC present and periphery missing: 62.17% (3,705/5,959); PQC + periphery present and TLS missing: 37.42% (2,598/6,942). The complete file keeps the other combinations as recorded, without merging them.

## Divergences between fields

| Field-by-field comparison | Paired | Divergences | Reading |
|---|---:|---:|---|
| `hybrid_kex_suportado` vs. `algoritmos_hibridos_detectados` | 227,897 | 0 | Total concordance in the derived binary indicator |
| `hybrid_kex_suportado` vs. class of `kex_negociado` | 227,897 | 0 | Total concordance |
| class of detected algorithms vs. class of `kex_negociado` | 227,897 | 0 | Total concordance |
| hybrid class of `kex_negociado` vs. class inferred from `tls.kex_observados` | 220,894 | 113,972 (51.60%) | Fields with different semantics; not an inconsistency by itself |

The archive does not contain raw TLS transcripts. For the field-by-field check, `kex_negociado` is the available observed group result; the support flag and the list of detected algorithms are its summarized materializations. The three PQC fields agree in all paired cases. `tls.kex_observados` describes observations of the TLS module and does not replace the group selected in the handshake; its binary divergence must not be interpreted as a materialization failure. `kex_score` is auxiliary, it was not thresholded: 228,812 numerical values, median 0.50, quartiles 0.30 and 0.50; 55,640 missing or non-numerical. See [`divergencias_campos.csv`](divergencias_campos.csv) and [`campos_agregados.csv`](campos_agregados.csv).

## Dates, repeatability and heterogeneity

Among 990,623 peripheral records with host, PQC date and explicit KEX, **no company-host pair repeated on distinct dates** (2,830,760 periphery records read). Therefore, there is no estimate of temporal stability or transition per company-host. The differences by sector, location and infrastructure are cross-sectional heterogeneity observed in the snapshot; without repeated pairs of the same host, it is not possible to separate it from temporal changes. There is also no controlled retest of the same host, TLS client, network and window, hence metrological repeatability was not measured.

## What the negotiation validates

The record of `X25519MLKEM768` supports that the archived handshake, for the endpoint and the client configuration used by the collection, selected/recorded a hybrid group. `hybrid_kex_suportado=true` is an encoded declaration of support and, in this archive, agrees with the negotiated group. This does not estimate the probability of negotiation for real users, does not prove that every hostname or CDN of the service will select the group, does not demonstrate population representativeness, nor validates cryptographic security, correct implementation or effective resistance to quantum attack. The parameter `p0=0.65` is only the pre-fixed comparator; the difference must not be called equivalence or causality.

## Reproducibility and privacy

The protocol was preserved without rewriting in the commits prior to the analysis. Code: [`analisar.py`](analisar.py) and [`repetibilidade.py`](repetibilidade.py). Versioned aggregates: [`agregado_principal.csv`](agregado_principal.csv), [`estratos.csv`](estratos.csv), [`campos_agregados.csv`](campos_agregados.csv), [`divergencias_campos.csv`](divergencias_campos.csv), [`repetibilidade.json`](repetibilidade.json) and [`linhagem_agregada.json`](linhagem_agregada.json). The per-company snapshot used for the calculations is only in `<local-path>`, mode 0600; the folder is in mode 0700. The lineage file records hashes of the code, manifest and verification result, as well as the seed and parameters of the bootstrap.

Execution used: `<local-path> E07/analisar.py` and `<local-path> E07/repetibilidade.py`, with Python 3, `numpy` and `zstandard`. No frozen population, M3, H4 or historical result was altered. There was no network collection, GPU use or writing to Oracle/VPS.
