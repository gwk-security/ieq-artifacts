# E01 — pre-registered protocol

**Status:** registered before any estimate. Execution may begin after the commit of this file. The analysis is observational and descriptive.

## Question and correspondence

Estimate the association between the vulnerability dimension `V` and the exposure dimension `E`, without attributing causality. The correspondence follows the producer `private engine repository/ml/impacto_regra_empresa.py` at the private revision:

- **V:** KEX state obtained from the current observations in `registry.observations` (`tls.max_version`, `tls.kex_group`, `net.precheck_443` and states of the TLS/KEX modules), converted by `kex_estado.estado_kex_campos` and `v_do_estado` with production `p0`. In the form used by the producer, `V = 1 - p0*H`. Hosts without a KEX state have no V and are outside the eligible population. `pqc_hybrid_kex_ausente` is only an auxiliary signal of V; it is not an E column.
- **E:** exclusively the 21 internal columns listed in `e_weights` of `active_model.json`, with the producer's transformed values and masks. In each M3 group, the contribution of the columns only enters if all masks of that group are read; otherwise the group's absence offset is applied. The artifact's bounds and epsilon are applied. The required integrity validation is the coincidence of reproduced E with `max_ieq__m3__E` and of V with `max_ieq__m3__V` in the NPZ, aligned by the company identifier.

## Populations

1. **Eligible hosts:** current records of the set `set_id=1`, linked to a company by `registry.legacy_company_map.company_ref = ref` of the NPZ, that are apex or subdomains with at least one acquisition group readable according to the producer, and have a KEX state sufficient for V. The unit of the host distribution is the host; uncertainty is clustered by company.
2. **Winners:** for each of the same companies with at least one eligible host, one host selected by the maximum M3 IEQ. Use exactly the producer's rule `core/IEQ.py::eleger_max_ieq`, including tie-breaking; compare the variables of that host. This distribution describes the population conditioned on the selection of the maximum.
3. **Acceptance before the estimates:** target total of 248,317 companies; verify the SHA-256 of the NPZ (`0f52328cfae92ec66210a629d001282f1dd67e193d5dc70325eefb8a4a1a7b20`), unambiguous linkage, and reproduce the winning V and E per company. Report separately counts and proportions of exact equality and, for floating-point E, also equality with absolute tolerance 1e-12 and relative 1e-10. No association estimate will be made if the exact coincidence rate of both components is below 99.9%, or if there is alignment inconsistency/duplicates; report aggregated causes.

## Variables and estimands

V will be categorical by the distinct produced values (without collapsing states after observing results). E is continuous; for a finite plug-in estimator, it will be discretized into up to 10 equiprobable intervals defined by the global quantiles of the reproduced E in the eligible hosts, with thresholds frozen before computing any MI; ties produce zero-width intervals, which are removed. These same bounds will be applied to the winners. Therefore the results are the MI of the discretized version of E, in bits, and not a nonparametric estimate of the continuous MI.

For hosts and winners, estimate:

- empirical plug-in `I(V;E)`, in bits;
- `I(V;E|Z) = Σ_z P(z) I(V;E|Z=z)`, in bits, with `Z = (setor, ISIC)` derived by the producer's rules (`setor_comparacao.grupo` and `isic.parametros_por_registro`). Missing codes use the missing categories that explicitly exist in the producer; there will be no merging of strata after observing results.
- Descriptive effect of selection: difference winners minus hosts for each estimand, together with the two estimates and their own intervals. It is a contrast of distributions, not a causal effect.

## Uncertainty and sparsity

Use 2,000 nonparametric bootstrap replicates by company, seed 20261212. Each replicate resamples companies with replacement; it includes all sampled eligible hosts, preserving clustering, and redoes the selection of the winner among the hosts of the resampled company. Compute percentiles 2.5 and 97.5 as the 95% CI. Apply the E quantiles frozen in the original sample. For the conditional MI, weight each stratum by its size in the replicate; strata without observations in the replicate do not contribute. Do not replace empty cells/strata with pseudocounts. Report the rate of invalid replicates, number of strata, distribution of stratum sizes and proportion of observations in strata with n<20.

## Interpretive limits

The plug-in has positive bias in finite/sparse tables, particularly when V has several states, E has up to 10 classes and `Z` creates many strata. The bootstrap quantifies sampling variation; it does not correct this bias nor the discretization error. Report the sparse occupancy and interpret `I(V;E|Z)` with caution; do not present absence of significance as independence. Hosts of the same company are not independent, so the bootstrap is by company.

## Integrity and restrictions

Read-only on Postgres, with transaction `default_transaction_read_only=on`; no network collection, GPU or alteration of the registry, NPZ, M3 or H4. Code and aggregated reports are versioned here; intermediate artifacts with identities or per host stay only in `<local-path>` with mode 700.
