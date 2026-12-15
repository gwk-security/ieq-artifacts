# E09: propagation of M3 fit uncertainty at fixed acquisition

2026-12-12. Protocol: [protocolo_recuperacao.md](protocolo_recuperacao.md). Aggregates are in `resultados/`; host-level data stay in the restricted directory.

## Outcome

| Component of the mandate | Status |
|---|---|
| Calibration (M3 refit) | Done: 200 company-bootstrap replicates |
| Propagation to host E, host IEQ and company maximum | Done, conditional on the acquisition |
| Effect on critical host selection | Done, conditional on the acquisition and on the candidate frame |
| Acquisition repeatability | Not done: the registry snapshot holds no identifiable repeated read |
| Joint acquisition and calibration propagation | Not done, for the same reason |
| Phenomenological parameter envelopes | Held at frozen values; no probability distribution assigned |

The fit uncertainty is large at the level of one company. The median width of the 95% percentile interval of the company maximum is 11.9 IEQ points.

## Design

The calibration slice has 19,000 companies and 187 REACH-positive records. Each replicate draws 19,000 companies with replacement (PCG64, seed 20261212), carrying all their hosts and read masks. Means, scales, coefficients and the scale anchors L and U are re-estimated with the canonical code of `private engine repository@private source revision`, at the frozen penalty 0.01. The reference fit reproduces the frozen M3 coefficients to 2.8e-17. It differs from the published CPU refit by at most 0.0054 in a standardised coefficient.

Each replicate rescores the eligible candidate hosts of the 20,000-company campaign: 86,127 hosts in 17,295 companies. The other 2,705 companies have no eligible candidate. The acquired signals, V, H, theta, the selected penalty and the candidate set are fixed. The frozen E of every host is reproduced exactly. The company maximum in this frame equals the full-frame S2 maximum in 17,091 companies.

The intervals below are percentile intervals over refits. They do not include acquisition, penalty selection, model form or label error, and they are not bias-corrected.

## Non-admitted replicates

In the primary run, 175 replicates were admitted and 25 were not. All 25 failed the design check, none for convergence. The frozen model groups signals that share a read mask. The masks of `cert_self_signed` and `cert_san_count` differ in only 2 of the 19,000 companies, neither REACH-positive. A draw that omits both companies cannot distinguish the two groups, so the canonical code builds 14 groups instead of 15. The probability of that event is 0.135, and exactly those 25 draws omit both.

As a sensitivity analysis added after the protocol, the 25 draws were refitted with the frozen 15 groups imposed (`--grupos-fixos`). The penalty keeps that fit defined. All 200 were then admitted.

| Quantity | 175 admitted | 200, groups imposed |
|---|---|---|
| Median width, host E | 0.224 | 0.228 |
| Median width, company maximum (IEQ points) | 11.9 | 12.0 |
| Median over replicates of the median company maximum | 67.10 | 67.05 |
| 95% interval of that median | 63.8 to 70.5 | 63.9 to 70.8 |
| Mean selection share of the reference host | 0.786 | 0.785 |

Dropping the 25 replicates does not materially bias these summaries. The numbers below refer to the 175.

## Host E, host IEQ and company maximum

| 95% interval width | 10% | median | 90% |
|---|---|---|---|
| Host E (range 0.05 to 1) | 0.18 | 0.22 | 0.29 |
| Host IEQ (points) | 8.1 | 12.7 | 16.9 |
| Company maximum (points) | 6.2 | 11.9 | 15.4 |

The widest company interval is 26.9 points; 6 companies have zero width.

The frozen value usually lies below the centre of its own bootstrap distribution. The replicate median exceeds the frozen company maximum by 1.8 points for the median company (10% to 90%: 0.5 to 3.8). The median company maximum is 66.0 with frozen coefficients and 67.1 in the median replicate. Fewer than 0.1% of frozen maxima fall outside their interval. The percentile intervals should therefore not be read as symmetric errors around the published value.

The scale anchors move with each refit: L has median -2.34 (95%: -3.14 to -1.81) and U has median 4.11 (95%: 2.60 to 5.21). Of the 36 standardised coefficients, 26 have a 95% interval that includes zero. The contribution of the anchors to the E widths was not separated from that of the coefficients.

The earlier interval for a median IEQ of 73.9 (73.8 to 74.1) resampled companies with frozen scores. It has another estimand and population, and it cannot be compared with these widths.

## Critical host selection

The reference host is the maximum under frozen coefficients, with the producer's tie-break. In each replicate, hosts tied at the rounded maximum share one unit. The table covers the 15,483 companies with at least two eligible hosts.

| Quantity | Value |
|---|---|
| Mean share of the reference host, frozen coefficients (ties shared) | 0.900 |
| Mean share of the reference host over replicates | 0.786 |
| Companies where its share is below 0.5 | 11.7% |
| Companies where its share is at least 0.95 | 37.0% |
| Companies where no host reaches a share of 0.5 | 9.8% |

These are frequencies over refits, within the campaign candidates. They are not probabilities that a host is the truly most exposed one.

## Numerical dependence on the device

All reported results come from GPU fits. A partial CPU run of the same draws was used only as a cross-check, with 54 replicates admitted on both devices. The median of the largest coefficient difference per replicate was 1e-6. In 20 of the 54, however, it exceeded 0.001 (maximum 0.064), with both fits meeting the canonical stopping rule. The same draw can thus end at different solutions. Whether this comes from several local optima or from a flat objective was not diagnosed.

On those 54 replicates alone, CPU and GPU give median company-maximum widths of 11.6 and 11.8 points, and reference-host shares of 0.771 and 0.771. The effect on the aggregate intervals is small. Individual replicate values are not reproducible across devices. A GPU rerun of three replicates agreed to 1e-8 or better.

## Acquisition repeatability

The first extraction did not finish in 45 minutes. The log table is keyed by (collection, target), and the planner read the whole key once per candidate target. `aquisicoes.py` now resolves target identifiers first and scans the log once with hash joins, under a 10-minute statement timeout. It runs in under a minute.

The extract has 373,216 log rows for 178,206 targets in 19,926 companies, all from 42,963 collections of one collector, `oracle-snapshot/1`. It shows 17,434 targets with two UTC dates. Across dates, all 23,191 pairs of successful reads of an operation are marked `changed`; on the same date, 145,664 are `same` and 73,731 `changed`.

These flags do not measure repeatability:

- The ingest rule writes `changed` both for a different value and for the first value of an (operation, input) key.
- In a random sample of 5,000 targets, the value history has 121,362 rows. None was confirmed at a later time, and none has a predecessor from an earlier date. The 2,408 same-date predecessors are in `infra.asn` and `tls.hybrid_kex`.

The snapshot import therefore does not show which log entries are independent reads. No agreement rate is reported: the 0% cross-date `same` fraction is a property of the record, not of the sensors. A repeatability estimate needs a new controlled re-acquisition, with the same targets and operations read at least twice and every read stored.

## Reproduction

```
reajustar.py --painel <producer> --base base.npz --fatia fatia.json --privado <dir> --saida refits_gpu --dev cuda
reajustar.py ... --saida refits_grupos_fixos --dev cuda --grupos-fixos
propagar.py --painel <producer> --run <campaign> --linhagem <map> --hosts <hosts> --xo <XO> --npz <frozen> --refits refits_gpu --saida resultados/propagacao.json
diagnosticos.py --painel <producer> --base base.npz --xo <XO> --gpu refits_gpu --cpu refits --rerun <rerun dir> --saida resultados/diagnosticos.json
aquisicoes.py --run <campaign> --linhagem <map> --privado <dir> --saida resultados/aquisicoes.json
```

The `resultados/aparelho_*.json` files hold the same summaries from `propagar.py --fim 61` on the CPU and GPU directories.

`propagar.py` checks the SHA-256 of its five inputs. For the sensitivity run, the admitted GPU replicates were copied into the second directory and only the other 25 were computed.
