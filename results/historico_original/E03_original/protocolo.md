# E03 — pre-registered protocol

**Version:** 1.0, 2026-12-12. This file must be committed before opening or analyzing the frozen NPZ. The subsequent analysis does not alter historical data, M3, H4 nor frozen populations.

## Questions and hypotheses

1. Which characteristics of the ranking of `S(a,b)=V^a E^b` change in the neighborhood of the structural exponents `a=1, b=0.5`?
2. Do the frozen data contain an independent outcome that allows `a` and `b` to be estimated statistically? The answer will be based on an explicit inventory of arrays/fields and their relations, not inferred from the absence of a presumed name.

H1 (algebraic): for any `c>0`, `S(ca,cb)=S(a,b)^c`, preserving order and ties for positive scores; therefore the ranking identifies at most the ratio `a/b` (when `b != 0`), not the common scale. H2 (empirical): the E03-A surface is only a description of the sensitivity of the frozen population; without an external criterion/outcome it does not estimate true exponents.

## Data and population

Use exclusively `<local-path>`, expected SHA-256 `0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20`. Verify and record the hash before reading. Do not re-execute the historical generators. The unit will be each company identified in the NPZ, once; use the already stored fields that correspond to `V` and `E` and the company identifier, documenting names and dimensions. Analytical inclusion: observations with both signals finite and strictly positive, required for the logarithmic transformation; report count and exclusions. Do not create a substitute population nor use labeled results to filter.

## Pre-fixed E03-A surface

Cartesian grid: `a ∈ {0, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 2}` and `b ∈ {0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 1}`. Central reference: `(1,0.5)`. Compute in log-score `a log(V)+b log(E)` (equivalent for ranking and avoids overflow); `(0,0)` gives a universal tie and will be shown as a degenerate case, without interpretable concordance metrics.

For each point, measure against the reference:

- fraction of pairs inverted relative to the reference ranking, counting only pairs strictly ordered in both rankings; also record pairs tied in either ranking;
- Kendall `tau-b`;
- percentile per company (`100 × (mean_rank − 0.5)/n`, rank 1 = lowest score), mean and 95th percentile of the absolute difference between percentiles, and proportion of pairs of companies whose percentile distance exceeds 5 percentage points;
- band change, using bands determined once by the percentile of the reference score: `[0,50)`, `[50,90)`, `[90,99)`, `[99,100]` (empirical maximum below 100 by the formula above); count changes and the transition matrix;
- identity of the host/company at the maximum, number of maximum identities in a tie and proportion of grids that keep the maximum of the reference.

The metrics will be exact over the included population; without sampling, bootstrap or significance testing. The measures summarize stability; they do not establish external validity. Show the full CSV table and numerical visualization in CSV (without depending on visual judgment).

## Pre-fixed reading criteria

A configuration will be described as **very stable ranking** if inversions ≤1% and `tau-b ≥0.98`; as **material ranking change** if inversions >5% or `tau-b <0.90`; cases between the limits will be intermediate. For band classification, report “small” if ≤1% of the companies change band, “material” if >5%; the others intermediate. For percentiles, report material displacement if the p95 of the absolute difference >5 percentage points. These labels are descriptive conventions of this protocol, not universal scientific thresholds. Critical hosts will be reported as identity and change rate, without qualifying significance.

## E03-B — possibility of statistical identification

Before concluding, inventory all arrays of the NPZ: name, shape, dtype and nature (signals, identifiers, candidate labels/outcomes). Verify whether there is an independent reference variable, measured without derivation from `V`, `E`, IEQ score or operational rule to be validated, and whether there is alignment by company. Describe detectable algebraic dependencies/proxies. If there is no independent outcome, demonstrate that the likelihood/fitting criterion for `a,b` cannot be formed with the data: the observations only provide predictors, without an independent response; any choice of parameters would be an external or circular objective function. Do not optimize exponents against REACH or M3 targets.

If absent, create `cartao_pendente.md` describing the minimum necessary reference: an independent and validated measure of HNDL exposure/damage per unit and temporal window; pairing with V and E measured before the outcome; provenance, instrument, uncertainty and coverage; sufficient sample with independent variation of V and E; censoring rule and treatment of missing values; independent validation set and pre-specified estimation/calibration criterion. The card is a specification, without collection or execution.

## Disposition of parameters

Classify `a` and `b` individually as identifiable, weakly identifiable or convention, justifying by the target. Separate: (i) ranking only, which is invariant to the joint scale, and (ii) calibrated prediction of an independent outcome, absent unless evidence is found in the inventory. Do not call sensitivity estimation. Do not create bibliographic references; every factual reference must point to a local artifact actually inspected.

## Execution record

Only after the commit of this protocol will the hash and the content of the NPZ be verified. Code and outputs will be preserved in `E03/`; no collection, telemetry, traffic, GPU, VPS or production will be used.

## Pre-analysis schema amendment (2026-12-12)

After the initial commit, only the inspection of names, shapes and types of the arrays was done and the frozen documentation of the population was read; no values or rankings of the E03-A surface have been computed yet. The NPZ stores four configurations, each with signals `V` and `E`, and the previous documentation fixes `max_ieq__m3` as the primary population of 248,317 companies. Therefore E03-A will use exclusively the arrays `max_ieq__m3__V` and `max_ieq__m3__E`, identified by `ref`, in line with the frozen population already used in the studies; the other configurations will not be compared nor used for selection. The E03-B inventory will include all arrays, but the sensitivity analysis is restricted to this configuration.

It is also made explicit that an inversion is oriented by the pair in the base ranking and only counts if both points are not tied in both rankings. The band intervals are closed on the left and open on the right, except the last one, which includes the limit 100. Only the ratio `a/b` is a combination that could be constrained by the ranking when `b≠0`; unique identification depends on the variation of the predictors and on the observed comparisons and is not guaranteed. If `b=0`, the direction of the `a` axis is used; at `(0,0)` the ranking is fully tied.

## Post-analysis note: additional measure of percentile pairs

After the first execution of the pre-registered metric `pair_fraction_distance_gt_5pp`, it was found that it summarizes the dispersion of the percentile distances within each ranking, but does not directly measure the stability of the percentile separation of pairs between configurations. To cover this reading of “percentile stability between pairs”, the report also presents, as a non-pre-registered exploratory analysis, the fraction of pairs whose difference between the percentile changes of the two members exceeds 5 percentage points. The new measure does not replace nor reinterpret the pre-registered metric and does not alter classification criteria.
