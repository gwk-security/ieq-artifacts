# E12-A — Cross-sector counterfactual of the integral population

## Scope and reproduction

The target was the frozen integral population of **248,317 companies** of the NPZ (`max_ieq__m3__*`). Verified SHA-256: `0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20`. The previously reproduced ISIC lineage had equality of sets in **248,317/248,317 rows** and remains outside the calculation of this report. The pre-registration `private revision` is from 2026-12-12 04:44:04 -03:00; the methodological extension was committed as `private revision` before this execution.

The profiles were read from the tables of the panel `private source omitted@private source revision`: revised horizons and θ inputs. Values per profile and hashes are in [mapa-perfis-isic.csv](mapa-perfis-isic.csv). The rule is resolution of the most specific code (4/3/2 digits; a section expands into divisions), maximum of T_D and minimum of θ over the resolved profiles. High T_D uses the stress field when the proposed high is empty.

For each estimable company, V and E were kept fixed; `x=V·sqrt(E)`, H was recomputed with T_D and IEQ with the profile θ. The classes are `[0,20)`, `[20,40)`, `[40,60)`, `[60,80)`, `[80,100]`. The ranking compares the counterfactual with the frozen IEQ; inversions are pairs strictly ordered in the reference that are inverted. The numbers are descriptive and do not validate economic risk.

## Coverage and cross-sector effect

**236,666** companies are estimable (95.31% of the population); **11,651** (4.69%) have no ISIC and remain not estimable. There was no code without a profile nor missing horizon among the resolved codes. Rankings and band changes use only the estimable ones; the integral denominator remains visible.

| Counterfactual vs. frozen IEQ | Inversions | Band change | Spearman | ΔIEQ p05 / median / p95 |
|---|---:|---:|---:|---:|
| central T_D + base θ (N=236,666) | 0.000005% | 0.249719% | 0.999997 | -0.05 / 0.00 / 0.04 |
| low T_D + θ×0.5 (N=236,666) | 21.459031% | 95.142099% | 0.734673 | -74.41 / -49.24 / -9.14 |
| low T_D + θ×1 (N=236,666) | 20.200148% | 96.481117% | 0.766263 | -75.30 / -51.55 / -15.34 |
| low T_D + θ×2 (N=236,666) | 19.472989% | 96.739287% | 0.785917 | -76.34 / -53.74 / -20.20 |
| high T_D + θ×0.5 (N=236,666) | 11.643097% | 51.397328% | 0.810000 | 0.90 / 15.45 / 39.39 |
| high T_D + θ×1 (N=236,666) | 16.415601% | 36.563765% | 0.816227 | 0.00 / 5.26 / 32.90 |
| high T_D + θ×2 (N=236,666) | 17.429054% | 41.397581% | 0.805448 | -10.03 / -2.49 / 26.09 |

In the central scenario, the order and the bands almost do not change. The extreme T_D scenarios change the ordering and the classes in magnitude; the inherited descriptive criterion (≤5% of inversions and ≤10% of changes) is not met in the low/high scenarios. This indicates sensitivity to the horizon, not economic invalidation.

## Results per ISIC section: bootstrap CI

Central comparison against the frozen IEQ. Each company is stratified in the sections identified by its codes; multi-section companies enter each pertinent section, therefore the strata are not independent. 95% percentile CIs, bootstrap with replacement per company, 1,000 replicates and seed 120126. The inversions column is the percentage of pairs strictly ordered in the base; band changes are the percentage of companies.

| ISIC Rev.4 section | N population | N estimable | Inversions % (95% CI) | Band change % (95% CI) |
|---|---:|---:|---:|---:|
| A — Agriculture, forestry and fishing | 3,045 | 3,045 | 0.000000% (0.000000%–0.000000%) | 0.394089% (0.197044%–0.623974%) |
| B — Mining and quarrying | 8,346 | 8,346 | 0.000006% (0.000000%–0.000023%) | 0.179727% (0.095854%–0.275581%) |
| C — Manufacturing | 77,056 | 77,056 | 0.000003% (0.000002%–0.000005%) | 0.340012% (0.302345%–0.385434%) |
| D — Electricity, gas, steam and air conditioning supply | 12,151 | 12,151 | 0.000005% (0.000000%–0.000018%) | 0.189285% (0.115217%–0.263559%) |
| E — Water supply; sewerage, waste management and remediation activities | 7,306 | 7,306 | 0.000008% (0.000000%–0.000034%) | 0.218998% (0.123186%–0.328497%) |
| F — Construction | 12,198 | 12,198 | 0.000003% (0.000000%–0.000012%) | 0.180357% (0.114773%–0.254140%) |
| G — Wholesale and retail trade; repair of motor vehicles and motorcycles | 42,955 | 42,955 | 0.000002% (0.000001%–0.000004%) | 0.446979% (0.384065%–0.509836%) |
| H — Transportation and storage | 1,555 | 1,555 | 0.000000% (0.000000%–0.000000%) | 0.192926% (0.000000%–0.450161%) |
| I — Accommodation and food service activities | 13,998 | 13,998 | 0.000009% (0.000001%–0.000024%) | 0.271467% (0.185562%–0.364338%) |
| J — Information and communication | 31,408 | 31,408 | 0.000003% (0.000001%–0.000006%) | 0.251528% (0.200586%–0.308839%) |
| K — Financial and insurance activities | 19,563 | 19,563 | 0.000005% (0.000001%–0.000012%) | 0.117569% (0.071564%–0.173797%) |
| L — Real estate activities | 9,534 | 9,534 | 0.000002% (0.000000%–0.000013%) | 0.335641% (0.230753%–0.461506%) |
| M — Professional, scientific and technical activities | 29,065 | 29,065 | 0.000004% (0.000001%–0.000008%) | 0.264923% (0.206434%–0.326854%) |
| N — Administrative and support service activities | 4,105 | 4,105 | 0.000000% (0.000000%–0.000000%) | 0.194884% (0.073082%–0.341048%) |
| O — Public administration and defence; compulsory social security | 22,650 | 22,650 | 0.000002% (0.000000%–0.000006%) | 0.039735% (0.017660%–0.066225%) |
| P — Education | 5,266 | 5,266 | 0.000000% (0.000000%–0.000000%) | 0.227877% (0.113938%–0.360805%) |
| Q — Human health and social work activities | 23,562 | 23,562 | 0.000000% (0.000000%–0.000000%) | 0.114591% (0.072150%–0.161277%) |
| R — Arts, entertainment and recreation | 6,713 | 6,713 | 0.000004% (0.000000%–0.000027%) | 0.253240% (0.134068%–0.387308%) |
| S — Other service activities | 5,669 | 5,669 | 0.000000% (0.000000%–0.000000%) | 0.229317% (0.105839%–0.352796%) |
| U — Activities of extraterritorial organizations and bodies | 36 | 36 | 0.000000% (0.000000%–0.000000%) | 0.000000% (0.000000%–0.000000%) |

The CIs quantify variation by resampling of companies, not uncertainty in the parameters T_D or θ. Sections have different volumes, and some intervals may contain few discordant pairs despite a high N.

## Decomposition and sensitivities

**Cross-sector profile:** isolating the profile T_D and keeping the θ of the NPZ, the band change was 0.249719% and the inversions 0.000005%. Isolating the profile θ and keeping the H of the NPZ, the band change was 0.244226% and there were no observed inversions. The largest displacements appear when taking T_D to the low/high scenarios.

**Multi-code aggregation:** in the same 236,666 estimable companies, replacing the complete set with the first preserved code changes the ordering in 7.377797% of the eligible pairs and the band in 11.849188%. The contrast is diagnostic of the maximum/minimum rule; the first code is not a validated main activity.

**Floor, multiplier and cap:** the θ floor (`0.01/0.05/0.10`) did not alter bands in the central scenario. Changing the multiplier to `1.00` or `1.30` changed, respectively, 39.859549% and 24.085842% of the bands. The cap `0.90/1.00/1.10` did not alter bands in the central scenario. The monotonic transformations did not invert rankings.

## Self-criticism and disposition

This is a stability test of the IEQ itself: V/E are kept fixed, T_D/θ are parameters of the index, and the evaluated outputs are IEQ, ordering and bands derived from the same index. There is structural circularity; the work does not provide external validation, prediction of incidents, losses or regulatory benefit. The θ table derives from categorical analogies with low/medium confidence, and the T_D scenarios are arguments about data persistence, not probabilistic distributions or universal legal deadlines.

Disposition: keep the result as a sensitivity counterfactual, not as decision validation. Preserve the integral population and publish explicitly the 11,651 non-estimable cases. E12-B and E12-C remain cards.

## Artifacts

- [Counterfactual protocol](contrafactual-protocolo.md)
- [Calculation code](contrafactual_intersetorial.py)
- [Aggregated JSON output](contrafactual-agregado.json)
- [ISIC profile map](mapa-perfis-isic.csv)
- [Editorial map](../mapa/E12.md)
- Restricted aggregate with mode 0600: `<local-path>`.
