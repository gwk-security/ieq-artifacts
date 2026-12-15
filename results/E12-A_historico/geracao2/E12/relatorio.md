# E12 — population-level lineage, comparability and counterfactual (aggregate report)

Status: **partial**. Reconstruction and counterfactual were run under the pre-registered protocol (private revision, v4.0, committed before any calculation). The regulatory grounding of T_D is **not** done in this report (see Open items). No per-company data is in this repository.

## 1. Frozen input and integrity

- NPZ `composicao_empresa.npz`, SHA-256 `0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20` (matches the protocol).
- Population: 248,317 rows. Strata by NPZ ISIC field: empty 11,651; single code 104,539; multiple codes 132,127. These match the counts registered in the protocol.
- Restricted map (`legacy_slug_ref`): 284,188 valid rows, 0 malformed, 0 duplicate refs, 0 duplicate slugs; all 248,317 NPZ refs present, 0 missing.

## 2. ISIC reconstruction acceptance (criterion: set equality in 100% of rows)

| Stratum (NPZ) | n | Set equal | Text equal | Missing/ambiguous registry row | Set mismatch |
|---|---:|---:|---:|---:|---:|
| empty | 11,651 | 11,651 | 11,651 | 0 | 0 |
| single | 104,539 | 104,539 | 104,539 | 0 | 0 |
| multiple | 132,127 | 132,127 | 132,127 | 0 | 0 |
| **total** | **248,317** | **248,317 (100%)** | **248,317** | **0** | **0** |

Acceptance: **met (100%)**. Every reference has exactly one registry row. There are no divergences by cause to report.

## 3. Estimability of the integral population

- Estimable under the full parameter set: 236,630 (95.3% of 248,317).
- Not estimable: 11,687 = 11,651 with no ISIC + 36 multi-code companies with incomplete T_D profiles.
- Distinct sectors with estimable companies: 14. Coverage by sector is very uneven (for example, `cloud` 23; `default` 21,954; `industria_critica` 52,819).
- Multi-code companies: 132,091 of 132,127 are estimable under the rule T_D = max, θ = min.

## 4. Counterfactual (V and E fixed; T_D and θ varied; base ε=0.05, m=1.15, c=1)

Base classes (n = 236,630): [0,20): 7,262; [20,40): 35,848; [40,60): 46,973; [60,80): 44,684; [80,100]: 101,863.

Scenario results, comparing each scenario with the base (pairs strictly ordered in both):

| Scenario | Inversions | Kendall τ-b | Spearman ρ | Class change |
|---|---:|---:|---:|---:|
| T_D low, θ×0.5 | 21.49% | 0.570 | 0.735 | 95.1% |
| T_D low, θ×1 | 20.23% | 0.595 | 0.766 | 96.5% |
| T_D low, θ×2 | 19.51% | 0.609 | 0.786 | 96.7% |
| T_D central, θ×0.5 | 1.88% | 0.947 | 0.993 | 32.7% |
| T_D central, θ×1 (base) | 0.00% | 1.000 | 1.000 | 0.0% |
| T_D central, θ×2 | 1.73% | 0.965 | 0.997 | 34.5% |
| T_D high, θ×0.5 | 13.76% | 0.668 | 0.810 | 51.5% |
| T_D high, θ×1 | 16.53% | 0.668 | 0.816 | 36.7% |
| T_D high, θ×2 | 17.47% | 0.650 | 0.805 | 41.4% |

Univariate sensitivity (on the base):

| Parameter | Inversions | Kendall τ-b | Class change |
|---|---:|---:|---:|
| floor (piso) ε = 0.01 / 0.05 / 0.10 | 0% | 1.000 | 0% |
| multiplier m = 1.00 | 0% | 0.999 | 39.9% |
| multiplier m = 1.15 (base) | 0% | 1.000 | 0% |
| multiplier m = 1.30 | 0% | 0.965 | 24.1% |
| cap c = 0.90 | 0% | 0.974 | 0% |
| cap c = 1.00 (base) | 0% | 1.000 | 0% |
| cap c = 1.10 | 0% | 0.999 | 0% |

## 5. Descriptive stability criterion (pre-registered)

The criterion is inversions ≤ 5% and class changes ≤ 10% in all T_D/θ scenarios. **It is not met.** All eight non-base T_D/θ scenarios fail it: inversions range from 1.88% to 21.49%, and class changes range from 32.7% to 96.7%. In the univariate sensitivity, the multiplier fails the class criterion (m = 1.00: 39.9%; m = 1.30: 24.1%). The floor and the cap show no class change but leave ranking stable.

Under the protocol this is a finding of parametric sensitivity. It is not a finding that the index is economically invalid, and it is not a prediction of incidents, losses or regulatory benefit.

## 6. What this report does not establish

- It does not use the IEQ as the reference for effectiveness.
- It does not validate the decision utility of the index.
- It does not establish a regulatory basis for T_D. The T_D profiles come from the engine's revised table, as the protocol specifies. The run did not verify external regulatory references.
- It does not extend the 104,539-company single-code analysis to the population as a result. The integral run replaces it.

## 7. Open items

1. Regulatory grounding of T_D: separate textual evidence from convention, with verified references. Not done here.
2. Verify the profile tables used against the engine version, and state that version.
3. Coverage gaps by sector (for example, `cloud`, 23 estimable companies) should be stated before any comparability claim.
4. E12-B and E12-C remain as cards pending the investigation of the missing inputs.
5. Scope of the `-47` worktree (LINHAGEM, `b7ff06cd…`): not decided here.

## Reproducibility

Code: `E12/analisar_integral.py`. Aggregate outputs (SHA-256):

- `E12/saidas/auditoria_linhagem.json` — `b358adfe7e566366b5cc4cae9d1c4786a436b6b664132c8227f46772bed6eb1e`
- `E12/saidas/resultados_integral.json` — `c16b8b882e25c7fd8a286fd374c5da9cc13228e9f3608d628fb2a84931e8892a`
- `E12/saidas/resumo_integral.csv` — `1074424d0eb2cb521717172bbb2d923d162a413cd8e464d9c13d30e52762b1c5`
- `E12/analisar_integral.py` — `f46c25145b894ea018fb8d95693358425b28c677dc2a91e16fd75fc97f880d01`
