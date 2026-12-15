# E02 — pre-registered external validation protocol

**State:** pre-registration frozen before computing any comparative score against REACH. The population and window below are fixed. It does not alter M3, H4, the NPZ, the registry nor historical results.

## Question, estimand and population

Question: among five functional families applied to the company's technical inputs V and E, is there out-of-sample evidence that any of them orders or discriminates observed REACH damage better than the operational product? The target is **public damage observed in the registry**, not causal efficacy, true risk, occurrence of exploitation in general or validation of the IEQ.

Eligible population: companies with unique `ref` and finite V/E in `max_ieq__m3` of the frozen NPZ (`<local-path>`, SHA-256 `0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20`). The linkage with `company_ref` is by equality of `ref`; the incident mapping uses `registry.observed_companies.gwk_id → company_ref`, checked in the schema, with the NPZ population applied locally. Each company is one unit; duplicate incidents count once for the binary target.

Primary target per company: presence of at least one `reach_v1` or `public_incidents` incident with publication date within the period observed in the registry up to 2026-12-12. The deduplicated union by company is used; missing dates are reported separately and do not receive an invented window. The period is retrospective and is not equivalent to prospective risk. There is no individual identifier or date of the V/E acquisition in the NPZ to impose temporal ordering between predictors and incidents.

## Cases without a record and observation bias

A company without a linked incident is **without an observed record**, not a confirmed negative. The primary analysis keeps this censoring and does not impute `Y=0`. Missing-at-random, universal coverage and perfect registry sensitivity are not assumed. Without confirmed negatives or a defensible coverage/censoring model, population AUC, binomial deviance and calibration are not identifiable. If this condition is confirmed, each family will have validation metrics marked as not estimable; any description of scores among cases will be only descriptive and will not count as validation.

## Frozen families

The inputs are the V and E already stored in the NPZ, without recomputing or using IEQ/Q. Formulas are evaluated in the observed domain [0,1], with numerical clipping `1e-8` only to avoid log/zero denominator:

1. Operational product: `P=V E^0.5` (fixed parameters, without fitting to the target).
2. Additive: `A=(V+E)/2`.
3. Minimum: `M=min(V,E)`.
4. Harmonic: `H=2VE/(V+E)` with zero limit at the origin.
5. Equal-weight CES: `Cρ=[(V^ρ+E^ρ)/2]^(1/ρ)`, pre-fixed grid `ρ ∈ {-4,-2,-1,-0.5,0,0.5,1,2}`; for `ρ=0`, geometric mean. The grid is a sensitivity family, not a single model; ρ is not chosen with REACH.

No family may use `IEQ`, `Q`, the label “winner” (“vencedor”) or any derived field as an efficacy reference or training target. The frozen M3 result serves only to define the population and the supplied V/E inputs.

## Metrics, validation and uncertainty

Plan in case valid controls were to be identified without altering the protocol: five deterministic external folds, clustered by `company_ref`; all calibration or estimation would occur only in training. Report binomial deviance, AUC, Brier score and out-of-sample calibration intercept/slope per family. 95% CIs and paired differences would be obtained by company bootstrap (2,000 replicates, seed 20261212), repeating folds and pipeline in each replicate. Prior decision margin: the product is non-inferior to the best alternative if the upper bound of the 95% CI of the paired deviance difference (product minus alternative, in nats/company) is ≤0.01; AUC and calibration are safeguards, not post-hoc selection. This pipeline is only executed if controls and coverage are sustainable.

With only observed positive cases and censored controls, no disguised binary CV is executed, no AUC against absences is computed and `matches` is not used as severity. As a limited description, linkage coverage, dates and percentiles of the observed score in the cases may be reported; company bootstrap on these percentiles is not a validity CI nor does it allow ranking families by efficacy.

## Disposition and validity rule

A family only receives comparative evidence of validity if the outcome is independent, the temporality is defined, controls have confirmed negative status or a validated censoring/coverage mechanism, and the external comparison clustered by company satisfies the metrics rule above. Otherwise, the disposition is **not testable / comparison invalid due to registry bias**, with the reason and the effectively observable population delimited. REACH will not be the only criterion for selecting the method. Algebraic coherence (monotonicity, complementarity, substitution, homogeneity and boundary behavior) is described separately and does not constitute empirical evidence.

## Integrity and privacy

No network collection, GPU or writing to Postgres. Queries start with `SET default_transaction_read_only = on;` and contain only SELECT. No nominal key, slug, domain or identifiable row will be versioned; all identity data and intermediate output stays in `<local-path>` with restricted permission. Only aggregated results enter Git.

## Addendum on target operationalization (2026-12-12, before the score comparison)

The schema inspection confirmed `reach_v1.first_published_on` and `public_incidents.published_on`; both are dates, but there are public records without a date. The primary binary target becomes **any record** linked in either of the two tables in the local snapshot of 2026-12-12, including records without a date. The aggregated dates table will distinguish records/companies without a date. The interpretable temporal window is limited to the available dates (2010-05-17–2026-12-08, if confirmed in the extraction); it is not presumed that companies outside this window had equivalent follow-up. Cases without a date will not be excluded nor will a timestamp be fabricated. This definition freezes observed presence, not incidence in a comparable risk window.
