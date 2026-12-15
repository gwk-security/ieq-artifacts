# S2 closing, round 2: L2-regularised single linear estimator (pre-registration, 2026-12-09, before running)

Round 1 (PREREGISTRO_FECHAMENTO.md, result recorded revision): M2 (mean of bagging coefficients) failed all three
conditions. The coordinator opened this round to test one hypothesis: part of the bagging gain comes from variance
reduction, and L2 regularisation can recover it while keeping one linear S per host.

## Model M3

S_h = sum_k w_k x_hk + sum_g v_g m_hg (21 free-sign standardised values, one not-read indicator per acquisition group);
company logit = alpha + tau * log-mean-exp(S_h / tau) over all hosts of the company (registered domain and
subdomains); tau free with the same floor 1e-4 as the S2 model (it reached the floor in S2, i.e. the max).
Objective: mean Bernoulli negative log-likelihood on the slice + lambda * (sum w_k^2 + sum v_g^2); intercept and tau
not penalised. Fitted by the same exact Newton as ML_fechamento.py, starts zero and apex, best penalised objective kept.

lambda: grid 1e-5 ... 1e-1 (9 log-spaced values), chosen by 5-fold CV deviance inside the slice (folds by company,
stratified, seed 20261209). Then refitted on the whole slice with the chosen lambda.

Deviation from the request, declared: the standardisation (mean and scale of each column) is the one of the whole
slice, computed without labels, not recomputed inside each fold.

## Measure and rule

Same development part, same paired deviance and SE as round 1; M3 uses its own fitted probability (no extra level
calibration). Accepted if: D(M3)-D(M1) <= sigma; D(M3)-D(M0a) <= -2 sigma and D(M3)-D(M0b) <= -2 sigma;
D(M0b)-D(M3) >= 0.9 [D(M0b)-D(M1)] (M0b is the better M0 in round 1).

## After

If M3 passes it is the candidate to freeze; otherwise M0b is the candidate (coordinator's decision after round 1).
The frozen candidate is evaluated once on the confirmatory set (same declared caveat). Bagging stays as the
performance reference.
