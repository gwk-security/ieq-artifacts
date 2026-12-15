# E01 — execution report

## Result

The pre-registration was incorporated into the private branch of the analysis. The correspondence indicated by the producer `private engine repository` at the private revision was confirmed: V is reconstructed from the TLS/KEX observations with `V = 1 - p0*H`; E uses the 21 M3 signals; `pqc_hybrid_kex_ausente` is auxiliary to V and is not part of the 21 names of E.

The SHA-256 of the NPZ matches and it contains 248,317 unique references. In read-only queries, set_id=1 contains 3,061,897 rows and distinct company-host pairs, 284,188 distinct companies and 22 signal IDs. The legacy map has no duplicated company references.

**The acceptance was not evaluated.** The reproduction of the winners by the producer did not finish: the queries by `company_ref` range became extremely slow in concentrated ranges, even after reducing the partitioning. I interrupted the incomplete reading; there is no valid coincidence rate for V or E. I did not compute MI, conditional MI, bootstrap nor the selection effect, in accordance with the acceptance rule of the pre-registration. The failure does not indicate incompatibility of the values: the comparison has not yet been concluded.

## Procedure and integrity

The producer was executed from the code of the private revision, using the `uv` environment and PostgreSQL transactions in read-only mode. The temporary local snapshot was removed after the interruption. The collection did not access the network, did not use GPU and did not write to registry tables. No per-host data was versioned.

The available counts and the state of the reproduction are in [`outputs/checagem_previa.json`](outputs/checagem_previa.json). [`codigo/analise.py`](codigo/analise.py) implements the acceptance barrier and, after a valid reproduction, the discretization, plug-in MI, conditional MI by sector and ISIC, bootstrap clustered by company and the contrast of winners minus hosts. The script refuses to estimate if the acceptance fails.

## Limits

Without the V/E comparison, no dependence estimate is defensible. The pre-registered limitations remain applicable: positive bias of the plug-in in sparse tables, dependence on the discretization of E, and a bootstrap that quantifies variability without correcting this bias. The execution needs to be resumed with a more efficient extraction of the concentrated range before disclosing MI values.

## Delegation

