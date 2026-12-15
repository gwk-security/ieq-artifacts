# Decision after round 2 and the confirmatory protocol (2026-12-09, before opening the confirmatory set)

Round 2 (recorded revision): M3 (L2, lambda = 0.01) FAILED the pre-registered rule as a substitute for bagging (it keeps
42% of the bagging gain; M3-M1 +383 +/- 53). That negative result stands.

Change from the pre-registration, decided by the coordinator: the candidate for the confirmatory set is M3, not M0b.
Reason: among the linear estimators, M3 has the lower development deviance, the primary criterion (M3-M0b -281 +/- 47,
5.9 sigma), keeps one linear S per host and the IEQ structure. Its development AUC is 0.006 lower than M0b
(0.699 vs 0.705), not tested for significance.

## Frozen M3

<private-source-path>: intercept, tau floor, 36 standardised coefficients (21 values, 15 not-read
group indicators), column means and scales of the slice, group definitions. lambda = 0.01. No refit after this commit.

## Confirmatory evaluation (one time)

Set: confirmatoria_ids.npy (50,000 companies; reserved since the identification test, used in earlier held-out
comparisons before it; declared caveat). Only M3 is the candidate; the set is not used to choose between estimators.
Reported: deviance, AUC, decile calibration of M3; paired deviance against the intercept only (slice prevalence),
against M0a (production Sobol) and M0b (book form), as confirmation of the development comparisons, not as selection.
Confirmed if M3 - M0a <= -2 sigma and M3 - intercept <= -2 sigma on the confirmatory set.
