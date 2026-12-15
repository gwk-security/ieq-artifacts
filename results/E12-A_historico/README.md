# E12-A: historical results, preserved and not re-executed

Verbatim copies of the E12-A material that the book cites by private revision (branch
`origin/55-e12a-isic-lineage-sensitivity`), which is not an ancestor of this branch. Nothing here was re-executed in this
edition. The inputs include the frozen company-composition NPZ (SHA-256
`0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20`), which is restricted and not published. Only aggregates,
code, protocols and reports are held.

| Folder | Source commit | What it is |
|---|---|---|
| `geracao3_/` | `private source revision` and earlier commits in `hashes_.txt` | Generation cited by the book (236,666 companies; S2 rule: maximum over available horizons) |
| `geracao2_/` | `be7bbd7` | Strict whole-population generation (236,630); numbers differ because the estimand changed (inversions for central theta x 0.5: 1.88% against 1.7745%) |
| `geracao1_/` | `9687cb0` | Single-ISIC subpopulation (104,539; 42.1%); partial |
| `log_/` | `private revision` | Record of the first failed attempt ("Missing full company_isic_codes field") |

Integrity: `SHA256SUMS.txt` lists every file. `hashes_.txt` gives SHA-256, size and last commit of each original file of generation 3
(all verified against these copies).

Not verified in this edition: the row-level linkage to the registry (248,317 of 248,317), the eligibility count, and the producer's report of a
byte-identical offline reproduction of the 3x3 grid. `livro/revisoes/s2-fechamento/REVISAO_INDEPENDENTE_E12A.md` states that no independent numeric
reproduction took place. Known internal inconsistency: `relatorio-intersetorial.md` says no horizon was missing, while `relatorio.md` reports 36
estimable companies of profile 99 without a horizon.
