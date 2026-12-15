# E05: retrospective temporal check of the frozen M3 and temporal leakage

## Disposition

**Inconclusive. Temporal validity of the frozen M3 is not established and not refuted.** The inputs that the earlier
audit declared missing do exist, and the frozen M3 could be reconstructed as recorded at each cutoff. Only two of the
three pre-registered 60-day windows can be scored (one is still open), and they contradict each other: AUC 0.78 on
2 events at 2026-08-31 and AUC 0.51 on 78 events at 2026-09-30. The pre-registered rule returns "inconclusive".
Separately, the leakage assessment shows that the frozen M3 was fitted with labels that post-date every cutoff, so
no result here could be called prospective validation. Aggregates only; no per-company data is in git.

## 1. Recovery of the two RDAP signals

`dominio_expiracao` and `dominio_locks_ausentes` come from `rdap:iana` inputs. They are in the registry
(`registry.observations`, Postgres container, read only, statement timeout 10 min), which stores every scored
input with `observed_at` (the module date of the collector object, else the collection timestamp), `superseded_at`
and `last_confirmed_at`. The archive of 562,435 objects also carries an `rdap` module with its own date
(2,880 of 4,000 sampled objects dated; 64 undated error cases). The earlier audit looked only at one object.
The registry history spans 2026-08-14 to 2026-11-13: one collection per company in a single snapshot load
(`collector_version` oracle-snapshot/1), plus the later campaigns. Nothing earlier than 2026-08-14 exists, so cutoffs
before that date are not reconstructible. The campaign shards under `extraido/shards` hold only target lists, as
previously reported, and add nothing.

## 2. Reconstruction and gates (before any outcome)

The state at a cutoff (23:59:59 UTC) uses rows with `observed_at <= cutoff` not superseded by then, hosts first seen
by then, certificate days counted from the reading date, domain expiry counted from the cutoff. Feature code is the
production code, unchanged (`reconstruir.py`, GPU cuDF). Addendum to the pre-registration: `protocolo.md`
(recorded revision, written before scoring).

* Gate A: on 3,000 random companies (29,618 hosts) the current-state reconstruction reproduces the stored value set
  exactly: 29,618 of 29,618 hosts identical in values and read mask (`saidas/portao_reconstrucao.json`).
* Gate B: the scorer reproduces the published confirmatory AUC, 0.706905 (published 0.7069).
* Gate C: refitting the M3 form on the frozen base with all labels recovers the frozen coefficients (max difference 2e-17).

## 3. Results at the cutoffs (frozen M3, no refit, no recalibration)

Population: companies with at least one read signal at the cutoff, excluding the 19,000 fit slice, the 50,000
confirmatory set and the frozen 20,000 slice. Outcome: first eligible publication (ransomlook, ransomwatch, HIBP;
`nome_palavra_unica` and news excluded) in the window after the cutoff. AUC 95% CI by company bootstrap
(10,000 draws, seed 20261212).

| Cutoff | Companies | Window | Events | AUC (95% CI) | Status |
|---|---|---|---|---|---|
| 2026-08-31 | 4,235 | 60 d | 2 | 0.776 (0.625-0.923) | 2 events; not informative |
| 2026-09-30 | 34,570 | 60 d | 78 | 0.509 (0.447-0.572) | estimable |
| 2026-10-31 | 111,901 | 60 d | n/a | n/a | window ends 2026-12-30, incomplete |
| 2026-10-31 | 111,901 | 30 d (exploratory) | 97 | 0.676 (0.622-0.728) | exploratory |
| 2026-09-30 | 34,570 | 30 d (exploratory) | 29 | 0.528 (0.428-0.629) | exploratory |

Brier is 0.0023 against 0.0023 for a constant at the realised rate (09-30, 60 d) and 0.00098 against 0.00087 (10-31,
30 d); the frozen probabilities average about 1%, the realised window rates are 0.05-0.23%, so levels are
miscalibrated by an order of magnitude because the target here is a short window, not the any-date label M3 was fitted
to. Top-decile lift is 0.77 (09-30, 60 d) and 2.68 (10-31, 30 d). Not-read indicators alone give AUC 0.47 and 0.66 at
those cutoffs, number of hosts alone 0.61 and 0.60: at 10-31 the frozen M3 is not clearly better than a count of hosts
(difference 0.07, CI 0.007-0.138) or than the indicators (difference 0.012, CI -0.025-0.051). Pre-registered
decision: confirm needs all three cutoffs; refute needs two upper limits below 0.55. Neither holds: inconclusive.

Why the cutoffs differ is not settled. The collected population changes strongly with the cutoff (4,235, 34,570 and
111,901 eligible companies; mean signals read 20.6, 19.6, 16.9; domain expiry read in 72%, 41%, 39%), because the
registry holds a company only from its collection date. Companies enter in collection order, not at random, so each
cutoff is a different sub-population, and the retrospective design cannot separate population change from temporal
decay.

## 4. Leakage from the frozen M3

* The frozen M3 was fitted on 187 slice positives. Of them, 21, 14 and 11 have a first publication after 08-31, 09-30
  and 10-31 (370, 278 and 185 of the 3,786 base positives). Labels reach 2026-12-08.
* Leakage arm (exploratory, separate from validation): the same M3 form refitted on the slice with only labels
  published up to each cutoff (166, 173, 176 positives) keeps cosine 0.967, 0.985 and 0.997 with the frozen
  coefficients and flips the sign of at most one signal. On the cutoff features it scores AUC 0.758 / 0.504 / 0.676 (60 d,
  60 d, 30 d), against 0.776 / 0.509 / 0.676 for the frozen M3. The frozen minus refit difference is 0.019 (CI 0.004-0.035)
  at 08-31 and indistinguishable from zero elsewhere. So label-date leakage through the coefficients is small relative to
  the sampling noise of these tests, but it is not zero, and only the leakage of coefficients is measured. This arm
  uses the frozen feature base (read after the cutoff), so it does not test temporal generalisation.
* Remaining leakage that cannot be removed retrospectively: the fit slice, selection of the signal set and of lambda
  used the late labels; the standardisation is slice-based; the ISIC and sector are current, not dated.
* The slice and confirmatory companies are excluded as pre-registered; the remaining population may still share
  hosts/infrastructure with fit companies (not tested).

## 5. Limits

* The outcome is a first publication date, not an incident date. Median observed latencies from E06 are 91-154 days,
  so a 30 or 60 day window mostly captures incidents that occurred long before the cutoff.
* Source coverage in the windows: ransomlook supplies almost all events (about 120-175 per month); ransomwatch has no
  match after 2025-06-16; HIBP has 1-8 per month. Absence of a publication is therefore not an observed negative.
  Companies without a publication are treated as negative only within the stated window; the 12-12 Sentinela run is used
  (the pinned 12-11 run was overwritten), and 47 eligible matches have no registry link.
* Events are few (2, 78, 97), so confidence intervals are wide; the 08-31 result is not interpretable.
* Registry collection dates are the Oracle snapshot dates: one reading per company, not repeated measures over time.
  This is a retrospective reconstruction, not a prospective test.
* Deviations from the pre-registration: GPU used for the unchanged feature code; run of 12-12 instead of 12-11;
  exploratory 30-day horizon and extra controls added in the addendum; 20,000 slice excluded as 19,957 linked companies.

## 6. Artifacts

`protocolo.md` (addendum), `reconstruir.py`, `avaliar.py`, `saidas/portao_reconstrucao.json`, `saidas/resultados.json`.
Per-company cutoff files stay in `<local-path>` (mode 0600), outside git.
