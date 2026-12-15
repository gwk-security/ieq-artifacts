# E04 — Dynamic model of intercepted ciphertext

## Scope and semantics

The object is the copy that the adversary obtained, not the file that the legitimate custodian re-encrypts. A protocol migration can protect future traffic; it does not retroactively transform bytes that have already been copied. Therefore, three events are distinct:

* `A(t)`: intercepted copies still useful to the adversary;
* `M(t)`: copies that remain in adversarial possession, but were rendered useless by an effective and verifiable cryptographic migration/revocation that also invalidates that captured copy; mere migration of the service or re-encryption of a copy under legitimate control does not satisfy the definition;
* `D(t)`: copies whose adversarial retention has ended, by discard or loss. This is an accounting terminal state, not something that the organization can observe or cause remotely on an already exfiltrated copy.

`R_H(t)` is the part of `A` whose age is within the confidentiality horizon `H`, still potentially valuable. The model does not presume that an age greater than H causes a break: it is a value-horizon convention. A hypothetical breaking capability may arrive at `Tq`; then the relevant stock `R_H` after that date is `R_H(t)` for `t≥Tq`. `Tq` and `H` are not estimated by the available data.

## Flows and equations

Let `λ(t)≥0` be the flow of copies that are candidates for interception per unit of time and `p(t)∈[0,1]` the fraction of the future flow protected by migration. The effective arrival into the intercepted stock is `F(t)=λ(t)(1-p(t))`. Let `κ≥0` be the rate of effective cryptographic invalidation of already captured copies, distinct from the migration of the new flow; `δ≥0` the rate of termination of adversarial retention, applied to the useful copies and to those already invalidated. The aggregated model is:

\[
\dot A=F-(\kappa+\delta)A,\qquad
\dot M=\kappa A-\delta M,\qquad
\dot D=\delta(A+M).
\]

Non-negative initial conditions. `D` is a terminal accumulator. The total intercepted flow satisfies `N=A+M+D`, `\dot N=F`; hence `N(t)=N(0)+\int_0^t F(s)ds`. When `λ,p,κ,δ` are constant, write `γ=κ+δ` and `F=λ(1-p)`.

To represent the horizon without approximating it by a rate, cohorts are tracked. A cohort of age `a` has useful mass `A_0e^{-γa}`; its mass in `M` is the convolution of the transfer `κA` with retention `δ`. `R_H(t)=\int_{\max(0,t-H)}^t F(s)e^{-γ(t-s)}ds` (plus the eligible initial contribution). Thus, `R_H` counts the useful copies intercepted in the last H years. Do not confuse this stock with probability of break or expectation of damage.

## Demonstrable properties

**Non-negativity.** The transition matrix between active states `(A,M)` has non-negative off-diagonal entries: `\begin{pmatrix}-(κ+δ)&0\\κ&-δ\end{pmatrix}`. With `F≥0`, its semigroup preserves the non-negative cone; equivalently, at `A=0`, `\dot A=F≥0`; at `M=0`, `\dot M=κA≥0`; and `\dot D=δ(A+M)≥0`. Therefore the states remain non-negative.

**Balance.** Summing the equations, `\dot A+\dot M+\dot D=F`. The transfer `κA` only exchanges `A` for `M`; `δ` only exchanges active state for `D`. There is no hidden algebraic loss.

**Migration does not reduce the existing intercepted stock.** Compare a future flow without migration and another with any `p(t)`, under the same `κ,δ` and the same initial stock. The useful solution is

\[
A(t)=A(0)e^{-γt}+\int_0^t λ(s)(1-p(s))e^{-γ(t-s)}ds.
\]

`p` appears only in the future input term; therefore the initial condition term is identical. In particular, if `κ=δ=0`, `A(t)=A(0)+\int_0^t λ(s)(1-p(s))ds`: the already intercepted stock `A(0)` never decreases by migration, although the future increment is smaller. To isolate the operational statement: if after `t₀` there are no new interceptions (`λ=0`) and there is no elimination/invalidation (`κ=δ=0`), `\dot A=0` for any value of migration; `A(t)=A(t₀)`. If `κ` or `δ` are positive, any reduction results from these terms, not from `p`.

**Stationary equilibrium.** For constant `λ,p,κ,δ` and `δ>0`, the active subsystem has a unique equilibrium

\[
A^*=\frac{λ(1-p)}{κ+δ},\qquad M^*=\frac{κλ(1-p)}{δ(κ+δ)}.
\]

The eigenvalues are `-(κ+δ)` and `-δ`, both negative. The terminal flow at equilibrium is `\dot D^*=δ(A^*+M^*)=F`, while `D` grows without limit when `F>0`; hence the complete system with accumulator `D` has no finite equilibrium, but the active compartments do. For `δ=0`, if `κ>0`, `A→F/κ` and `M` grows linearly (`\dot M→F`); if also `κ=0`, `A` grows linearly. There is no finite active equilibrium in these cases with `F>0`. If `F=0`, the limit results follow directly from the equations.

**Analytical sensitivity of the equilibrium.** For `δ>0`, `\partial A^*/\partial p=-λ/(κ+δ)≤0`, `\partial A^*/\partial κ=-F/(κ+δ)^2≤0`, `\partial A^*/\partial δ=-F/(κ+δ)^2≤0`. For the compartment `M`, `\partial M^*/\partial p=-κλ/[δ(κ+δ)]≤0`, `\partial M^*/\partial κ=F/(κ+δ)^2≥0`, and `\partial M^*/\partial δ=-κF(κ+2δ)/[δ^2(κ+δ)^2]≤0`. The derivative with respect to `p` is a sensitivity of the new flow. It does not imply a reduction of the initial stock: at any finite time, the difference between two migration policies is only the integral of the difference of the subsequent flows, convolved by the decay `e^{-γ(t-s)}`.

For constant flow, `R_H^*=F(1-e^{-γH})/γ` if `γ>0`, and `R_H^*=FH` if `γ=0`. The derivative in `p` is `-λ(1-e^{-γH})/γ≤0`; this quantifies the reduction of the residual by smaller future input, keeping parameters and initial conditions equal. `H` controls the counted window, not a physical discard rate.

## Limits of interpretation

The mathematical results are conditional on the definitions and constant or specified rates. Migration only reduces future exposure under the hypothesis that the fraction `p` actually ceases to be interceptable. `κ` and `δ` have no empirical estimates in this work. Effective cryptographic uselessness of an already copied copy requires proof of the mechanism, and loss/discard on the legitimate side does not prove that the adversarial copy disappeared. The model does not predict when there will be quantum capability nor the probability of break.
