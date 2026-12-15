# Quantum exposure taxonomy: results and recommendation (S2)

private source omitted. Protocol: [PROTOCOLO.md](PROTOCOLO.md) (registered at `a1b6e09`, before the confirmatory
checks). Data: `dados/composicao_empresa.npz` (sha256 `0f52328c…`, 248,317 scored companies, configuration M3 + largest
IEQ among hosts with a measured KEX). Nothing in the IEQ formulation, M3, H, V, θ, the multiplier, floors or cap was
changed. REACH was not used.

## 1. Answer

The structure of the IEQ supports a **multidimensional description**, not a single ordinal scale of five bands:

1. **Structural regime** (model-defined, reproducible): KEX state V (two measured levels) × temporal regime
   (H ≥ 0.5 or not). The contention regime r = V^a E^b / θ ≥ 1 stays in the mathematical foundation and in detailed
   diagnostics, but is not a published dimension: in the S2 population it coincides with the KEX state for 99.36% of
   the companies (figure F1). This is an empirical redundancy of this season, not a mathematical equivalence, and it
   must be rechecked in later seasons.
2. **Absolute exposure**: the continuous IEQ (or Q, which is free of the 1.15 multiplier and the cap).
3. **Relative position among peers**: Π_i = 100 · F̂_{Q | V_i, P_i}(Q_i), the empirical distribution function of Q
   among companies with the same KEX state V_i and the same full ISIC profile P_i, evaluated at Q_i with ties included
   (F̂(q) = share of peers with Q ≤ q). Q is used instead of the research IEQ because it is not affected by the cap,
   the multiplier or the rounding. E is the component that separates companies within these groups.

No empirical evidence was found for further absolute classes, and the current Low/Moderate/High/Critical bands have
no demonstrated scientific meaning: they are an operational policy. Decision classes (what to do) cannot yet be
grounded, because there is no calibrated HNDL probability and no loss function.

## 2. Evidence

### 2.1 Exploratory (full population, `resultados/exploratorio/`)

- **Saturation (D1–D4, `diag.json`).** 9,223 companies (3.7%) reach the cap; the cap discards a median 2.0 points
  among them. 58,534 of the 102,077 Critical companies (57%) are Critical only because of the 1.15 multiplier; 92,854
  Critical companies are not at the cap. The current five bands have squared-error distortion 0.055 of Var(Q) vs 0.039
  for the optimal five-class Fisher partition (C3, `c14.json`); the distortion curve has no elbow.
- **Modes (C2/C4, figure F4).** The density modes of Q are reproduced by the two V levels and the discrete H of the
  ISIC profiles: stacking the companies by KEX state and profile H rebuilds every mode (section 2.2, criterion 1).
- **Redundancy of the contention regime (figure F1).** r ≥ 1 for 176,939 of the 176,967 companies with V = 1 and
  r < 1 for 69,789 of the 71,350 with V = 0.35: the two classifications disagree for 1,589 companies (0.64%). The
  disagreement is asymmetric: 1,561 companies whose critical host has V = 0.35 (2.19% of them) remain in the r ≥ 1
  regime, and 28 with V = 1 have r < 1. The reduction of the published structural description to KEX state × temporal
  regime is an **exploratory** result of this study, made after the confirmatory checks: criterion 3 (0.30 pp between
  halves) was confirmed for the original H × r regimes and is not transferred to KEX × H. r is kept as the model's
  explanation and as a diagnostic, in particular for the divergent companies.
- **Role of E (`sensibilidade/SENSIBILIDADE.md`, `7041198`).** Marginal R² of Q on E = 0.00009; Shapley share 0.023
  (V 0.519, H 0.344, θ 0.113); conditional R² of E within V × H(0.01) × θ(0.01) cells = 0.968; within-cell IQR of IEQ
  median 5.9 points; Kendall τ-b(E, IEQ) within cells 0.992; host-fixed counterfactual (E → cell median) moves IEQ
  p10 −5.7 / p90 +5.8 points. Elasticity of Q w.r.t. E: median 0.274 (vs V 0.548, θ −0.153; `sensibilidade/resultados/analise.json`); the median local
  (differential) estimate of the relative change of E that moves the research IEQ by 1 point below the cap is 4.9%;
  at the cap the sensitivity of the research IEQ vanishes, while that of Q does not. **E sets almost nothing of the level and almost all of
  the ordering among peers.** The earlier statement that "E explains at most 4%" was wrong and is withdrawn.

### 2.2 Confirmatory (half A = even position of sorted ref, half B = odd; criteria fixed before)

| Criterion | Result | File |
|---|---|---|
| 1. Empirical boundary in Q within V × sector | **Formally met in 6 of 26 cells**, all in aggregate sector groups (`default`, `industria_critica`, `varejo`). Each supported valley separates companies of different ISIC profiles with different discrete H (e.g. V = 1, industria_critica, Q = 0.394: median H 0.25 below vs 0.853 above; θ equal). These are steps of the profile H, not new exposure classes. | `taxonomia/confirmatorio.json` |
| 2. E as a distinct dimension | **Pass**: 81.5% (A) and 81.2% (B) of companies in cells with IEQ IQR ≥ 5 points (threshold 50%) | `sensibilidade/resultados/confirmatorio_criterio2.json` |
| 3. Reproducibility of the H × r regimes (H = 0.5, r = 1) | **Pass**: largest share difference 0.30 pp (threshold 1 pp) for the original H × r regimes; not transferred to KEX × H | `taxonomia/confirmatorio.json` |
| 4. Subdivision of a regime | **Not supported.** Of the criterion-1 boundaries, only the industria_critica step at Q = 0.609 lies inside H ≥ 0.5, r ≥ 1 (1,324 companies near it), and it is an H-profile step (H 0.659 vs 0.853). No internal model reference point other than H = 0.5 and r = 1 exists; 1.15 and the cap are conventions. | idem |
| 5. Peer percentile stability (V × ISIC profile, ≥ 500 per half, a methodological threshold registered in advance, not a universal representativeness limit), **as registered** | 251 cells (131 profile groups × 2 KEX states); **66 supported**, holding **210,989 companies (85.0%)**; 185 cells (37,328 companies, 15.0%) have no support and get no published percentile (largest: `V=1|33|45|94|95|96`, 524/480; `V=1|42|71`, 511/493; full list in the JSON). Percentiles estimated on A and on B for the same companies differ by at most 6.2 points (IEQ), 6.1 (Q), 6.1 (E); p95 ≤ 5.7. Two supported cells are the companies without a resolvable ISIC code (11,651 companies): they pass the size rule but are not comparable peers, so no peer percentile is recommended for them; without them coverage is 199,338 companies (80.3%). Spearman is not reported as evidence (trivially 1). | `taxonomia/criterio5_perfil_isic.json` |
| 5′. Complementary (not the registered criterion): V × aggregate sector | 26 cells, 248,294 companies; max difference 4.8 (IEQ), 5.1 (Q, E); p95 ≤ 4.3. Kept as complementary analysis: aggregate sectors mix ISIC profiles with different H, so these are not homogeneous peer groups. | `taxonomia/confirmatorio.json` |

Note on criterion 1: the protocol exempted only boundaries at the V split; it did not foresee that H is discrete by
ISIC profile, so aggregate sector groups mix several H levels. The criterion is reported as met, with that
interpretation, and is not reworded after the fact.

### 2.3 Figures (`figuras/`, script `taxonomia/figuras_taxonomia.py`)

- **F1** `F1_mapa_regimes`: companies in H × log r, one panel per KEX state, with the reference lines H = 0.5 and r = 1.
- **F2** `F2_ieq_nos_grupos_de_pares`: IEQ distribution within the 14 largest supported peer groups (KEX state × ISIC
  profile); the 80 cut drawn is the current operational convention.
- **F3** `F3_absoluta_vs_relativa`: absolute exposure (research IEQ) against the peer percentile Π of Q, coloured by
  the final structural regime (KEX state × H), for companies in supported, comparable peer groups.
- F1 shows the original theoretical regimes (H × r) on purpose, since it is the evidence for the r-V redundancy.
- **F4** `F4_origem_dos_modos`: the Q histogram, and the same companies stacked by KEX state and profile H.
The elasticity and within-cell IQR figures are in `sensibilidade/` and are not repeated.

## 3. Comparison of candidate approaches

| Approach | Basis | Meaning of classes | Resolution loss | Stability | Depends on conventions (1.15, cap, rounding) | Verdict |
|---|---|---|---|---|---|---|
| Current five bands (cuts at 20/40/60/80 of IEQ) | operational | none demonstrated; Critical = 41% of companies, 57% of them only by the 1.15 | 0.055 Var(Q) | stable, but by construction | yes (multiplier and cut decide most of Critical) | operational policy, not a scientific classification |
| Optimal Fisher partition | squared-error loss | none (loss-dependent) | 0.039 (k = 5) | not tested | no, if built on Q | benchmark only |
| Modal classes | population density | reproduce V and profile H | — | valleys reproducible | no | no new classes |
| Structural regime (KEX state × H ≥ 0.5; r ≥ 1 coincides with KEX state for 99.36%) | model reference points | defined by the model; not validated against real outcomes | coarse | not tested for KEX × H (the 0.30 pp of criterion 3 belongs to the H × r regimes) | no | **recommended as structural description** |
| Peer percentile (KEX state × ISIC profile) | relative ordering, carried by E | position among comparable companies, not exposure level | none within cell | ≤ 6.2 percentile points between halves; 80.3% of companies in comparable supported groups | no for E and Q; IEQ inherits the cap | **recommended as complementary dimension** |
| Decision classes (SSVC/JCGM 106 style) | consequences of action | would be meaningful | — | — | — | not groundable now |
| Informational family: I(faixa(IEQ); R) of the five bands, R = 1[r ≥ 1] (`informacional/INFORMACIONAL.md`) | information about the contention regime (plug-in, bits) | separate R only at the top: High and Critical hold R = 1 for 99.98–100%; Minimal to Moderate mix it (27–36% R = 1); 78% of the loss lies in Moderate | 0.152 bits = 23.6% of I(IEQ; R) = 0.645 bits; H(faixa) = 2.06 of 2.32 | loss 22–24% across 0.1/0.01 grids and bias correction | yes (cuts 20/40/60/80; IEQ with 1.15 and cap) | complementary diagnostic; supports no new class set |

## 4. Recommendation

1. Publish the IEQ as a continuous value, with the structural regime alongside it: KEX state (measured) and temporal
   regime (H ≥ 0.5 or not). These classes say *why* the exposure is high or low and are independent of the multiplier
   and the cap. The contention regime r ≥ 1 is not published as a separate dimension, because it repeats the KEX state.
2. Add the peer percentile Π of Q within KEX state × ISIC profile as a separate dimension, labelled as relative
   position, only for groups with at least 500 companies in each half and a resolvable ISIC profile (199,338
   companies, 80.3%); no percentile for groups with insufficient support (37,328, 15.0%) or without a resolved ISIC
   profile (11,651, 4.7%), which are a lack of classifying information, not an economic class. Every scored company
   keeps its continuous IEQ. It is not a risk level: a company is not little exposed because its peers are more exposed
   (figure F3).
3. Do not subdivide the H ≥ 0.5, r ≥ 1 regime (64% of companies); do not introduce new ordinal bands: no mathematical reference point nor reproducible
   empirical boundary supports it.
4. If the operational bands are kept for communication, document them as policy (like the optional CVSS qualitative
   ratings), state that 1.15 and the cut at 80 decide most of the Critical band, and do not present them as findings.
5. Decision classes stay for later, once there is a defined intervention and evidence on its consequences (with E.V.A.).

## 5. Book

After approval this becomes a chapter of its own in the monograph, "Taxonomy and Classification of Quantum
Exposure", with five results: origin of the population modes, compression of the conventional bands, analytic
sensitivity, differentiation of companies by E among peers, and the multidimensional description.

## 6. Limitations and open questions

- One snapshot (2026-S2); temporal comparability of the regimes and percentiles is untested.
- Only the winning host per company is stored: host re-election under counterfactual E is not simulated (host-fixed
  decreases are upper bounds).
- 15.0% of the scored companies are in peer groups too small for a percentile, and 4.7% have no resolvable ISIC
  profile; both depend on the attribution of ISIC codes, not on the method.
- H is discrete by ISIC profile, so the temporal regime is a property of the profile, not of the company.
- 35,871 companies without a measured KEX state have no score and are outside every class (coverage limitation of the
  research IEQ, chapter 9).
- The structural regimes are reference points of the model; no external validation of them as classes of real risk
  exists. REACH was deliberately not used.
- Bibliography: [bibliografia/REVISAO_CRITICA.md](bibliografia/REVISAO_CRITICA.md); every cited source with a DOI is now in reference library, 9 with PDF ([INCORPORAR.md](bibliografia/INCORPORAR.md)); Menardi (2016) was checked by metadata only.
