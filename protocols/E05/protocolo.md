# E05 protocol addendum: reconstruction of frozen M3 from dated registry observations

Written on 2026-12-12, after inspecting schemas, coverage dates and source volumes, and **before** computing any
score or any company-level outcome by cutoff. It amends the pre-registration `E05/protocolo.md` of private revision
(plus its amendment). Cutoffs, horizon, outcome definition, exclusions, metrics and decision rule of that document
stand unless listed here.

## What changed: the inputs exist

The registry (`registry.observations`, read only) keeps each scored input with `observed_at`, `superseded_at` and
`last_confirmed_at`. The loader sets `observed_at` to the module date (`_meta._composto_de`), else to the company
collection timestamp (never earlier than the newest module date in a 4,000-object sample). RDAP is among the dated
inputs. The two RDAP signals are therefore reconstructible; the earlier "no dated RDAP" finding is withdrawn.

## Reconstruction rules

* State at cutoff c (23:59:59 UTC): rows with `observed_at <= c` and (`superseded_at` null or `> c`). Reading date
  for certificate days: `last_confirmed_at` if `<= c`, else `observed_at`. Domain-expiry reference date: c.
* Hosts: targets with `first_seen_at <= c`. Company eligible if at least one of the 21 M3 signals is read at c.
* Same code and catalogue as the frozen value set (SHA-256 of `<private-source-path>` and of
  `scan/signals_v2_calibrado.yaml` equal to `registry.signal_value_sets`). ISIC/sector is the current one (not dated).
* Gate before any outcome: (a) on a random sample of companies, the current-state reconstruction must reproduce
  `registry.signal_values`; (b) the scorer must reproduce the published confirmatory AUC 0.7069.

## Outcome and populations

* Matches: `casamentos.parquet` as available (run `sentinela_20261212_060318`; the pinned run of 12-11 was
  overwritten, deviation), sources ransomlook, ransomwatch, hibp; `nome_palavra_unica` and news excluded.
* Primary population: eligible companies outside the M3 fit slice (19,000), the confirmatory set (50,000) and the
  frozen 20,000 slice `2e4cc837a382`.
* Secondary, labelled: confirmatory companies only; companies without an eligible publication up to c.
* Controls (not decision criteria): AUC of the not-read indicator part of M3 alone, and of the number of hosts.
* GPU (local workstation card) is used for the unchanged cuDF feature code; the earlier "no GPU" line is dropped.

## Exploratory, kept apart from the validation of frozen M3

* Leakage arm: refit the M3 form (same slice, columns, standardisation, lambda 0.01) on the frozen feature base
  using only REACH labels first published up to c; compare with the frozen M3 on the same companies and outcomes.
  Features of that base are read after c, so this isolates label-date leakage only; it is not a temporal refit.
* 30-day horizon for the three cutoffs (the 60-day window of 10-31 is not complete and stays not estimable).
