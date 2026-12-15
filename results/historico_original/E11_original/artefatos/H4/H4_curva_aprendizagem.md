# H4: learning curve of the prismatic slice (consolidation of the already computed results)

Pre-registration: `estudos/s2_fechamento/dados/PREREGISTRO_H4_CURVA.md` (recorded revision of the private research repository, 2026-12-09, prior to the execution).
No result was recomputed, no experiment was repeated. This synthesis reads only the JSON artifacts and the queue log.

## 1. Integrity of the executions

| Item | Verification | Result |
|---|---|---|
| M3 fits | files `m3_<n>_<seed>.json` | 25/25 present (5 sizes × 5 seeds) |
| Bagging | files `bag_<n>_20261108.json` | 5/5 present, 30 members each |
| Completion | `fila.log` | `FIM` markers after the main pass and after the second pass |
| Common evaluation set | field `b.n`, `b.positivos` in all 30 files | identical: 138,614 companies, 2,155 positives |
| Slices | `empresas_fatia` in each file | 5,000 / 10,000 / 19,000 / 40,000 / 80,000, as in the pre-registration |
| Seed of the current slice | `m3_19000_20261108`, `bag_19000_20261108` | 19,000 companies, 160,223 hosts, 187 positives |

### VRAM failures and recovery
- In the main pass, **the five M3 fits of 80,000 companies failed** due to lack of GPU memory (`torch.OutOfMemoryError`, lines 34–95 of `fila.log`). No partial result from these failures is used.
- The five fits were redone in the "SEGUNDA PASSADA" (second pass) (`fila.log`, lines 258–264). All five finished and generated files.
- The bagging of 80,000 companies did not fail; it was executed in the main pass (`bag_80000_20261108.json`).

### Operational processing change (80,000 companies)
- Commit **private revision** (`private engine repository`, 2026-12-09 20:56:40, branch `s2-fechamento-e`): "build the slice Hessian products in chunks (GPU memory on 80k slices); curve: smaller Newton batch on 40k+".
- Change in `ml/ML_fechamento.py`: the Hessian product per slice is now assembled in blocks of 50,000 rows, with the same float32 values according to the comment of the commit itself; in `ml/s2_curva.py`, the Newton batch is smaller for 40,000 companies or more.
- The commit does not alter the objective function, the stopping criterion, the seed, the evaluation set nor the preprocessing. **This is the statement of the commit; it was not verified numerically here.** Pending verification: compare the values of `lnL` and `desvio` of a small fit before and after private revision (without running a new experiment; it can be done by the reviewer).
- Fits prior to private revision: M3 of 5,000, 10,000, 19,000 and 40,000 (files from 2026-12-09 20:37–20:55). Later fits: M3 of 80,000 (2026-12-10 07:02–07:13). The bagging of 40,000 has a file from 2026-12-10 01:00 and must be checked in the launch records to know which version of the code it used.
- SHA-256 hashes of `fila.log` and of all 30 JSONs: `SHA256SUMS.txt` in this folder (artifacts copied into `artefatos/`; script `consolidar.py`, output in `saida_consolidacao.txt`).

## 2. Individual M3 fits (5 seeds per size)

The values below come from `m3_<n>_<seed>.json`, field `b`, over the common set. "Seed 20261108" is the fit of the current slice.

| n (companies) | AUC seed 20261108 | Mean AUC (5) | AUC SD | AUC min–max | Mean deviance | Deviance SD |
|---|---|---|---|---|---|---|
| 5,000 | 0.7063 | 0.6924 | 0.0094 | 0.6798–0.7063 | 21,431 | 166 |
| 10,000 | 0.7035 | 0.7004 | 0.0049 | 0.6918–0.7035 | 21,408 | 92 |
| 19,000 | 0.6953 | 0.7024 | 0.0057 | 0.6953–0.7079 | 21,292 | 172 |
| 40,000 | 0.7077 | 0.7050 | 0.0028 | 0.7022–0.7082 | 21,305 | 40 |
| 80,000 | 0.7121 | 0.7107 | 0.0024 | 0.7072–0.7133 | 21,218 | 40 |

Reading:
- The **dispersion between M3 seeds falls with the size** in the AUC SD (0.0094 → 0.0024) and in the deviance (166 → 40). This is compatible with smaller sampling variance; it does not prove convergence.
- The λ chosen by cross-validation **varies between seeds** (0.001 to 0.0316 depending on the case). Part of the dispersion comes from the choice of λ, not only from the data.
- **The frozen slice (19,000, seed 20261108) is the one with the lowest AUC among the five seeds of 19,000** (0.6953, against mean 0.7024). This must be recorded when interpreting the frozen M3. It does not justify recalibration nor replacement (see section 6).

## 3. Bagging (one execution per size, seed 20261108)

| n | Bagging AUC | Bagging deviance | Deviance per company |
|---|---|---|---|
| 5,000 | 0.7144 | 21,057 | 0.1519 |
| 10,000 | 0.7133 | 21,176 | 0.1527 |
| 19,000 | 0.7154 | 21,151 | 0.1526 |
| 40,000 | 0.7289 | 20,983 | 0.1514 |
| 80,000 | 0.7308 | 20,889 | 0.1507 |

- Each row is **one** bagging execution with 30 internal resamplings. The resamplings **are not independent external evaluations**; the bagging has no dispersion between seeds in this round, and no confidence interval for the bagging is presented.

## 4. Paired difference bagging − M3 (seed 20261108, same common set)

| n | ΔAUC (bag − M3) | Δdeviance (bag − M3) |
|---|---|---|
| 5,000 | +0.0081 | −149 |
| 10,000 | +0.0098 | −178 |
| 19,000 | +0.0202 | −369 |
| 40,000 | +0.0213 | −328 |
| 80,000 | +0.0186 | −293 |

- The advantage of bagging in AUC and in deviance is **larger from 19,000 companies on** than at 5,000 and 10,000. With one bagging seed per size and five M3 seeds, there is no honest paired standard error for these differences; the pre-registration foresaw "paired deviance" and there is no calculation of it in this synthesis.
- The difference at 19,000 uses the M3 with the lowest-AUC seed of the slice (section 2). Against the mean of the five seeds of 19,000 (AUC 0.7024), the ΔAUC would be of the order of +0.013. It must be presented with both values.

## 5. Marginal gain and stabilization

Mean AUC per size (M3, five seeds; bagging, one execution):

| Transition | Δ AUC M3 (mean) | Δ AUC bagging |
|---|---|---|
| 5,000 → 10,000 | +0.0080 | −0.0010 |
| 10,000 → 19,000 | +0.0020 | +0.0021 |
| 19,000 → 40,000 | +0.0026 | +0.0135 |
| 40,000 → 80,000 | +0.0058 | +0.0018 |

Mean deviance of M3 (five seeds): 21,431 (5,000) → 21,408 (10,000) → 21,292 (19,000) → 21,305 (40,000) → 21,218 (80,000). Bagging deviance: 21,057 → 21,176 → 21,151 → 20,983 → 20,889.

Evidence and non-evidence:
- **There is no demonstrated plateau.** The mean M3 AUC still grows from 40,000 to 80,000 (+0.0058), and the bagging also grows in this transition (+0.0018). The bagging gains a lot from 19,000 to 40,000 (+0.0135) and little from 40,000 to 80,000 (+0.0018); with one execution per size, it is not possible to separate this pattern from noise.
- The mean deviance of M3 falls irregularly: 10,000 → 19,000 improves, 19,000 → 40,000 does not improve; the curve is not monotonic.
- **It is not concluded that the informational limit of the observables was reached.** Small AUC gains are not proof of a model limit nor of a data limit. The reading of the pre-registration holds: both curves still fall at 80,000, which indicates data limitation within the tested range; the difference bagging − M3 being stable with size suggests, but does not prove, a variance gain.
- The change of slice also alters h_c and the composition of cells; gains cannot be attributed only to the sample size (limit of the pre-registration).

## 6. Limitations of the design

1. One bagging per size; five seeds only in M3.
2. The common set (138,614 companies) is the same in all executions, but it is the evaluation population and not an independent sample under the same selection process of the slices.
3. Different code versions between sizes (section 1): equivalence asserted, not verified numerically.
4. GPU failures at 80,000 companies recovered by re-execution of the same fit; the log does not record whether the second pass used the same device. The exact configuration must be checked in the launch arguments.
5. The H4 result is complementary evidence. **It does not authorize** replacement of the frozen M3, alteration of weights nor promotion of an estimator (see project restrictions).

## 7. Destination in the texts

- Monograph, chapter 14 (learning curve section), chapter 15 (sampling scalability and S3 perspectives) and Zenodo S2 report: use tables 2–5 above, with the distinction "original M3 selection experiment" × "complementary H4 investigation".
- Do not treat the bagging resamplings as external evaluations.
- Do not assert a plateau.
