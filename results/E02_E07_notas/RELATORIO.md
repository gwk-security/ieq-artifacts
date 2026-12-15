# Audit of E02 and E07: sources of negatives and the E07 CI

Scope: reading only. No file outside this folder was altered. I did not connect to a remote database nor to Postgres. I did not open `.env`, `pg.env` nor credentials. In `<local-path>` I used only names, headers, counts and dimensions of arrays. Two lines of the E02 TSV were seen as a sample; no company identifier was copied into this report.

## A. E02: is there a local source of negative status?

**Short answer: there is no confirmed negative.** There are two local sets that could serve as controls, but both are "without an observed record", not confirmed negatives.

### Verified sources

| Source (path) | What it is | Finding |
|---|---|---|
| `<local-path>` | Population of V/E and sector | 248,317 unique refs; fields `ref`, `isic`, `setor`, `max_ieq__m3__V` and `__E`. It is the E02 population. |
| `<local-path>` | Aggregate of records per company (output of `extrair_vinculos.sql`) | 5,928 lines, 6 fields without header: `company_ref`, no. reach, no. public_incidents, no. without date, minimum date, maximum date. 5,749 refs are in the NPZ, the same number as E02 (`relatorio.md:14`). The remaining 179 are outside the population. |
| `<local-path>` | Bridge slug → ref | 284,188 pairs, column 2 is the ref. It covers all 248,317 refs of the NPZ. Of these, 247,906 have the main file present in `archive-empresas/empresas/<slug>/`. |
| `<local-path>` | Raw scan per company (`.jsonl.zst`) | 284,451 main records and 277,936 periphery files. Top-level fields: `_meta` (with `data_coleta`, `status`, `_modulos_ok`, `_modulos_pendentes`), `cliente`, `camada_publica`, `periferia`. There is no outcome field. Counting `status` would require decompressing about 4.6 GB; it was not done. |
| `<local-path>{08-31,09-30,10-31}.npz` | Temporal cuts | Without label. Members: `ref` (16,011 / 200,109 / 1,311,053 rows), `X` (21 columns, float32), `O` (mask). I did not confirm whether `ref` is `company_ref`. |
| `<local-path>`, `E08`, `E09`, `E12` | Derivatives of other fronts | Headers or keys verified (`observations-e01.csv`, `observacoes.jsonl`, `alvos_candidatos.csv`, `historico_amostra.csv`, `contrafactual-agregado.json`). No label "scanned without incident" ("varrida sem incidente"). `E10` was not verified. |
| `<local-path>` (grep for `sem incidente`, `scan_sem`, `negativ`, `controle`) | Code and data of the panel | No "sem incidente" (without incident) table or file. The only relevant hit is the rule in `scan/cientifico/2026-S2/historical_binary/prepare_input.py:198`: "execution_unverified, not a confirmed negative". |
| `<local-path>` (equivalent grep) | Repository | No `scan_sem` nor `sem incidente`. There is the group "sem registro" (without record) in `estudos/incidente_alvo/` (see below). |

### What the "sem registro" (without record) group is

- `<local-path>:237,253` and `alternativas_incidente.py:280` treat "sem registro" as `y == 0`. In `dados/teste_extrapolacao_incidente_livres.md:639` the group has 174,426 hosts, of 177,157.
- The reviewer flagged this label: `estudos/incidente_alvo/revisoes/reviewer record:30` calls the group "the negative class".
- `<local-path>` (section on absence) explains that the absence of reading mixes a measurement cause with a cause in the company itself. Without measuring the detection efficiency, absence is not a negative.
- `<local-path>:15` says: "A company without a linked incident is without an observed record, not a confirmed negative." ("Empresa sem incidente vinculado é sem registro observado, não negativa confirmada.")

The references `protocolo.md:NN` below are from the file `historico_original/E02_/protocolo.md`, in the same worktree.

### Alternative design: case-control with randomly drawn controls (not executed)

Executable with the local data, in mechanical terms. It would be a descriptive or sensitivity analysis, not validation.

1. Positives: refs of the NPZ present in `reach_por_company_ref.tsv` (5,749).
2. Population and scores: the 248,317 refs of `composicao_empresa.npz`, with V and E from `max_ieq__m3`. Without IEQ or Q.
3. Controls: refs without a line in the TSV, drawn without replacement with seed 20261212, ratio 1:5 (there are 242,568 available).
4. Stratification: by `isic` or `setor`. Do not match by score, so as not to bias the comparison.
5. Optional eligibility: restrict the controls to the 247,906 with a main file in the archive. The scan status is not yet verified.
6. Stability: repeat the draw with 100 seeds, in addition to the primary seed.
7. Model: conditional logistic regression (or logistic with sector fixed effect) for each score family already used in E02 (product, additive, minimum, harmonic, CES).
8. Metrics and uncertainty: paired AUC and deviance, with CV in 5 folds grouped by ref, and bootstrap of companies (2,000 replicates, seed 20261212).
9. Label: Y=1 is a linked public record; Y=0 is "without an observed record". Do not call it negative.
10. Limit: the protocol (`protocolo.md:37`) requires a confirmed negative or validated censoring, in addition to defined temporality. None of the three conditions is met. The result would be association with registry visibility, not validity. The protocol already foresees this situation in `protocolo.md:33`: without negatives, there is no binary CV nor AUC against absences.

Temporal variant: the E05 cuts would have a date, but have no label. To use them it would be necessary to join the publication dates of the TSV and confirm that `ref` is `company_ref`. The absence window would remain censored by the snapshot date (2026-12-12).

### Impediments

- The tables `registry.reach_v1`, `registry.public_incidents` and `registry.observed_companies` are in Postgres. I did not connect. I do not know whether there is a list of companies scanned without incident with a confirmed scan. The local TSV is the aggregated result of the query.
- Counting `_meta.status` and `_modulos_ok` per company would require reading about 4.6 GB compressed. It was not done.

## B. E07: which CI is right?

**Short answer: both values are correct for different metrics. It is not a transcription error, but line 19 does not say which metric it uses and the value of the primary outcome is at a rounding boundary.**

Source: `estudos/historico_original/E07_/agregado_principal.csv` (also repeated in `linhagem_agregada.json` lines 36–61, with the same values).

| Metric (CSV) | Proportion | Exact 95% CI | CI rounded to 2 places |
|---|---|---|---|
| `kex_hibrido_negociado` (line 3, primary outcome) | 51.156% | 50.9550% – 51.3596% | **50.96 – 51.36** |
| `suporte_declarado` (line 2) | 51.156% | 50.9511% – 51.3636% | 50.95 – 51.36 |
| `concordancia_estrita` (line 4) | 51.156% | 50.9493% – 51.3565% | 50.95 – 51.36 |

- **Line 5** of `relatorio.md`: "95% bootstrap CI: 50.96%–51.36%" is correct for the primary outcome (`kex_hibrido_negociado`), which is what the text describes.
- **Line 19** of `relatorio.md`: "95% CI 50.95%–51.36%" is correct for `suporte_declarado` and `concordancia_estrita`. The sentence comes right after the paragraph of the primary outcome, without naming the metric. Therefore the reader sees two lower bounds for the same 51.16%.
- **Rounding:** the lower bound of the primary outcome is 50.95501%. It is 0.00001 percentage point above the rounding boundary. Since it is a Monte Carlo resampling, a new execution with another version of numpy or another seed may give 50.95. The correct value is 50.955%.
- **Code:** `analisar.py:88–90` uses `rng.binomial(n, p̂, REPS)/n`. For a simple proportion, without clustering beyond one row per company, this is equivalent to the resampling of companies described in `protocolo.md:40`. It was not re-executed.

**Suggested correction:** in `relatorio.md`, line 19, name the metric (for example, "the declared support has the same proportion, 51.16%, and 95% CI 50.95%–51.36%; the CI of the primary outcome is on line 5") or report three decimal places (50.955%–51.360%) in both places.

## Decisions (2026-12-13)
- E02: a case-control design with randomly drawn controls from companies "without an observed record" is executable with local data but is not defensible: the original protocol forbids treating the absence of a record as Y = 0. Not run, on that scientific ground; the unconfirmed-negative limitation stands. The registry tables `reach_v1`, `public_incidents` and `observed_companies` were not queried (Postgres access).
- E07: the interval difference (50.96 to 51.36 against 50.95 to 51.36) is two different metrics in the original report, not a transcription error (see item 5 above).
