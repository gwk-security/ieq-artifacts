# E02 — independent validation of the aggregator against REACH records

**Disposition: partial; comparative validity not testable with the observed registry.** The linkage was recovered and quantified. The population provides 5,749 companies with a recorded positive, but there is no confirmed negative status for the other companies nor a validated censoring/coverage model. The pre-registered binary validation metrics are not identifiable. The numbers below are an aggregated diagnostic of the position of the cases in the scores, not validation nor selection of the function.

## Protocol, population and source

The protocol was frozen before the comparative calculations in `0bcb49d`; the rule for records without a date was clarified before the comparison in `c4ca04e`. The NPZ was verified by SHA-256 `0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20`. Population: 248,317 unique companies (`ref`) and finite V/E from `max_ieq__m3`. `ref` is `company_ref`; the population linkage is described in the central inventory, section 7. In the registry, `observed_companies` has 284,188 bijective `gwk_id`–`company_ref` pairs; this bridge links the two incident tables to the population without exposing identifiers in the repository.

Only schema metadata and aggregates/rows grouped by `company_ref` were queried, in a Postgres session with `SET default_transaction_read_only = on` as the first statement and only SELECT. The target is the presence of at least one record in the snapshot (2026-12-12), in the union of `reach_v1` and `public_incidents`. The count deduplicates by company; it does not sum records. No common risk window was imposed: the NPZ does not contain an individual date of acquisition of V/E. There are five rows without a publication date among the cases of the population; they were kept as positives without a date. For dated records linked to the population, the interval goes from 2010-05-17 to 2026-12-08.

| Observed coverage | Companies |
|---|---:|
| NPZ population | 248,317 |
| At least one linked positive record | 5,749 |
| Present in `reach_v1` | 3,676 |
| Present in `public_incidents` | 5,749 |
| Present in both sources | 3,676 |

The 5,749/248,317 (2.32%) is the fraction with a record, **not prevalence or incidence**: the remaining denominator contains censored cases and possibly undetected cases. `public_incidents` aggregates several public sources. `reach_v1` covers 3,676 of the positive companies of the population; its records are included in the target as pre-registered.

## Comparison of scores against observed cases

Only frozen V/E were used, without using IEQ or Q as reference, training or criterion. The operational product is `V E^0.5`; the alternatives are the equal-weight arithmetic mean, minimum, equal-weight harmonic and equal-weight CES on the pre-fixed grid of ρ. For each positive company, I computed the mean percentile (ties receive midrank) of its score against the distribution of that score in the 248,317 companies. 95% CIs and paired differences against the product come from a bootstrap of 2,000 positive companies (seed 20261212).

| Family / parameter | Mean percentile of the cases [95% CI] | Paired difference vs product [95% CI] |
|---|---:|---:|
| Product `a=1,b=0.5` | 0.6383 [0.6305; 0.6452] | reference |
| Additive, `w=0.5` | 0.6383 [0.6312; 0.6454] | 0.0000 [0.0000; 0.0000] |
| Minimum | 0.6351 [0.6276; 0.6420] | −0.0032 [−0.0094; 0.0031] |
| Harmonic, `w=0.5` | 0.6491 [0.6423; 0.6557] | +0.0108 [+0.0091; +0.0124] |
| CES, `ρ=−4` | 0.6518 [0.6448; 0.6586] | +0.0135 [+0.0083; +0.0187] |
| CES, `ρ=−2` | 0.6558 [0.6485; 0.6629] | +0.0175 [+0.0142; +0.0212] |
| CES, `ρ=−1` | 0.6491 [0.6422; 0.6562] | +0.0108 [+0.0091; +0.0124] |
| CES, `ρ=−0.5` | 0.6431 [0.6359; 0.6502] | +0.0048 [+0.0041; +0.0055] |
| CES, `ρ=0` (geometric) | 0.6389 [0.6317; 0.6462] | +0.0006 [+0.0005; +0.0007] |
| CES, `ρ=0.5` | 0.6383 [0.6311; 0.6454] | +0.000001 [+0.000001; +0.000002] |
| CES, `ρ=1` | 0.6383 [0.6309; 0.6456] | +0.0000 [0.0000; 0.0000] |
| CES, `ρ=2` | 0.6383 [0.6310; 0.6452] | +0.0000 [0.0000; 0.0000] |

These percentiles use the whole set as the reference for the distribution of the predictors, but do not compare positives to negatives. Significant bootstrap differences only show that the families place the same cases in different positions in the score distribution. They do not demonstrate discrimination of damage. The bootstrap describes variation among observed positive companies, without correcting selection or reporting bias.

**Deviance, AUC, Brier and calibration:** not estimable. Treating absence of a row as `Y=0` would fabricate controls; there are no follow-up dates per company for a censoring model. Therefore, there was no legitimate binary cross-validation nor application of the deviance non-inferiority threshold frozen in the protocol. I do not select a family by REACH.

## Registry bias and what remains not testable

The target measures published/detected damage and its chance of entering the sources; registration may depend on sector, size, jurisdiction, surveillance, notoriety, source coverage and entity–incident matching. In addition, the records span different years and the NPZ does not contain the date on which V/E was measured for each company. The reconstruction of the key closes the technical linkage, but does not prove complete follow-up nor absence of bias. Thus, the comparison of families as predictors of true risk is invalid with these data. The study also cannot decide whether any formula represents joint exposure, protective efficacy, causality or phenomenological validity. What remains defensible is the count of linked positives and the description of where their scores fall in the frozen set.

## Mathematical coherence, separate from validity

For positive inputs, `V E^0.5` increases with both, equals zero in the limit if either input equals zero, has constant elasticities 1 and 0.5 and degree of homogeneity 1.5. This expresses strict complementarity and a ratio-dependent trade-off; it is not invariant to a common change of scale. The additive mean has degree 1 and allows linear compensation, keeping a positive score when one input is zero and the other is not. The minimum represents a rigid bottleneck: increasing the non-limiting factor does not change the score. The harmonic is increasing and penalizes the smaller factor without the kink of the minimum. CES parametrizes substitution: ρ=0 is geometric, ρ=1 weighted additive, negative ρ approximates bottleneck behavior and positive values tolerate more substitution. They are distinct mathematical hypotheses; internal coherence does not confirm which one describes the observed damage.

## Artifacts, privacy and execution

Code: `E02/analisar.py`, read-only extraction: `E02/extrair_vinculos.sql`. Versioned output: `E02/saidas/analise_agregada.json`. The grouped table with `company_ref` and all intermediate data are only in `<local-path>` (permission 700 on the directory and 600 on the file); nothing with identity was added to Git. Execution: `<local-path> E02/analisar.py`.
