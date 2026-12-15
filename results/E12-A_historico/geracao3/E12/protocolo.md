# E12 — protocol of the integral population, lineage and comparability

**Version 4.0 — pre-registration of the integral extension.** The target is the complete population of 248,317 scored companies in the frozen NPZ. The previous single-ISIC analysis (104,539; 42.10%) is only an antecedent and does not replace this experiment. The NPZ, M3, H4 and historical results are read-only.

## Population and integrity

Fixed population: all 248,317 rows/refs of `composicao_empresa.npz`, expected SHA-256 `0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20`. Do not exclude empty or multicode from the denominator. Reference strata previously known from the inventory: empty ISIC 11,651, single 104,539, multiple 132,127. Confirm counts/hash before calculations. The single subpopulation reported in E12-A remains only as a historical comparison.

## Pre-registered reconstruction rule

1. Interpret the numeric `ref` of the NPZ as `company_ref`. Use read-only the verified map `legacy_slug_ref.tsv` to confirm coverage/uniqueness; individual slugs/refs do not enter Git.
2. Reproduce `SQL_REFS` (`company_ref → gid`) and `SQL_EMPRESAS` (`gid → isic`) of the producer `private engine repository/ml/impacto_regra_empresa.py` at the private revision. Queries to the registry will be SELECT only, with transaction `default_transaction_read_only=on`; do not print credentials nor individual results.
3. Compare the reconstructed and NPZ ISIC values as sets of codes, splitting by the delimiter actually used by the producer. Ignore order and duplicates; an empty string is an empty set. Record exact textual equality as a diagnostic. Do not infer nor impute codes. Absence of a row, null/empty ISIC, divergence of codes and divergence of representation are separate categories.
4. Before the counterfactual, issue aggregates of coverage and concordance, total and per NPZ stratum (empty/single/multiple), cardinality counts of the reconstruction and causes of divergence. Acceptance criterion: equality of sets in 100% of the 248,317 rows. If there is not 100%, document the observed cause and the exact input that would recover it; do not execute substitute integral results.
5. If and only if the criterion passes, compute the comparability scenarios for the whole universe. Identifiable data and per-company outputs stay exclusively in `<local-path>`; in Git only code, protocol, aggregated results and editorial map.

## Multi-code aggregation and profiles

Use the ISIC resolver and profile tables approved/versioned in the corresponding engine. Expand alphabetical section codes into divisions and resolve each numeric code by the engine rule (class, group, division). For a company with a set of codes C, in each profile/scenario compute **company T_D = maximum of T_D(c), c∈C** and **company θ = minimum of θ(c), c∈C**. Do not choose a dominant code nor use a mean. Report codes without profile/parameter; a company without all the required parameters does not count as estimable in that scenario, and the integral denominator remains visible.

T_D uses the low/central/high scenarios of the engine's revised table (`td_estresse_alto` when `td_alto` is not filled in), without reinterpreting them as a probabilistic distribution or legal deadline. θ is recomputed by the operational formula of the engine: `λ_eff=λ₀_idx×(1+γ_ext×D_ext)`, `γ_ext=0.3`; `μ_rate=1/(2035−2026)`; `θ_base=max(ε,(μ_rate/λ_eff)×4,1)`, `ε=0.05`. θ scenarios are θ_base × {0.5; 1; 2}. These are scenarios, not probabilistic intervals.

## Pre-registered counterfactual

Keep V and E fixed, using the frozen arrays of the NPZ for the M3 estimator specified in the previous execution; do not redo elections/hosts. Formulas: `H(T_D)=1/(1+exp(−0.2197×(2026+T_D−2038)))`; `x=V^1 E^0.5`; `Q=H×V^(θ/(x+θ))×E^(0.5θ/(x+θ))`; `IEQ=100×min(c,m×Q)`. Apply only the documented scale conversion of V/E in the local artifacts. Central base: ε=0.05, m=1.15, c=1.

Cross low/central/high T_D profiles by θ multiplier 0.5/1/2. Conventional classes: [0,20), [20,40), [40,60), [60,80), [80,100]. Measure ranking inversion between pairs strictly ordered in the base and in the scenario, Kendall τ-b, Spearman, ties, proportion/matrix of class change, quantiles of ΔIEQ and effective N per scenario. Univariate sensitivity on the base: floor ε∈{0.01;0.05;0.10}; multiplier m∈{1;1.15;1.30}; cap c∈{0.90;1;1.10}. Inherited descriptive criterion: stability if inversions ≤5% and class changes ≤10% in all T_D/θ scenarios. Failure indicates parametric sensitivity, not economic invalidity.

## Limits of interpretation

The decision efficacy will not be validated using the IEQ as the only reference: report only the stability of ordering/classes under counterfactuals, without claiming prediction of incident, loss, economic risk or regulatory benefit. Explicitly separate companies without ISIC and profile resolution failures. If any population cannot receive parameters, its integral results are not estimable and the single subpopulation is not extrapolated.

## Restrictions and steps

No network collection, GPU, writing to Oracle, alteration of NPZ/M3/H4 or rewriting of historical results. Before concluding, document the regulatory basis of T_D distinguishing textual evidence from conventional choice, with verified references. E12-B/E12-C remain cards only after the investigation of the recovery of the inputs and of non-estimable gaps.
