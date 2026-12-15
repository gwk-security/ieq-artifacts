# E12-A — extension of the counterfactual pre-registration

This extension complements, without rewriting, `E12/protocolo.md` of the commit
`private source revision`. It was fixed before executing
any counterfactual IEQ calculation. The target remains the 248,317 rows
of the frozen NPZ; the ISIC lineage has already satisfied 100% equality of sets.

## Source and resolution of the profiles

Use exclusively the tables versioned in the `private source omitted` at the
private revision (panel 2026-S2):

* `<private-source-path>`,
  SHA-256 `5061f16a78d1c86f606837e4adf1a52f29ae21c52d7d06ffe05622556068cb2b`;
* `<private-source-path>`,
  SHA-256 `f93ee5d42984a4579d0f9668988acd5081929936222b3a67faa034979d488a3c`;
* `<private-source-path>`, SHA-256
  `18b645efc5a0b001fda5852cfd0690eb579011651e405631e50cb2d271ee2cc6`.

Resolve codes exactly as `<private-source-path>` in this revision:
a section letter expands to the corresponding divisions in the ISIC Rev. 4 structure;
a numeric code looks for the most specific profile in the prefixes of 4, 3 and 2
digits. `T_D` per scenario is the maximum over resolved profiles with a horizon;
empty `td_alto` uses `td_estresse_alto`. θ per profile comes from `lambda0_idx` and
`d_ext` of the table, by the operational formula already frozen in `protocolo.md`;
per company, use the minimum of θ among all resolved profiles, including those
without a horizon. Do not impute parameters to codes without a profile. A company is
jointly estimable only when all codes resolve and there is at
least one horizon and one θ; the integral denominator and reasons for exclusion will
always be reported.

## Comparisons and decomposition

Use `max_ieq__m3__V` and `max_ieq__m3__E` of the NPZ, without redoing election/hosts.
Reconstruct `x=V·sqrt(E)`, H and Q by the formula of the pre-registration; continuous IEQ is
`100·min(c,m·Q)`. Compare the central counterfactual (central T_D and base θ) with
`max_ieq__m3__IEQ` as the frozen reference, without calling this difference a causal
effect. Cross low/high T_D with θ multiplier 0.5/1/2.

To separate components, in addition to the combined scenario, compute single-factor
diagnostics: (a) only T_D per profile, keeping the original θ of the NPZ; (b) only
θ per profile, keeping the original H of the NPZ. The effect of multi-code aggregation is
measured in the estimable records by comparing the parameters obtained from the complete set
of codes with those obtained only from the first code in the order
preserved in the ISIC field. This comparison is diagnostic of the aggregation rule;
it does not represent a validated main activity. All other arrays and
parameters remain equal in each contrast.

Ranking: inversions are pairs strictly ordered in the reference whose order
is inverted; report the fraction over strictly ordered pairs, Kendall τ-b,
Spearman and ties. Bands are `[0,20)`, `[20,40)`, `[40,60)`, `[60,80)`,
`[80,100]`. Report proportion and transition matrix, quantiles of ΔIEQ and estimable
N. Univariate sensitivities of the central scenario use θ floor
`{0.01;0.05;0.10}`, multiplier `{1;1.15;1.30}` and cap `{0.90;1;1.10}`.

## Sectors and uncertainty

Sector for stratification means the ISIC Rev. 4 section of the structure table,
not the legacy prior `setor` of the NPZ. A company belongs to each section
represented by its codes; therefore sections with multi-membership are not
independent. Per section, report estimable/population, ranking inversion and
band change. 95% percentile CI by bootstrap of companies, with
resampling with replacement within the section, 1,000 replicates and deterministic
seed `120126`; compute the metrics in each replicate. Report the
eligible denominators and do not interpret the CIs as parameter uncertainty.

The horizons are conventional judgments about adversarial persistence, not
probabilistic estimates nor universal legal deadlines. θ results from
categorical analogies of attack rate and external dependence, not from measurements
per sector. The circularity is evaluated explicitly: this exercise tests the
internal sensitivity of the IEQ and uses the same inputs that structure the index;
it does not validate economic risk, incident or regulatory efficacy.
