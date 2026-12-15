# H4: predictive sufficiency of the prismatic slice, learning curve (pre-registration, 2026-12-09, before running)

Question: is the out-of-slice performance of the E estimators limited by the amount of calibration data or by the
model? Approved by the coordinator.

## Slices

Production `panel/ruido_leitura.selecionar_prismatica` (book ch. 8 method: ISIC quota by largest remainders, cells by
decreasing h_c inside each section, seeded sample of the last cell), with only the Cochran size replaced, from the
experiment script: 5,000, 10,000, 19,000, 40,000, 80,000 companies; seeds 20261108 (the current slice at 19,000),
1, 2, 3, 4. REACH takes no part in any selection. Unit: the whole company (all hosts), the Postgres company model
used throughout S2 (book ch. 8 still says registered-domain host; that chapter is to be rewritten).

## Common evaluation set

All companies outside the union of every training slice (all sizes, all seeds) and outside confirmatoria_ids.npy.
The script asserts an empty intersection with every slice and with the confirmatory set.

## Models (company = max over hosts, tau floor 1e-4)

* M3 form: 21 values + one not-read indicator per acquisition group, L2 (intercept and tau free), lambda by 5-fold
  CV deviance inside each slice (grid 1e-5..1e-1, 9 values); every size x every seed (25 fits). The frozen M3 is not
  touched.
* Bagging (M1 form): 30 bootstrap resamples of the slice, backward+forward selection by in-resample AIC, 3 starts,
  mean of probabilities; every size, seed 20261108 only (5 runs).
Standardisation: per slice, from the slice (as in S2).

## Measures

Per slice: companies, hosts, positives. On the common set: deviance (total and per company), AUC, decile
calibration; paired M3 - bagging per size (seed 20261108); paired deviance against the 19,000 slice for each model;
across seeds (M3) mean and SD of the deviance. Coefficient stability: SD across seeds of the M3 standardised
weights; SD across the 30 bagging members (zeros where not selected).

## Interpretation limits (fixed now)

The slice method adds cells in decreasing h_c, so a larger slice also changes its h_c and cell composition; gains
are not attributed to sample size alone. A flattening of the curve is not proof of an architectural ceiling.
Reading: both curves still falling at 80k -> data-limited within this range; M3 - bagging shrinking with size ->
the bagging gain behaves like variance reduction; both flat with a constant gap -> consistent with a model limit,
not proof of it.
