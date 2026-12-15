# S2 closing of the E estimator and the company model: evidence copied from private engine repository

The book (chapters 5, 7, 8 and 9) reports the 2026-S2 closing of the E estimator from these files. They were
produced in `private source omitted`, branch `closing-version`, directory `<private-source-path>`, by the scripts
of that repository (`ml/ML_fechamento.py` and the scripts named in each file). They are copied here unchanged so that
`livro/scripts/auditar_numeros.py` and `livro/scripts/dados_s2.py` can read them; the canonical copy stays in
private engine repository. Nothing here was recomputed. The large files of the run (`selecao.json`, the 30 bagging members,
`confirmatoria_ids.npy`) stay in private engine repository only.

| File | What it holds | private engine repository commit |
|---|---|---|
| `RESULTS.md` | slice and held-out base sizes; selection over 2,240 sets by held-out deviance, slice AIC and slice BIC; bagging; calibration deciles | private revision |
| `ATTEMPTS.md` | summary of the attempts for an outside reviewer (selection leakage stated) | private revision |
| `random_forest.json` | random forest fitted on the slice only, hyperparameters by 5-fold CV inside the slice | private revision |
| `rf_k_sementes.json` | forests with the top 8, 11, 15 and 21 signals, 10 seeds; forest minus bagging | private revision |
| `identificacao.json` | identification test on the development part: E values beyond size and collection coverage | private revision |
| `PREREGISTRO_FECHAMENTO.md` | pre-registration of the closing test (M0a, M0b, M1, M2) and its acceptance rule | private revision |
| `fechamento_teste.json` | closing test result; M2 fails the rule | private revision |
| `PREREGISTRO_RODADA2_L2.md` | pre-registration of round 2 (L2-regularised M3) | private revision |
| `rodada2_l2.json` | round 2 result; M3 fails conditions 1 and 3; lambda grid | private revision |
| `DECISAO_M3_CONFIRMATORIA.md` | coordinator's change of candidate to M3, recorded before opening the confirmatory set | private source revision |
| `M3_congelado.json` | frozen M3: intercept, tau, 36 standardised coefficients, slice means and scales, groups | private source revision |
| `confirmatoria.json` | one-time confirmatory evaluation on 50,000 reserved companies | private revision |
| `impacto.json`, `impacto.py` | impact check of the company rule (no saturation, gradient by number of hosts) | private source revision |
| `impacto_cdn.json`, `impacto_cdn.py` | the same check with the CDN split on the critical host | private source revision |
| `temporal.json`, `s2_temporal.py` | AUC of the bagged E by time between the first REACH publication and the first collection (development part; script from `ml/`; the two date exports it reads stay in private engine repository) | private source revision |
| `PREREGISTRO_H4_CURVA.md` | pre-registration of the learning curve of the calibration slice (H4) | private revision |

`livro/scripts/dados_s2.py` reads these files and writes the rounded values used in the text and in the figures to
`livro/figuras/dados/cap07_s2_fechamento.csv` and `livro/figuras/dados/cap09_impacto.csv`.
