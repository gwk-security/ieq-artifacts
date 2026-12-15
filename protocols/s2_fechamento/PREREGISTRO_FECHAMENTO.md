# S2 closing test: pre-registration (2026-12-09, written before running)

Decided by the project coordinator, after review by an outside model; recorded before any of these models is fitted
or evaluated.

## Question

Can the predictive information of the bagged E model be kept in a single linear estimator per host, aggregated by the
maximum over all hosts of the company (registered domain and subdomains, Postgres company model, no host election),
compatible with the IEQ structure (H, V, E; book ch. 1)?

## Models

* M0a: production weights (scan/signals_v2_calibrado.yaml, Etapa 8 Sobol total-effect, E = sum w_i * x_i over read
  signals), per host; company = max over its hosts.
* M0b: the book ch. 5 / ch. 7 estimator form `l` (21 free-sign values + one not-read indicator per acquisition group,
  least squares), refitted on the calibration slice at host level; company = max over its hosts.
* M1: bagged E, mean of the probabilities of the 30 members fitted on the slice (agregado.json).
* M2: mean of the 30 members' coefficients (zero where a member did not select a signal or group; mean over all 30),
  one linear S per host; company = max over its hosts.

M0a, M0b and M2 get the same level calibration fitted on the slice only: logit p = alpha + beta * S_company.

## Data and measure

Fit: calibration slice only (19,000 companies, 187 positives). Measure: development part of the held-out base
(215,188 companies, 2,922 positives; confirmatoria_ids.npy excluded). Primary: predictive deviance -2 lnL, paired per
company, company-level SE. Secondary: AUC. Also reported: mean over companies of
[mean_r max_h S_rh - max_h mean_r S_rh] (Jensen gap of moving the max inside the mean).

## Acceptance rule (all three)

Let D be the development deviance, M0* the better (lower D) of M0a and M0b, and sigma the paired SE.
1. D(M2) - D(M1) <= sigma(M2, M1)
2. D(M2) - D(M0a) <= -2 sigma(M2, M0a) and D(M2) - D(M0b) <= -2 sigma(M2, M0b)
3. D(M0*) - D(M2) >= 0.9 [D(M0*) - D(M1)], applied only if M1 beats M0*.
The 90% is an operational tolerance chosen by the coordinator, not a scientific threshold.

## After

If M2 passes: freeze coefficients, L, U and clamp; evaluate once on the confirmatory set; document in the book with
the rewrite of chapters 5 and 9 for the company model. If it fails: the decision returns to the coordinator; no new
model family in this round.

## Confirmatory set

confirmatoria_ids.npy (50,000 held-out companies, seed 20261210). It was part of the 265,188-company held-out base
used in every comparison before the identification test (selection, bagging, forests). It fitted no weight but
informed method decisions; it is reserved since the identification test (recorded revision), not since the start. The
report states this. A fully independent validation needs new data with the frozen model.
