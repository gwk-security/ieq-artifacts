# E04 — Pre-registered protocol

**State:** pre-registration closed before the simulation. **Scope:** exploratory model, without calibration or collection. No data of H, M3, H4 or historical result will be altered or reanalyzed.

## Question and unit

How does cryptographic migration of future traffic differ from the removal or demonstrable invalidation of already intercepted copies? Unit: one intercepted ciphertext copy; counts are normalized in copies per year of reference flow, not population estimates.

## Model to be executed

For each intercepted cohort, record copies useful to the adversary (`A`), copies demonstrably cryptographically invalidated by a mechanism distinct from the migration of the flow (`M`), copies whose retention by the adversary has ended (`D`) and age. Migration reduces only the interceptable fraction of the new flow. The residual stock `R_H(t)` is the sum of the still useful copies with age less than the exploratory horizon `H`; it is neither a probability of break nor a monetary value. See the formal definitions in `modelo.md`.

## Scenarios and ranges (hypotheses, not data)

Deterministic integration by cohorts on CPU, step `dt=0.01` year, duration `T=30` years and reference gross flow `λ=1` copy/year. Fraction of migrated future traffic `p ∈ {0, 0.5, 0.9}`; rate of termination of adversarial retention `δ ∈ {0, 0.05, 0.5}` year⁻¹; independent rate of proven invalidation `κ ∈ {0, 0.05, 0.5}` year⁻¹; confidentiality horizon `H ∈ {5, 10, 20}` years; hypothetical arrival of breaking capability `Tq ∈ {5, 15, 25}` years. They are exploratory grids to reveal dependencies, not forecasts nor empirical intervals.

Pre-fixed controls: (A) reference `p=δ=κ=0`; (B) isolated migration (`p>0, δ=κ=0`); (C) isolated termination of retention (`δ>0, p=κ=0`); (D) isolated separate invalidation (`κ>0, p=δ=0`); (E) combined mechanisms. Grid cases are variations of the controls.

## Metrics and acceptance criteria

Save, for each scenario and time, `A`, `M`, `D`, `R_H`, accumulated intercepted flow and mass balance. Before interpreting, require: (1) non-negative states and flows; (2) balance `intercepted = A+M+D` up to numerical tolerance; (3) `p` only alters the new intercepted flow; (4) in B, the trajectory of a cohort intercepted before activating migration remains identical to the reference, while the input and the accumulated future interceptions fall; with `δ=κ=0`, the initial stock does not fall; (5) `δ` transfers A/M to D and `κ` transfers A to M; (6) null rates reproduce the controls; (7) halving `dt` changes the final metrics by less than 1% or the discrepancy is reported. Equilibrium will be verified analytically in the stationary flow model, not inferred from a finite window.

## Analysis and reproducibility

No sampling, fitting, statistical inference, GPU, network or company data. Code and CSVs versioned in `E04/simulacoes/`; deterministic CPU execution. Comparisons are descriptive differences relative to the corresponding control. Do not extrapolate the hypothetical values to real incidents. The analysis begins only after this file is committed.

## Gaps for empirical estimation

The central inventory `INVENTARIO.md`, read before any search, documents IEQ data on TLS/PQC posture and identity/registration, but not observations about intercepted copies. It does not list: rate/curve of elimination or termination of retention by the adversary; distribution of the retention time of copies; verifiable rate of invalidation of already captured ciphertext; distribution of the confidentiality horizon by data class; nor date/distribution of the arrival of quantum capability able to break the relevant schemes. These data would require operational definition, coverage, provenance and uncertainty; they will not be searched for in this task.
