# E10: dependence of the company maximum on the number of hosts

2026-12-12. This report closes the two checks required on the earlier run (`private source revision:E10`). It reuses that run's host-level scores and does not rescore any host. Aggregates are in `resultados/`; host-level data stay in the restricted directory.

## Outcome

| Item | Status |
|---|---|
| SHA-256 of the frozen NPZ | Verified: `0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20` |
| Critical host against the frozen IEQ, Q, H, x, V and E | Exact for 47 of 47 companies (largest absolute difference 0) |
| Identity of the selected host | Determined by the frozen values in 32 companies; by the producer's tie rule in 15 |
| Published rarefaction curve | Reproduced exactly from the recovered host scores |
| Five unmatched companies | Found in the legacy archive, absent from the registry; still excluded |

The result describes order statistics of the maximum over the registered hosts. It does not separate the true exposed surface from the intensity of discovery.

## Critical host check

The earlier run compared only V and E. Here the critical host of each company is selected again from the 22,698 scored hosts with the producer's order: largest IEQ, then largest x, then the registered domain, then the smaller host name. All seven frozen fields were compared. Six are compared directly. The fourth parameter, theta, is not stored per host: with the frozen theta and each host's H, V and E, the canonical formula returns the stored Q and IEQ of all 22,698 hosts with zero difference. H takes one value within each of the 47 companies.

The frozen NPZ holds no host name, so host identity cannot be compared directly. What can be said:

| Among the hosts of a company | Companies |
|---|---|
| Only one host has the maximum rounded IEQ | 28 |
| Only one host has that IEQ and that x | 32 |
| Only one host has the winner's V, E, H, Q and IEQ | 32 |
| Several hosts share all five values; the tie rule picks one | 15 |

The largest tie has 813 hosts. Tied hosts are interchangeable for every company score, but "the" critical host of these 15 companies is a convention of the rule. The registered domain is the selected host in 11 of the 47.

## Rarefaction, unchanged

500 permutations per company, 2,000 company bootstrap replicates, same seeds. All 47 companies contribute at every n (101 to 5,345 hosts, median 203).

| n hosts | Mean maximum IEQ | 95% company bootstrap interval |
|---:|---:|---:|
| 1 | 62.56 | 57.50 to 67.60 |
| 2 | 66.95 | 61.74 to 71.89 |
| 5 | 71.60 | 66.70 to 76.21 |
| 10 | 74.51 | 69.79 to 78.66 |
| 20 | 77.04 | 73.00 to 81.14 |
| 50 | 79.99 | 76.42 to 83.55 |
| 100 | 81.53 | 77.89 to 85.01 |

The paired contrast between n = 1 and n = 100 is 18.96 points (95%: 14.62 to 23.21), ranging from 0.63 to 43.95 across companies. A maximum over nested subsets cannot decrease, so the sign is a mathematical property and only the size is empirical.

## The five unmatched companies

| Check, for all five | Result |
|---|---|
| Archive file with the exact campaign slug | 5 of 5 |
| Campaign hosts present in that file or its periphery file | 1,078 of 1,080 |
| Row in `registry.legacy_company_map` (NFC, NFD, NFKC) | 0 |
| Registry target or signal value row with any of their hosts | 0 |

Their identity in the legacy archive is therefore not in doubt. What is missing is the registry record: no `company_ref`, no signal values, no frozen reference. The registered domain of one of them is also the domain of 7 registry organisations, none of them holding these hosts; linking by domain would be arbitrary. Scoring them from the raw archive would need a second signal pipeline, which was not built. Why they were not loaded into the registry is not known.

The effect of their absence can be bounded without assumptions, because IEQ lies in 0 to 100 and the maximum is monotone in n. For all 52 companies, the mean contrast lies between 17.14 and 26.76 points, and the mean maximum at n = 100 between 73.69 and 83.30. These bounds cover only the missing values, not sampling.

## Scope

- The cohort was chosen for having at least 100 scored hosts in the campaign. It says nothing about small companies, and the company bootstrap does not make it a population sample.
- The score is the frozen M3 IEQ on the registry signal value set. No uncertainty of calibration (see E09) or acquisition (see E08) is included.
- More hosts can mean a larger surface, or more discovery of hosts that already existed. Both raise the maximum in the same way. Separating them needs an independent, dated asset inventory.
- The sensitivity run restricted to hosts with all 21 signals (35 companies, six with 100 or more such hosts) is in `private source revision` and was not recomputed.

For the book: the company maximum of IEQ is not comparable across companies with very different numbers of discovered hosts without stating that number.

## Privacy defect in the earlier run

`private source revision:E10/saidas/execucao.json` lists the five unmatched legacy slugs, which are company names. That file is not copied here. Removing it from the history of the earlier private branch a decision by the repository owner.

## Reproduction

```
conferir.py --painel <producer private source revision> --npz <frozen> --hosts <host scores> --publicado resultados/curva_publicada_.csv --saida resultados/conferencia.json
recuperar.py --campanha <campaign population> --execucao <private source revision execucao.json> --archive <archive> --saida resultados/recuperacao.json
```
