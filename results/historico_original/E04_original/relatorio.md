# E04 — Cryptographic migration and already intercepted copies

## Result

The model separates the future flow from the already captured adversarial stock. Migration `p` reduces the arrival `F=λ(1-p)` of new intercepted copies. The initial condition term `A(0)e^{-(κ+δ)t}` does not depend on `p`; without input, elimination (`δ`) or proven invalidation (`κ`), an already captured copy remains in the useful stock. Therefore migration alone does not reduce previously intercepted copies. This result follows directly from the solution of the equation, not from empirical data.

`M` represents copies still retained, but demonstrably without cryptographic usefulness by a separate mechanism; migrating a protocol or re-encrypting a copy under legitimate control does not demonstrate that the adversary lost their old copy. `D` records the hypothetical end of the adversarial retention and also is not equivalent to the local discard of data. `R_H` counts still useful copies with age within the defined horizon; it is residual stock, not probability of break.

## Demonstrations

The equations preserve non-negativity and the balance of copies. For constant flow and rates, the active subsystem has a unique equilibrium when `δ>0`, although the terminal accumulator `D` keeps growing. When `δ=0` and there is positive flow, there is no finite equilibrium for the whole active stock. The analytical sensitivities show that more migration, invalidation or termination of retention reduce `A*`, under the hypotheses of the model. The complete protocol and derivation are in [modelo.md](modelo.md) and [protocolo.md](protocolo.md).

## Exploratory simulation

The protocol was pre-registered and committed before the simulation (`private revision`, corrected before running in `0435756`). CPU grid: 243 combinations of `p`, `δ`, `κ`, horizon H and arrival Tq; parameters are exploratory hypotheses. The execution reported zero numerical balance in all scenarios, non-negative states and maximum refinement discrepancy from `dt=0.01` to `0.005` of `7.68×10⁻⁵` (0.0077%) in the final state metrics.

Some cases illustrate the mechanisms: the reference without rates results in 30 useful copies at the end of 30 years; migration of 90% of the future flow results in 3 useful intercepted copies, without altering any old cohort; with `δ=0.5` and without migration/invalidation, the useful stock converges to 2 copies per year of normalized flow, and the copies leave to `D`; with `κ=0.5`, `δ=0`, the useful stock converges to 2 and the remainder is transferred to `M`, but `M` grows without limit. Values are results of the simulation of hypotheses, not measurements.

## Evidence, hypotheses and gaps

Demonstrated: algebraic properties conditional on the equations, the difference between reducing future input and removing past stock, and the numerical behavior of the grid. Hypotheses: constant flow, fraction of traffic effectively protected, constant rates, counting of copies as equivalent units and operational definition of the horizon. Operational efficacy of PQC, real adversarial retention, economic value, or quantum break date are not estimated.

The central inventory `INVENTARIO.md` was read before searches. It describes signals of cryptographic/TLS readiness, population and sources of the panel; it does not contain: rate or curve of elimination/loss of copies in adversarial possession; distribution of the retention time; mechanism and verified rate of invalidation of already copied ciphertext; confidentiality horizon by data class; nor temporal arrival of quantum capability able to break the pertinent schemes. It also does not offer interception observations that calibrate `λ` or `p`. No additional search or collection was done.

No change was made to H, M3, H4 or historical results. No bibliographic references are needed for the own mathematical demonstrations; no citations were invented.

## Independent review


## Disposition

Result: theoretical model and reproducible exploratory simulation, without empirical calibration. Use as a conceptual distinction; do not use the parameters or scenarios as a forecast of real risk. The disposition for any empirical claim is **not estimable with the current inventory**.
