# Sensitivities and the role of E

## Scope and inputs

This analysis studies the `max_ieq__m3` company winners in the frozen population of 248,317 companies. The NPZ remains outside git; its SHA-256 is recorded in `resultados/analise.json`. The fixed operational parameters read from the public IEQ priors are \(a=1\), \(b=0.5\), \(\epsilon=0.05\), and \(m=1.15\). No operational parameter or score rule is changed here. All counterfactuals are analysis only. The old comparison is `eleicao_r__sobol`.

The data contain 2 V levels, 69 cells under the specified \(V\times H(0.01)\times\theta_{\mathrm{op}}(0.01)\) definition, and no values at or below either V or E floor. The complete distributions, by V and sector, are in `resultados/analise.json`; figures are adjacent PNG and PDF files.

## Derivatives and publication resolution

For the operational expression, let

\[
 x'=(V')^a(E')^b,\qquad g=\frac{\theta_{\mathrm{op}}}{x'+\theta_{\mathrm{op}}},\qquad Q=H'(x')^g.
\]

Since \(d g/d\ln x=-\theta_{\mathrm{op}} x/(x+\theta_{\mathrm{op}})^2\),

\[
\frac{\partial\ln Q}{\partial\ln x'}
=g+\ln(x')\frac{d g}{d\ln x'}
=g\left(1-\frac{x'\ln x'}{x'+\theta_{\mathrm{op}}}\right).
\]

By the chain rule, the operational Q elasticities are

\[
\varepsilon_E=b g\left(1-\frac{x'\ln x'}{x'+\theta_{\mathrm{op}}}\right),\quad
\varepsilon_V=a g\left(1-\frac{x'\ln x'}{x'+\theta_{\mathrm{op}}}\right),\quad
\varepsilon_H=1,\quad
\varepsilon_{\theta_{\mathrm{op}}}=\frac{\theta_{\mathrm{op}} x'\ln x'}{(x'+\theta_{\mathrm{op}})^2}.
\]

These are elasticities of the **operational Q**, not of the phenomenological probability \(P_{HNDL}=H x_s/(x_s+\theta_{\mathrm{struct}})\), where \(x_s=V^aE^b\) and \(\theta_{\mathrm{struct}}=\mu/\lambda_0\) is the structural ratio. The structural probability and operational Q use distinct ratios. The frozen data contain no active V or E floors, so the prior unfloored calculations and the explicitly floored S2 expression coincide on this population. The exported analysis JSON retains legacy field names `theta` and `eps_theta`; in this analysis they denote the operational parameter \(\theta_{\mathrm{op}}\) and its elasticity. At an active E floor, its derivative is zero; at an active V floor, its derivative is zero. The data have zero companies at either floor. On a deterministic sample of 1,000 companies, central log-space finite differences gave maximum relative errors \(7.38\times10^{-10}\) for E, \(3.81\times10^{-10}\) for V, \(1.48\times10^{-9}\) for theta, and \(1.93\times10^{-10}\) for H.

For the uncapped, unrounded IEQ map, elasticity equals the corresponding Q elasticity when \(1.15Q<1\), and is zero at/above the cap \(1.15Q\ge1\). The frozen S2 research score additionally rounds to 0.1 IEQ point, so its realized response is a step function. A local linear resolution calculation uses

\[
\left|\frac{\Delta E}{E}\right|\approx
\frac{\Delta IEQ}{100(1.15Q)\varepsilon_E}.
\]

Among uncapped companies, for 0.1 IEQ point the median required relative E change is 0.490% (p10 0.418%, p90 0.988%); for 1 point it is 4.900% (p10 4.182%, p90 9.882%). These are local differential estimates, not exact threshold-crossing distances through the rounding steps. The per-company values are summarized in the JSON output.

## Population role of E

The full quantile arrays of \(\varepsilon_E,\varepsilon_V,\varepsilon_\theta_{\mathrm{op}}\), both overall and for every observed V-level/sector combination, are machine-readable in `resultados/analise.json`. For E, the population median elasticity is 0.2741 (p10 0.2138, p90 0.4962); medians by V are 0.4873 at V=0.35 and 0.2555 at V=1. (Corrected on 2026-12-10: an earlier version of this paragraph transcribed values that do not match `resultados/analise.json`; the JSON is authoritative.) The cap fraction is 3.714%; V-floor fraction, E-floor fraction, and union of active floors are all 0%.

The six complementary quantities below answer different questions and should not be read as interchangeable estimates of one “importance” score.

### 1. Marginal variance share

Definition: ordinary one-predictor \(R^2=\mathrm{corr}(Q,Z)^2\) across companies, separately for \(Z=E,V,H\). Results: E 0.000086, V 0.4834, H 0.4344. E has almost no *marginal* association across the whole population, where V and H differ substantially and covary with score.

### 2. Conditional E share

Definition: within each exact cell \(V\times\mathrm{round}(100H)\times\mathrm{round}(100\theta_{\mathrm{op}})\), fit a separate least-squares slope of Q on E with a cell intercept; divide the pooled within-cell variance reduction by total within-cell Q variance. Result: \(R^2=0.9675\). This measures within-cell association and is not a population marginal share.

### 3. Shared variance allocation

Definition: commonality/Shapley \(R^2\) decomposition for groups \(\{V,H,\theta_{\mathrm{op}},E\}\). Predictors are V level, H and theta rounded to 0.01, and E assigned to 20 equal-frequency bins. For each subset, use its weighted cell-mean predictor to calculate \(R^2\); average each group's incremental \(R^2\) over all subset orders. Full grouped cell means explain (R^2=0.99959). Shapley shares: V 0.5191, H 0.3442, theta 0.1133, E 0.0231. The allocation of shared structure depends on the declared binning and is descriptive, not causal.

### 4. Mathematical sensitivity

Definition: the analytic operational Q elasticities derived above, with IEQ cap and floors handled separately. Median \(\varepsilon_E=0.2741\), \(\varepsilon_V=0.5481\), and \(\varepsilon_\theta_{\mathrm{op}}=-0.1526\) (values from `resultados/analise.json`; corrected on 2026-12-10). (These are Q sensitivities, not variance shares.) The operational cap covers 3.714% of companies, for which the IEQ elasticity is zero.

### 5. Discriminating capacity inside cells

Definition: within \(V\times H(0.01)\times\theta_{\mathrm{op}}(0.01)\) cells, calculate the company-count-weighted fraction in cells whose IEQ IQR is at least 5 points; also report cell IQR and p90–p10 distributions. This share is 81.37%. Cell IQR median is 5.90 points (p10 1.60, p90 7.84); cell p90–p10 median is 11.40 points. Kendall tau-b between E and IEQ, pooled over within-cell pairs, is 0.99205. There are 959,702,219 within-cell company pairs with different one-decimal S2 research IEQ, out of 1,029,015,180 within-cell pairs. In a cell, V, H and theta are fixed, so a different IEQ orders a pair that the fixed V/H baseline ties; the pair count measures this E-associated separation, not independent pairwise causal effects.

### 6. Host-fixed counterfactual

Definition: replace each winner's E with the median E of its \(V\times H(0.01)\times\theta_{\mathrm{op}}(0.01)\) cell, hold that winning host's V, H and theta fixed, then recalculate Q and rounded IEQ under the S2 scoring specification. Median IEQ change is 0.0 points; mean +0.0261; p10 −5.7, p25 −2.9, p75 +2.8, p90 +5.8. IEQ decreases for 49.49%, increases for 49.49%, and is unchanged for 1.02%. The median E replacement is a 0% change; p10 −27.05%, p90 +34.30% relative to original E. Winner E quantiles by V: for V=0.35, p10 0.2778, median 0.3769, p90 0.4960; for V=1, p10 0.2324, median 0.3107, p90 0.4364.

Only the winning host is stored, so a company-level counterfactual with host re-election cannot be computed from this NPZ. Under the max-IEQ rule, lowering E for the winner can only reduce company IEQ as far as the second-best host score; therefore the host-fixed decrease is an upper bound on the company decrease. Increasing E for the current winner gives the exact company increase, because no other host can overtake its increased score.

## Pre-registered confirmatory criterion 2

The registered criterion is evaluated separately on half A (even position in sorted `ref`) and half B (odd). In each half, cells hold V level, H rounded to 0.01 and theta rounded to 0.01; qualifying cells have IEQ IQR at least 5 points; the reported share is the fraction of that half's companies in qualifying cells.

> E is a distinct, useful dimension if, holding V level, H (to 0.01) and θ (to 0.01) fixed, the interquartile range of IEQ across companies is ≥ 5 IEQ points (50× the 0.1 publication resolution) in cells that together hold ≥ 50% of the scored companies, on both halves.

Half A: 81.50%, **PASS** (threshold ≥50%). Half B: 81.22%, **PASS** (threshold ≥50%). The machine-readable pass/fail record is `resultados/confirmatorio_criterio2.json`.

## Old-configuration comparison

The same headline calculations for `eleicao_r__sobol` give cap 4.890%; no active floors; marginal \(R^2\) E 0.000634, V 0.4916, H 0.4326; conditional within-cell E \(R^2=0.9650\); Shapley E share 0.0193 (full grouped \(R^2=0.99940\)); cell-IQR≥5 company share 61.47%, median cell IQR 5.00; within-cell Kendall tau-b 0.98851; 948,283,371 of 1,029,015,180 within-cell pairs have different IEQ. The host-fixed median IEQ change is 0.0, mean −0.0073, with p10 −5.2 and p90 +5.0. Median local E changes for 0.1/1 IEQ point are 0.496%/4.961%. Full old distributions and counterfactual quantiles are in `resultados/analise.json`.

## Limits

The NPZ has company winners but not the other eligible hosts, so it cannot identify company-level re-election effects. The 20-bin Shapley allocation depends on that declared E discretization. The within-cell E association is not a causal effect. The finite-difference check samples 1,000 companies. Relative E resolution numbers use a local derivative and do not invert the rounded score exactly. SciPy was not present in the locked environment; Kendall tau-b and ranks were computed by the script with NumPy-based pair counting. All calculations ran on CPU, one process, under the 2 GB systemd memory scope. Figures and numbers are generated by `analisar.py`.
