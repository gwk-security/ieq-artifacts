# IEQ E model, S2 closing: what was tried (2026-12-09)

Handoff summary for an outside reviewer. Every number is from a JSON in this directory; scripts in `ml/`.
Branch `closing-version` (the base selection/bagging work is already on `main`, PR #33).

## Problem

Predict, per company, whether it appears in REACH (incident registry, any date) from externally collected
security signals of all its domains (21 signals in the catalogue). Analogy used by the operator: fission-track
thermochronology annealing models — fit on a reference subset ("prismatic slice"), judge the model by how well it
**extrapolates** to the rest. A model is good if it predicts the companies it was not fitted on.

* Slice: 19,000 companies, 187 positives (0.98%). Held-out base: 265,188 companies, 3,599 positives (1.357%).
* Criterion (b): predictive deviance -2 lnL of the slice-fitted model on the held-out base (lower is better), AUC,
  decile calibration. Paired differences are per-company deviance differences with company-level SE.
* E model (ML_fechamento.py): domain score = linear in standardised signals + one no-read indicator per read group;
  company logit = b0 + tau * log-mean-exp(domain score / tau) (soft worst-domain, MIL max rule); Bernoulli on REACH.

## Attempts and results (held-out deviance; intercept only = 38,437)

| # | model | how chosen | held-out deviance | AUC | file |
|---|---|---|---:|---:|---|
| 1 | single best set, 11 signals | search over 2,240 sets **by held-out deviance** (held-out used to choose: optimistic) | 36,313 | 0.711 | selecao.json |
| 2 | best set by slice AIC (9 signals) | slice only | 37,891 | 0.691 | selecao.json |
| 3 | best set by slice BIC (2 signals) | slice only | 37,072 | 0.664 | selecao.json |
| 4 | bagging: 30 bootstrap resamples of the slice, each selects by in-resample AIC, mean of probabilities (21 distinct signals, ~12 per member) | slice only | 36,185 | 0.716 | agregado.json |
| 5 | "majority set": 13 signals chosen in >= 50% of the resamples, refitted as one model | slice only | 37,389 | 0.687 | maioria.json |
| 6 | random forest, all 21 signals, hyperparameters by 5-fold CV in the slice | slice only | 36,033 | 0.721 | random_forest.json |
| 7 | forest with top-k signals (k = 8, 11, 15, 21), per-k CV tuning in the slice, 10 seeds | slice only | 36,200 / 36,129 / 36,156 / 36,036 | | rf_k_sementes.json |

Paired comparisons (difference ± total SE, company + seed):
* forest 21 − bagging: −149 ± 70 (2.1σ). forest 8 / 11 / 15 − bagging: +15 ± 80, −57 ± 74, −29 ± 74.
* forest 8 / 11 / 15 − forest 21: +164 ± 37 (4.5σ), +93 ± 31 (3.0σ), +120 ± 23 (5.3σ).
* forest 21 − single best 11-set: −281 ± 84. Majority 13-set − single best: +1,076 ± 132.

Forest features per company: for each signal max, min, mean over read domains and the read fraction (−1 if
unread), plus log(number of domains). Top impurity importances: cert_expiracao, autenticacao_email,
blast_radius_infra_publico, cert_san_count, ocsp_stapling_ausente, dominio_expiracao.

## Other checks

* Calibration: models predict ~1.10–1.12% mean vs 1.357% observed. Counting noise alone 11.6σ; adding the level
  uncertainty of weights fitted on 187 positives ~2.8σ (upper bound). Ratio observed/predicted ~1.2–1.3 across
  deciles: a level (intercept) shift, consistent with slice prevalence 0.98% vs 1.357% outside.
* Independence (independencia.txt, for the 13-set of attempt 5, not the final set): mean Spearman 0.016, first
  factor 12.5% of variance, 6 eigenvalues > 1. Signals are nearly independent; no single latent factor.

## Open doubts (not resolved)

1. Selection leakage: attempt 1 used the held-out base to choose among 2,240 sets; only attempts 2–7 are clean.
2. Attempt 5 failing: frequency over AIC-selected resamples is not a coherent set; AIC in the slice already
   extrapolated badly (attempt 2).
3. Does the forest reward the number of signals through size/coverage? Each signal also brings its read fraction,
   and log(n domains) is a feature; size alone gives held-out AUC 0.589 (risco.json). The E model passed a size test;
   the forest did not get one. Proposed: forest with size + read fractions only; forests 8 vs 21 without them.
4. Impurity importance favours continuous high-cardinality features; the top-k order may be wrong (15 worse than
   11). Proposed: permutation importance in the slice.
5. cert_expiracao (top importance) depends on the collection date; possible date leakage. Proposed: forest without it.
6. Practical relevance: 21 vs 8 is 0.45% of the deviance (AUC 0.721 vs 0.715). No forest beats the bagged E model
   beyond 2.1σ.
