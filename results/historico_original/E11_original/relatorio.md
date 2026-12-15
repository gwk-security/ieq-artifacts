# E11 — informational limit of the observables

**Disposition: partial; informational limit not demonstrated.** In the frozen artifacts, the models extract an apparent log-score gain over the REACH label. We did not identify (I(X;Y)) of the IEQ observables nor a ceiling on real risk. The analysis was CPU over already existing outputs; it did not restart nor alter H4/M3, did not use GPU, did not collect data and did not run bootstrap.

## Estimand and quantitative limits

For (Y\in\{0,1\}), (I(X;Y)=H(Y)-H(Y\mid X)). For a prediction (q(Y\mid X)), the population log-loss in bits satisfies

\[
CE(q)=H(Y\mid X)+E_X\{D_{KL}(p(Y\mid X)\Vert q(Y\mid X))\}.
\]

The KL term mixes inadequacy of the family, estimation error and miscalibration. Hence (H(Y)-CE(q)) is not an identified estimate of MI: under a representative test, it is a lower bound for MI; it may also reflect a difference of prevalence/design. Without (q=p) or another strong hypothesis, CE does not provide a non-trivial upper bound of MI. Fano's inequality for classification error provides an upper bound for the conditional entropy and therefore a lower bound for MI, not an upper bound. The only direct upper bound sustained here is (I(X;Y)\le H(Y)).

In the common H4 evaluation there were 138,614 companies and 2,155 positive REACH labels. (\hat p=0.01555), (H_{plug-in}(Y)=0.11565) bit/company (transformed Wilson binomial CI: 0.11181–0.11961). Therefore, the corresponding interval for the trivial upper bound of MI is 0.11181–0.11961 bit/company; this limits the information about **this observed Y**, not about the real event.

| Fit and training N | CE, bits/company (mean; 95% CI between seeds) | (H_{plug-in}-CE), bits/company (95% CI between seeds) |
|---|---:|---:|
| M3, 5,000 | 0.11153 (0.11046–0.11260) | 0.00412 (0.00305–0.00519) |
| M3, 10,000 | 0.11141 (0.11081–0.11200) | 0.00424 (0.00364–0.00484) |
| M3, 19,000 | 0.11080 (0.10969–0.11191) | 0.00485 (0.00374–0.00596) |
| M3, 40,000 | 0.11087 (0.11061–0.11113) | 0.00478 (0.00452–0.00503) |
| M3, 80,000 | 0.11042 (0.11016–0.11068) | 0.00523 (0.00497–0.00548) |

The intervals are Student t over the five H4 seeds, conditional on the single common evaluation base. They do not incorporate population/test uncertainty nor the dependence between sizes. The gains in the table are log-score comparisons with the constant marginal predictor, not demonstrated “recovered bits of information”. Bagging obtained (H_{plug-in}-CE=0.00607; 0.00545; 0.00558; 0.00645; 0.00694) at the five N, but has only one external execution per size and has no CI between executions.

## Learning curve and limit (L_\infty)

We fitted (L(N)=L_\infty + A N^{-\alpha}) separately to M3 and bagging, in log-loss per company. The code uses a deterministic grid search for (\alpha), least squares for (L_\infty,A) and nominal Gauss–Newton/t intervals, without resampling. In M3, the exploratory fit was (L_\infty=0.1023) bit, nominal 95% CI ([-0.1962;0.4008]); (A=0.01361), CI ([-0.2444;0.2716]); (\alpha=0.0455), CI ([-1.5204;1.6114]). The intervals do not sustain (A\ge0,\alpha>0) and cross impossible regions for a limiting loss. Thus, (L_\infty) **is not identified in a defensible way** in this range.

For bagging, the optimum of the grid fell at the lower allowed bound for (\alpha) (0.0005), generated (L_\infty=-0.6937), nominal CI ([-11856.7;11855.3]), and (\alpha) CI ([-7.379;7.380]). The fit is degenerate and does not estimate an asymptote. Even if there were a stable fit, (L_\infty) would be an asymptote of this class/model, evaluation and distribution, never a demonstrated informational ceiling. The curves do not show a plateau: the M3 CE falls from 40k to 80k by 0.000450 bit/company; bagging falls 0.000485. The result does not separate an increase of N from a change in the composition of the slices.

The CIs of the curve are nominal under iid residual noise. For M3 they use 25 values summarized in 5 groups of N, not independent errors of the population; for bagging there are only five points. Dependence by seed/test set, variable composition, 2 residual degrees in bagging, finite grid and the operational alteration of H4 at 80k make these CIs inadequate as population uncertainty. They serve to show the fragility of the extrapolator, not to certify the asymptote.

## Separation of the limitations

- **Sampling:** the five M3 seeds per N give dispersion between fits of this protocol. The prismatic selection adds cells by (h_c), changing (X)'s composition together with (N); the seeds do not represent independent samples of all the populations. H4 reports improvement between 40k and 80k, not saturation. The 30 internal members of each bagging are components of one execution and not external replicates.
- **Estimator family:** the log-losses of M3 and bagging differ; the difference is comparative, since form, selection, regularization and fitting differ. The gain is not attributed causally to the sample or to the architecture. The power fit is unstable. There is no independent evaluation of a family that approximates (p(Y\mid X)).
- **Instrument / E08:** the existing repeatability evidence covers 793 companies with test–retest pairs, not the H4 base linked observable to observable. There is heterogeneous variation: for example, state change of 81.0% for RDAP, kappa 0.6126 for QUIC support, and kappa 0.653 for HTTP headers; several TLS/PQC fields are more repeatable. This proves that component repeatability is not uniform, but does not allow subtracting noise nor correcting (I(X;Y)) of H4. They are different studies and units.
- **Reference / E06:** H4 predicts presence of a retrospective REACH record; in the H4 set, 2,155/138,614 (1.55%) are positive. The reading-information documentation uses another extraction (177,157 domains, 2,732 records) and records that the reading state is also associated with REACH. REACH is a partial, temporal and coverage-dependent record; the label is not a complete observation of incident, future risk nor error-free truth. The entropy and the log-loss here quantify only this label.

## Unidentifiable and evidence needed

We did not identify (H(Y\mid X)), true MI, Bayes error, real-risk ceiling, the share of error attributable to sampling versus family versus instrument versus reference, generalization to other periods/populations or correction of the REACH target. The central inventory also records the absence of the ref→company map in the composition NPZ and full archive data still incomplete; this prevents additional individual linkage from those artifacts.

To separate the components, there are missing probabilistic predictions per company and external training/test replicates with controlled composition, a representative and temporally aligned evaluation, audited incident targets and quantified reference coverage, multiple flexible families with evaluated calibration, crossed repeated readings in the same H4 unit and a known instrumental error design. To infer about real risk, a valid reference for this construct is still missing. No missing value was imputed.

## Self-criticism

We did not presume a plateau nor a ceiling. (H(Y)-CE) is a plug-in difference in a finite sample, and its CI between seeds is not a CI of population MI. The upper bound (H(Y)) is informative only because of the low entropy of the rare REACH, not because of the quality of the observables. The interval of the power fit results from particularly weak residual hypotheses; the invalid bounds and the degenerate bagging case must prevent interpretation as a ceiling. The reuse of the same evaluation leaves paired deltas without available covariance, since the JSONs store aggregated metrics, not per-company losses.

## Reproduction and independent review

Run `python3 E11/analisar_e11.py`. Input: preserved copy of the 30 H4 JSONs and `SHA256SUMS.txt`, checked 31/31, originally in `77d7d21`; the queue log comes from the preservation commit `private revision`. The H4 curve referenced by the requested consolidation `9a13f69` provides context and confirms the series, without replacing the JSONs. CSV/JSON outputs are in `E11/saidas/`.
