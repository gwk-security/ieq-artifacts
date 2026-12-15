# Monte Carlo error of the campaign-frame width (17,295 companies)

`propagar_mc.py` is `E09/propagar.py` plus a block that resamples the replicates (300 draws, seed 20261213). Outputs `mc_175.json` (175 admitted
replicates) and `mc_200_gf.json` (200 replicates, fixed groups) hold aggregates only. The input `populacao_hosts.jsonl` (SHA-256
`842d3cdb8377ea2c9d3d7f4c9c67e3dd31969ed1eb462120ab2aedbe61791cf1`, 20,000 rows) is restricted and outside git; the regenerated `info` blocks equal
`../resultados/propagacao.json` and `propagacao_grupos_fixos.json`. Percentile bootstrap of the median width: biased slightly downward and blind to the 25 non-admitted fits.

## Direct test of the order-statistic effect (`teste_estatistica_de_ordem.py`, `teste_estatistica_de_ordem.json`)
Recommended by the independent review. In the 320 campaign companies with more than 20 hosts, k hosts are drawn per company (k = 1, 5, 20, all; 30 draws for each k < all, seed 20261213).
The same hosts enter the frozen score and the 175 admitted replicates. Shift = median over replicates of the company maximum minus the frozen maximum, averaged over companies.
Mean shift: 2.23 (k = 1), 2.19 (k = 5), 2.03 (k = 20), 1.85 (all hosts); between-draw SD 0.03 to 0.04. The shift does not grow with k.

## Decomposition of the shift (`decompor_deslocamento.py`, `decomposicao_175.json`)
Required by the r3 review (reviewer record B, M1/M4). Same inputs and hashes as above, the 175 admitted replicates, no new fit.
Per company and replicate, with h0 the frozen critical host, Delta = [S_b(h0) - S_0(h0)] + [max_h S_b(h) - S_b(h0)]: host term plus
switch gain (>= 0). Ties of the frozen maximum (2,789 companies) are kept two ways: producer tie-break and average over tied hosts.
Identity checked on every company and replicate (max error 0 and 1.8e-12). Mean over companies of the replicate mean, 95% bootstrap
interval over companies (2,000 draws):
| hosts | companies | Delta | host term | switch gain | replicates with a switch | mean shift of all hosts |
|---|---|---|---|---|---|---|
| all | 17,295 | 2.00 [1.98, 2.02] | 1.83 [1.81, 1.85] | 0.17 [0.17, 0.17] | 13.3% | 2.19 |
| 1 | 1,812 | 2.06 | 2.06 | 0 | 0 | 2.06 |
| 2-5 | 12,364 | 1.95 | 1.80 | 0.15 [0.15, 0.16] | 12.6% | 2.13 |
| 6-20 | 2,799 | 2.20 | 1.88 | 0.32 [0.31, 0.33] | 23.3% | 2.52 |
| >20 | 320 | 1.78 | 1.37 [1.25, 1.49] | 0.41 [0.37, 0.46] | 27.2% | 2.30 |
Reading: the order-statistic (switch) gain is positive and grows with the host count; the host term of the frozen critical host
falls with the host count and stays below the mean shift of all hosts of the same companies (selection of a host with a high frozen
score). The two cancel in part, which is why the net shift does not grow with k in the subsampling test above.
The 204 companies whose campaign-frame maximum differs from the full S2 frame: in all 204 the campaign maximum is lower, the full-frame
maximum recomputed from the eligible hosts equals the published one, and its host is not among the campaign candidates
(median difference 23.8 points, maximum 52.4). The 1.8 shift and the coverage figures use the campaign-frame maximum; restricted to the
17,091 companies with the same maximum, Delta, host term and switch gain are unchanged to two decimals.
