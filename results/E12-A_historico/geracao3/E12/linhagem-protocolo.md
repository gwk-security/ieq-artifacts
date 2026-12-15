# E12: ISIC lineage reconstruction protocol

## Objective and freezes

Reproduce, by `company_ref`, the linkage `registry.legacy_company_map.legacy_slug -> company_ref`, followed by the reference queries `SQL_REFS` and `SQL_EMPRESAS` of `private engine repository/ml/impacto_regra_empresa.py` at the private revision. Compare the ISIC thus obtained with the `isic` field of the frozen NPZ `composicao_empresa.npz` (expected SHA-256 `0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20`). Do not alter Postgres, NPZ, M3, H4 or historical results. SQL will be executed only in the container `registry-db-container`, with the first line `SET default_transaction_read_only = on;`, using only `SELECT`; never read or expose credential variables.

## Pre-registered reconstruction rule

1. Treat `ref` in the NPZ as numeric `company_ref`. Read the restricted local map `legacy_slug_ref.tsv` as an already verified linkage; use it only to check the coverage and uniqueness of the linkage, without exporting slugs or refs.
2. Execute without alteration the queries `SQL_REFS` (mapping `company_ref -> gid`) and `SQL_EMPRESAS` (`gid -> isic`) of the indicated code commit. If the queries depend on unknown tables/columns, inspect `information_schema` by SELECT and record only names of tables/columns in the report.
3. `SQL_REFS` uses `registry.observed_companies JOIN registry.legacy_company_map USING (company_ref)` and selects only non-null `gwk_id`. `SQL_EMPRESAS` selects non-null `size`/`isic` statements without a corrective statement, aggregates ISIC by `gwk_id` in increasing order of `id` with delimiter `|`, and returns the distinct observed `gwk_id`, using an empty string when there is no ISIC. Reproduce these queries literally from the indicated commit.
4. Reconstruct one ISIC for each of the 248,317 refs of the NPZ using the same composition as the producer: `isic_de.get(gid_de.get(ref, ""), "")`. Preserve the textual values; classify absence of linkage/ISIC as its own divergence. Compare the ISIC components separated by `|` as sets, ignoring order and duplicates; empty strings correspond to an empty set. Do not infer codes or fill in absences. Record exact textual equality as a diagnostic, without replacing the set criterion.
5. Acceptance: 100% of the 248,317 rows have equal ISIC sets between the reconstruction and the NPZ. Before any counterfactual, issue an aggregated report with the global rate, counts per stratum (empty, single, multiple in the NPZ and result of the reconstruction) and divergences by cause. No identity, company code or individual row may appear in versioned files.
6. Only if the acceptance is 100%, compute the E12 counterfactual defined in the task and write it in `E12/` without identifiable data. Derivatives that require identity stay outside Git in `<local-path>`, with recorded SHA-256.

## Integrity and publication

The protocol must be committed before any reading/calculation of a join by identity. Versioned code contains neither credentials nor identifiable data. External derived files are restricted; versioned reports are aggregated and do not include individual refs, slugs, gids, hosts or codes. If the reproduction or the acceptance fails, do not compute the counterfactual and report the observed cause without inventing explanations.
