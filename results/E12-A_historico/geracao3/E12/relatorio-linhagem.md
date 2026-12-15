# E12: result of the ISIC reconstruction

## Result

The acceptance was **100.000% (248,317/248,317 rows)**. The reconstructed ISIC coincides with `isic` of the NPZ both in textual equality and in sets of codes separated by `|`. There were no divergences: without linkage `company_ref -> gwk_id` = 0; without reconstructed ISIC = 0; empty NPZ with filled reconstruction = 0; divergent sets = 0.

| Stratum | NPZ | Reconstruction |
|---|---:|---:|
| Empty ISIC | 11,651 | 11,651 |
| Single ISIC | 104,539 | 104,539 |
| Multiple ISIC | 132,127 | 132,127 |

The whole population of the NPZ was reconstructed: **248,317 companies**; non-empty ISIC in 236,666 rows. The frozen file kept the SHA-256 recorded in the protocol. The restricted map has 284,188 rows, distinct refs and distinct slugs; it covered the 248,317 scored refs. `SQL_REFS` returned 284,188 rows for 284,188 distinct refs, without duplicated ref. `SQL_EMPRESAS` returned 284,188 distinct gids.

## Reproduction

The code `reconstruir_linhagem.py` uses the queries SQL_REFS and SQL_EMPRESAS of `private engine repository/ml/ML_postgres.py@private source revision` and the composition of maps of `ml/impacto_regra_empresa.py@private source revision`. SQL was executed only by `docker exec` in the authorized container, in a read-only transaction; both queries began with `SET default_transaction_read_only = on;`. The schema inspection via `information_schema.columns` confirmed:

- `registry.legacy_company_map`: `legacy_slug`, `company_ref`;
- `registry.observed_companies`: `company_ref`, `gwk_id`;
- `public.statements`: `id`, `gwk_id`, `attribute`, `value`, `corrects_statement_id`.

No per-company result was written or printed. The restricted aggregated artifact is in `<local-path>`, mode `0600`, SHA-256 `6ccec0076bffaafe7bd253b090873a0377c5b0df9befb603419767a7d7fd4e6f`.

## Disposition

The counterfactual of replacing the frozen ISIC vector with the reconstructed vector is a **no-op**: all 248,317 textual values are identical, hence the sector and ISIC profile inputs remain equal. The analysis and the historical results were not recomputed nor altered; no file of the NPZ, M3 or H4 was modified. Detail in `contrafactual-isic.md`.
