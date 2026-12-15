# E12 — investigation report

**Overall disposition: partial.** E12-A was executed for the subpopulation of companies with a single non-empty ISIC code in the NPZ. The results neither estimate nor replace the results of the complete S2 population. E12-B and E12-C remain pending in `E12/cartao_pendente.md` and were not executed.

## Population and inputs

The frozen file `composicao_empresa.npz` was loaded with `allow_pickle=True`; SHA-256 confirmed: `0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20`. Of the 248,317 winners of the NPZ, 104,539 (42.1%) have exactly one non-empty ISIC code and form the pre-registered subpopulation. The 132,127 with multiple codes and 11,651 without a code (143,778 in total) were declared NOT ESTIMABLE and received neither approximation nor imputation. The single codes resolved to profile, T_D and θ in all 104,539 cases; there are 14 sector values. The archive was not used and no external join was made.

The signal input was the frozen V/E of `max_ieq__m3`; the company/host election and the M3 were not redone. For each code, the resolution followed the versioned engine: class→group→ISIC division; low/central/high T_D according to the revised table (with high stress scenario when `td_alto` is empty); θ by the largest effective λ₀ and migration 2035. k_H=0.2197, μ_H=2038, γ_ext=0.3, θ multiplier 0.5/1/2, floor ε=0.05, IEQ multiplier 1.15 and cap 1 in the base were used. Scores remained continuous, without rounding.

## Results

The central base has 7,173/20,662/19,977/17,768/38,959 companies in the IEQ bands <20, 20–<40, 40–<60, 60–<80 and ≥80, respectively. Median IEQ=62.88; quantiles p01/p05/p95/p99=9.15/16.44/99.26/100.

The variation of T_D and θ shows material sensitivity. With low T_D, the scenarios have 16.48–17.35% of inversions between strictly comparable pairs and 92.30–93.04% of band changes (Kendall τ-b=0.652–0.670). With central T_D and θ×0.5 or ×2, there are 1.62–2.10% of inversions, but 30.71–31.11% of band changes (τ-b=0.945–0.967). With high T_D, there are 14.56–18.38% of inversions and 44.80–57.94% of band changes (τ-b=0.632–0.661). The central/θ×1 combination is the reference and, by definition, does not change.

In the analysis of conventions, ε between 0.01 and 0.10 did not change scores/ranking/classes. Multiplier 1.00 and 1.30 generated 36.17% and 22.96% of band changes, without inversions between strict pairs. Caps 0.90 and 1.10 did not change bands; additional ties reduced τ-b to 0.9792 and 0.9992, respectively. The denominators of pairs and ties are in the aggregated outputs.

The pre-registered stability criterion (≤5% of inversions and ≤10% of band changes in all T_D/θ scenarios) clearly fails in the subpopulation: the classification depends materially on the parameters. This does not constitute evidence of economic invalidity nor does it generalize to the multi-code/empty groups or to the complete S2 population.

## Reproducibility and review

The protocol was committed before the calculation: `private revision`; the precision of formula and floors was recorded before the execution: `72355b2`. The minimal calculation is in `E12/analisar_subpopulacao.py`, which reads only the NPZ and the local profile tables, and writes aggregates without company rows. Outputs: `E12/saidas/resultados_subpopulacao.json` and `E12/saidas/resumo_cenarios.csv`.

Command executed with the lock and without network: `uv run --offline --with-requirements requirements.lock.txt python E12/analisar_subpopulacao.py` (concluded with 104,539 estimable and aggregated counts closing at 248,317). No NPZ, M3, H4 or historical result was altered; there was no GPU, Oracle/VPS or network collection.

