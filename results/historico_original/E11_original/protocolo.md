# E11 — pre-registered protocol

**Date:** 2026-12-12. **Question:** which informational limits of the observables can be estimated from the frozen H4 artifacts, and which remain unidentifiable? **Scope:** retrospective analysis of versioned files; no H4/M3 fitting, collection, bootstrap or GPU.

## Hypotheses, estimands and criteria fixed before the analysis

1. For the binary REACH target (Y), the mutual information (I(X;Y)=H(Y)-H(Y\mid X)) will only be point-estimated if there is a defensible estimator of the true conditional. The log-loss of a predictor (q) will be decomposed as (CE(q)=H(Y\mid X)+E_X KL(p\Vert q)). Thus, (H(Y)-CE(q)) will be labeled log-score gain and, under representative evaluation, a lower bound of MI, never an identified estimate of MI.
2. The upper bound that the data allow reporting without presuming (q=p) is the trivial bound (I(X;Y)\le H(Y)). A non-trivial bound will only be accepted if it can be derived from a justifiable lower bound for (H(Y\mid X)), without confusing the error rate of a particular classifier with Bayes error. Otherwise it will be declared unidentifiable. The marginal entropy will have an analytical 95% binomial CI (delta/Wilson, method indicated in the code); no bootstrap.
3. Sampling limitation: use only the five M3 executions already frozen per size for mean, dispersion and 95% t CI between seeds at each N. These CIs describe the variation of the H4 executions, not population error. Bagging has one external execution per N; its 30 members will not be treated as replicates.
4. Estimator limitation: compare losses of M3 and bagging and fit (L(N)=L_\infty+A N^{-\alpha}), (A\ge0,\alpha>0), to the saved losses. Report non-bootstrap CIs of nonlinear regression and numerical sensitivity/identifiability. Any (L_\infty) is an extrapolated asymptote of this fitting family, not an informational ceiling. An unstable CI or degenerate fit will be reported as not estimable, without imposing a plateau.
5. Instrument: verify frozen evidence of E08/repeatability; distinguish it from instrumental error on the joint (X) and its effect on (I(X;Y)). Absence of sample/variable correspondence prevents quantitative decomposition.
6. Reference: verify frozen evidence of E06/REACH. Treat the label as a retrospective and imperfect record; no conclusion about real risk will be transferred without independent validation.

## Data, procedures and provenance

Use the H4 files preserved in the consolidation `77d7d21` (31 entries, SHA256SUMS already checked; artifacts per N/seed), the curve and its table present in the consolidation `9a13f69`, plus local results of E08/E06 strictly when identified by provenance. Check integrity again before the analytical reading. Extract only already saved metrics. For each N, report (n), number of positives, prevalence, (H(Y)), cross-entropy in bits (deviance/(2n ln 2)), gain (H(Y)-CE(q)), CI between seeds for M3 and no external CI for bagging.

The power curve will be fitted separately per estimator family. Use nonlinear regression and a parametric covariance approximation (without resampling), record convergence, residuals, CI of (L_\infty,A,\alpha), and flag that the five N, few degrees of freedom, dependence through a common test and changes in the composition of the slices make the nominal CI fragile. Compare families without causal attribution. H4 changes composition together with N.

## Prior disposition and self-criticism

I will only declare a demonstrated informational limit if observables, valid target, stable curve/external CI and separation of sampling error, estimator family, instrumental repeatability and reference error are all sustained. Otherwise: partial disposition, ceiling not demonstrated. Do not assume plateau or saturation. The report will explicitly distinguish: observed limit of the series, model asymptote, log-loss limit, trivial upper bound and information about real risk. Gaps will generate a list of future data/experiments, without imputation.
