# E03 — sensitivity and identifiability of the structural exponents

**Disposition: partial.** The descriptive sensitivity (E03-A) was executed on the frozen population. Statistical identification (E03-B) is inaccessible with the available data, as demonstrated by the complete inventory of the NPZ: there are predictors and components of the IEQ itself, but no independent outcome of HNDL exposure/damage. The required reference is specified, without collection, in [cartao_pendente.md](cartao_pendente.md).

## 1. Algebraic result

For `V,E>0`, write `S(a,b)=V^a E^b`. For any `c>0`,

`S(ca,cb) = V^(ca) E^(cb) = (V^a E^b)^c`.

The function `x ↦ x^c` is strictly increasing on positive scores; therefore it preserves order and ties. Hence, a ranking does not identify the common scale of `(a,b)`. For `b>0`,

`log S = b[(a/b) log V + log E]`,

and the order depends only on `a/b`. Thus, the ratio `a/b` is the only combination that the ranking could constrain; not even it is necessarily identified at a single point, because the order inequalities can admit an interval. When `b=0`, the ranking depends only on V (if `a>0`); `(0,0)` ties the whole population. This result is algebraic; it does not estimate the exponents.

## 2. E03-A — sensitivity surface

The frozen SHA-256 `0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20` was verified. The population was `max_ieq__m3`, the arrays `V` and `E`, one observation per `ref`: 248,317 companies; all have finite and positive values. The pre-registered grid has 8 × 8 = 64 points, with reference `(1,0.5)`. There was no sampling, bootstrap or statistical inference.

The point `(0,0)` is degenerate: all companies are tied; inversion and Kendall are not defined. In the other 63 points, 41 satisfy the pre-registered criterion of very stable ranking (inversions ≤1%, `tau-b ≥0.98`); 19 present material change (inversions >5% or `tau-b <0.90`), and 3 fall between the criteria. In the fixed percentile bands, 42/64 points change band in ≤1% of the companies, 20/64 in >5% and 2/64 fall between these limits. The thresholds are descriptive conventions of the protocol.

At the reference, the single critical host is `ref=276931`. In 49/63 non-degenerate points the maximum stays the same; in 14/63 it changes. For `(a=0,b>0)`, which ranks only by E, 28.71% of the strictly ordered pairs are inverted, `tau-b=0.4258`, 47.38% of the companies change band, the p95 of the percentile displacement is 66.53 points and the critical host becomes `ref=135993`. These results describe instability under this direction of the grid, not an optimal choice of exponents.

There is also a broad region of stability in the observed ranking: `(0.5;0.25)`, `(0.75;0.375)`, `(1;0.375)`, `(1.25;0.5)` and `(1.5;0.5)` keep the base ranking, without band changes and without percentile displacement. The set contains distinct ratios `a/b` (for example, 2 and 3) with the same ranking; therefore, in this population and grid, not even the ratio is uniquely determined by the ranking. The correct general statement is that only the ratio can matter for the ranking, not that the current data estimate it.

As a supplementary exploratory measure, not pre-registered, we computed for each pair of companies the difference between their percentile changes and counted pairs with a change of separation >5 points. This fraction ranges from 0 to 90.25% in the grid (90.25% at `(0,0)`). The protocol explains why this reading of stability between pairs was added after the first execution; it does not alter the pre-registered criteria. The CSV also keeps the originally pre-registered measure of the proportion of pairs with percentile distance >5 points within each ranking.

## 3. E03-B — why the NPZ does not identify exponents

The full inventory in `resultados/inventario_npz.json` lists `ref`, the categories `isic` and `setor`, and the IEQ signals/scores `IEQ,Q,H,theta,x,V,E` in four configurations. Each array has 248,317 positions. There is no array with HNDL outcome, damage, observed exposure or independent external reference. `ref` is an identifier; `isic` and `setor` are categorical metadata; `E`, `V` and the other fields are components/scores of the model. The NPZ does not offer an independent response aligned by company against which to form a likelihood, calibration error or fitting criterion for `(a,b)`. Trying to fit the exponents to the scores built with these same signals would be circular; REACH is a reference of the signal E, not an outcome of HNDL exposure. No parameter was fitted.

For experimental identification, an independent and paired reference of HNDL exposure/damage would be needed, in addition to V and E measured before the outcome window, with provenance, uncertainty, coverage, independent variation of the predictors and independent validation. The card lists minimum requirements and remains pending, without execution.

## 4. Final classification

- **`a=1`: phenomenological convention.** There is no independent outcome to estimate it; the ranking does not identify the common scale.
- **`b=0.5`: phenomenological convention.** Same limitation; it is not estimable separately from the scale factor of `a` by the ranking.
- **`a/b`: the only ordinally relevant direction, but not identifiable as a single value in this analysis.** The grid contains distinct ratios with the same ranking, and there is no independent reference ranking.

Therefore, `a=1,b=0.5` are parametrization choices to compose the IEQ; they are not experimental estimates in this dataset. The surface shows sensitivity; it does not validate physical adequacy nor establish optimal values.

## Reproducibility and artifacts

- Protocol committed before computing the surface: `private revision`; pre-analysis amendments and note on the exploratory measure: `8df25a8`, `a58cd9a`.
- Code: `analisar_e03.py`, `kendall.cpp`; exhaustive verification of small counts: `verificar_algoritmo.py`.
- Outputs: `resultados/resumo.json`, `resultados/superficie.csv` (64 combinations), `resultados/transicoes_faixas.csv`, `resultados/inventario_npz.json`.
- Execution: `uv run --with-requirements requirements.lock.txt python E03/analisar_e03.py`.
- Verification: `uv run --with-requirements requirements.lock.txt python E03/verificar_algoritmo.py`.
