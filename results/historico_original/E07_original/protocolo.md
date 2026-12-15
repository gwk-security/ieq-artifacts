# E07 — Descriptive re-execution with per-company records from the archive

**Pre-registration:** 2026-12-12, before processing the archive records. This commit contains only definitions and protocol code; no result of the base was computed. Target source: `.jsonl.zst` and `.periferia.jsonl.zst` files per company in archive-empresas, conditioned on the full verification of coverage and size against `<local-path>`.

## Question and scope

Estimate, among usable company records in the frozen archive, the frequency of declared hybrid support and of negotiated hybrid group; describe how this frequency varies across the available strata. Compare descriptively with `p0=0.65`. Distinguish repetition of records on different dates from metrological repeatability under controlled retesting.

The primary inferential unit is the company, counted once per snapshot/cut defined below. Main and periphery files are not independent companies: they will be joined by company identifier and treated as modules/parts of the same record. No population or historical result will be replaced, nor will the raw per-company file be versioned.

## Population, integrity and coverage

Eligible coverage begins only when there are 562,515 local files corresponding to the 562,515 objects of the listing and no active `oci os object` process. For each local path the size in bytes will be compared with `s` of the listing object, using the relative path for pairing. Divergences will be recorded in aggregate (the path may contain a restricted ID; do not publish on GitHub), excluded from the analysis and removed from the usable data area. Report counts of expected, downloaded, size-checked, divergent and missing objects. If the base does not complete, finish without analysis and report effective coverage.

Count distinct companies, main/periphery files and parseable records. The analytical population per outcome will be the set of companies with an observable value for that field; `null`, missing, malformed and false will be different categories. Do not impute absence as negative. Parse failures and duplicates will be quantified and preserved in a restricted log.

## Frozen outcomes

Extract `camada_publica.pqc_readiness.hybrid_kex_suportado`, `camada_publica.pqc_readiness.kex_negociado`, `camada_publica.tls.kex_observados` and `kex_score`, as well as composition dates/metadata necessary to identify observations. `kex_negociado` is the primary source of the group outcome. `kex_observados` is summarized in its own secondary table and never combined with `kex_negociado` to complete a missing value. `kex_score` will be described (number of values, missing values, median and quartiles) only as an auxiliary field, without thresholding or inference about hybrid. Keep three separate results:

1. **Support flag:** proportion of companies with `hybrid_kex_suportado=true`, among companies with an observable true/false boolean.
2. **Negotiated hybrid group:** proportion of companies with an explicitly hybrid group in `kex_negociado`, among companies with at least one readable and explicit group in this field. The dictionary of groups will be frozen before the extraction: a group contains explicit identification of ML-KEM/Kyber/hybrid; classical groups such as isolated X25519 do not count as hybrid. Publish the aggregated dictionary in the code/report. An empty, null, missing or malformed list is not a classical group; each case will be counted separately and excluded from the denominator of this proportion. An explicitly present classical group counts as an observed, non-hybrid group.
3. **Strict concordance:** proportion with flag true AND hybrid group explicitly observed in the same composite snapshot. Also report disagreement between flag and group, without resolving by imputation. If the fields cannot be paired in the same snapshot/date, the concordance is missing.

The main metric per company is the proportion for each of the three binary outcomes, with a specific denominator of observable companies. If there are multiple temporal observations, the primary cross-sectional analysis uses the most recent composite snapshot per company, selecting all fields of that snapshot together, with the timestamp of the composition metadata. Snapshots with a valid timestamp take precedence over snapshots without a timestamp; among valid timestamps the largest wins. Ties and snapshots without a timestamp are ordered by the composition identifier/date and, if still tied or missing, by the lexical relative path followed by the SHA-256 of the file. Do not complete a missing field of one snapshot with a value from another. Historical repetitions are analyzed separately, without increasing the weight of companies with more dates.

## Pre-specified strata

For each metric, tabulate numerator, denominator, proportion and CI per company in the strata below, when they exist in the record; absence will not be inferred:

- sector: sector code/description of the company, using the already recorded field without remapping;
- location/country: country and location declared in the record, at original levels; without inferred geolocation;
- module coverage: observable presence/absence of the TLS, PQC and periphery modules, plus an unknown category;
- infrastructure: presence/absence/category of CDN and WAF as recorded. If there is only an aggregated field, preserve its categories; do not infer third-party WAF/CDN.

Report missing strata and small cells. Do not merge categories after observing their results. A cell with fewer than 20 companies will be shown as `n<20` without a published point estimate; it remains in the overall count.

## Uncertainty and comparison with p0

For each primary and stratified proportion, compute the 95% CI by nonparametric bootstrap of companies, 10,000 replicates, fixed seed `20261212`; resample companies with replacement, keeping together the modules/parts and temporal observations of a company. Report percentiles 2.5 and 97.5. Record degenerate replicates and the eligible denominator. This uncertainty describes the observed population under sampling of companies; it does not correct the selection bias of the archive nor make the base representative of customers/users.

Compare each observed main estimate with `p0=0.65` by the absolute difference `p_hat - 0.65` and by the bootstrap 95% CI of the proportion. Report whether 0.65 is inside/outside the CI, without calling non-rejection equivalence and without interpreting `p0` as the prevalence of real customers. Also report separately the metric of the support field and that of the negotiated group; the support field will not be a substitute for an observed handshake.

## Dates and repeatability

If there are comparable observation dates in the metadata, report proportions by date and transitions/concordance within the same company between dates, with companies as the bootstrap unit. This measures stability between available records/dates (observational temporal repeatability). Do not call this real repeatability of the instrument: there is no controlled retest with the same host, ClientHello, network and window, nor an estimate of measurement error/intra-host variance identified by this design.

## Interpretation and limits

Explicit negotiation of a hybrid group only supports that the observed path recorded/selected that group for the client and configuration of the archived measurement. The support indicator supports a declaration/capability encoded by the system. Neither of the two demonstrates the distribution of real clients, probability of negotiation among users, causality of the infrastructure, representativeness by country or size, nor cryptographic security of the service. Country, size, client and configuration will only be asserted if explicit fields and adequate coverage are found; missing country/size will not be inferred. `p0=0.65` remains a fixed parameter and will not be recalibrated.

## Reproducibility and privacy

Code versioned in `E07/`; publishable results exclusively aggregated in `E07/` and `mapa/E07.md`. Rows, IDs, identifiable file names or per-company values stay only in `<local-path>`, with a SHA-256 manifest, lineage (hash of the listing, files/coverage, code and parameters) and restricted permissions. Do not publish company data on GitHub. No network collection, GPU, credentials or Oracle/VPS writing.
