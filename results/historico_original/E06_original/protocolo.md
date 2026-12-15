# E06 — Pre-registered protocol

**Version:** 1.0 · **Date:** 2026-12-12 · **State:** pre-registration before the comparisons and new analytical derivations. The preliminary inspection prior to the commit read the context documents, listed the files and checked examples of schema/records; it did not compare observers nor compute scenarios.

## Question and estimand

How do the notification, publication, discovery and linkage mechanisms produce the observed label `REACH`, and which inferences about true incidents are identifiable? For company `i` and a fixed temporal window, let `Y_incidente,i ∈ {0,1}` be the true occurrence; `R_i ∈ {0,1}` indicates detection, publication in some considered source and correct linkage to the entity/unit. The observed label is `Y_REACH,i = Y_incidente,i R_i` only when false positives are negligible. In expectation, `P(Y_REACH=1|X)=P(Y_incidente=1|X)P(R=1|Y_incidente=1,X)`; independence between occurrence and capture is not assumed.

## Data and units

Use only the files already frozen in `private source omitted` (monthly ransomlook, ransomwatch, five official state registries, HIBP and the already produced summary/parquet). No network, contact, telemetry, alteration, or execution of the Sentinela. Primary unit: company identified after normalization; the event/publication date will not be treated as the occurrence date. Population, country and period are those declared in the frozen `estimativa.json`; HIBP will not be presumed to be a ransomware observer.

## Pre-specified confirmatory analyses

1. Describe each source and its overlap pairs/triples under the same unit and window. A=union ransomlook+ransomwatch; B=union of the official registries; H=HIBP only as a third exposure observer, with a semantically separate outcome. Show capture tables, without equating HIBP with incident confirmation.
2. Two-list capture-recapture reference: Chapman, `Nhat=((nA+1)(nB+1)/(m+1))-1`, where `m` is the intersection; compare with Lincoln–Petersen `nA*nB/m`. Preserve the frozen official estimate without recomputing or replacing it. Do not promote a new estimate to observed prevalence.
3. Dependence sensitivity: for each cell/stratum with sufficient data, vary the conditional OR of capture of A and B in `{0.25, 0.5, 1, 2, 4}` and derive `n00 = OR*n10*n01/n11`. If overlap n11=0 or invalid denominator, declare not estimable; do not impute. Include warnings for heterogeneity, open population, delay, linkage error and case definition.
4. Temporal trend: compare only archived public counts per year and the series indicated in the challenge (57 in 2020; 11,298 in 2026, partial year). Do not use the growth ratio as incidence; discuss comparability under scenarios of relative temporal coverage 1×, 2×, 5× and 10×, without claiming that any scenario is true.
5. PU learning: consider it feasible only if there are consistent observed covariates per company and positive label with provenance. If applied, it will be exploratory, with temporal partition and SCAR/SAR sensitivity made explicit; do not interpret score/calibration as incidence. If these requirements are not confirmed, document infeasibility without fabricating a model.
6. Negative controls: consider only entities or results with independently confirmed absence of incident. Do not simply use a company without a record. If there are no such controls, record unavailability.

## Identification hypotheses and interpretation criteria

`R` (or its components) is identifiable only with a sample/registry of true incidents including captured and non-captured ones, a known or randomized selection mechanism, adjudicated linkage, common window and event definition, and tracking of delays/censoring. Capture-recapture requires a closed population in the window, conditionally independent lists (or an identified dependence model), correct identification, compatible cases and positive/homogeneous capture or sufficient strata. Observed positives and unconfirmed negatives do not identify false negatives, specificity, prevalence, nor the distribution of `R`.

Report estimates as scenario/model inference when assumptions are not testable. Without a denominator with true incidents or confirmed negative controls, the expected disposition is partial/inaccessible for true incidence. Exploratory results do not alter M3, H4, frozen populations or historical results.

## Conclusion criterion

E06 will be **partial** if the data allow quantifying overlaps and sensitivity scenarios, but not validating capture or negatives; it will be **inaccessible as to the true incidence** if the files do not allow a common unit/window or if the cells are insufficient. Every limitation will be demonstrated and listed in the pending card for future authorization.

## Execution note

The historical estimate was preserved: no additional Lincoln–Petersen point was computed from the same frozen cells. The formula and its assumptions are described in the report; the planned numerical comparison was waived to comply with the rule of not recomputing historical results. The OR scenario is presented as a pre-specified sensitivity analysis, without replacing the estimate.

## Addendum v2 — dates, latency and validity of the linkage (2026-12-12)

This extension was registered before opening schemas, records or recomputing statistics of the new estimands. v1 remains historical.

For each record/event, keep separately (a) declared occurrence date, (b) date of publication/first observable appearance and (c) date of linkage to the domain and to the company. Do not infer occurrence from publication nor replace a missing date with the collection date. Dates without daily precision keep their precision. Primary latency: days between occurrence and first publication, per source, with median, quartiles, valid n and n/percentage without occurrence. Inverted/inconsistent dates are counted and excluded from the main latency. Without an observable first appearance, do not estimate latency.

Linkage precision: fraction of links adjudicated as the same entity among sampled candidates, with 95% Wilson binomial interval, separated by method (domain, name, single word, news). Reproducible random sample, fixed seed, up to 50 per method or a census if fewer; adjudicators blind to the method when feasible. If there is no independent and examinable reference truth under the privacy rules, do not report a numerical probability. A single word will not be strong evidence by definition. Do not expose personal identifiers outside GitHub; per-company data only in a local adjudication card, never in the versioned derivatives.

Eligibility for sampling will be decided only after verifying the frozen files. If there are no candidates, sufficient evidence and means of independent adjudication, declare validation infeasible; without network, credentials or execution of the Sentinela.

Capture-recapture: preserve the frozen estimate. Chapman under independence will be cited only as an archived reference; do not recompute its historical cells. New sensitivity uses `N = n10+n01+n11 + OR*n10*n01/n11`, for capture OR {0.25; 0.5; 1; 2; 4}; OR=1 corresponds to independence in the 2×2 table. Separate dependence, closure/window, case definition, heterogeneity and linkage error. Quantitative scenarios for these factors only when there is an observed parameter; in the others, describe the probable direction and declare the magnitude not identified. HIBP stays outside the ransomware estimand. Do not fit additional multiple-list models.

Positive/negative controls require independent adjudication and a compatible case definition. A posting or the silence of another source does not confirm a control. Without confirmed controls, do not estimate sensitivity/specificity and list the unidentified parameters.
