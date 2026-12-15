# E06 — Quantification of observation, publication and linkage of REACH

**Disposition: partial for observable mechanisms; inaccessible for incidence and global capture probability.** The v2 pre-registration was committed in `private revision` before the inspection of schemas and of the new aggregates. No network collection or execution of the Sentinela occurred. M3, H4 and the frozen results were preserved.

## Estimands and date sources

For each REACH record, the required estimands are `D_ocorrência`, `D_publicação` and `D_vínculo`. The frozen `casamentos.parquet` has `fonte`, `via`, `data_publicacao` and `run_id`, but has no occurrence date field, no individual first-publication timestamp nor individual linkage timestamp. Of the 12,124 matching records in the summary, the aggregated query found 12,119 with `data_publicacao` and 5 without a date; by source, see `resultados/temporalidade_vinculos.csv`. The date declared per source does not necessarily mean first publication: RansomLook/Ransomwatch use the discovery/post date; official bodies use reporting or publication fields; news uses the feed date; HIBP uses breach/entry dates.

The maximum timestamp that can be attributed to the linkage is the end of the frozen execution, `2026-12-11 06:05:09 -03:00`. It locates the resolution batch, but not when each company-domain pair was created. There is no key in the matches that allows linking each row, without ambiguity, to the raw record that contains the occurrence. Hence it is not possible to produce a table of three dates per row, nor the occurrence→publication latency of each REACH record.

### Latency in the raw records with two date fields

We computed aggregated statistics of the state and HIBP raw files, without names, slugs, domains or identifiers in the result. They are intervals in the source file and were not linked to the individual records of the parquet; therefore, they must not be interpreted as a representative estimate of the latency of all REACH records. Negative latencies were counted and excluded from the main distribution.

| Source | Valid pairs | Median (Q1–Q3), days | Interpretation of the second date |
|---|---:|---:|---|
| CA | 4,993 | 135 (64–256) | `Reported Date`, reporting date; not a web timestamp. Occurrence intervals use the first declared endpoint. |
| WA | 1,554 | 154 (76–257) | `DateSubmitted`, submission; not a web timestamp. |
| DE | 299 | 91 (54–203) | `Reported Date`, reporting date; not a web timestamp. Intervals use the first endpoint. |
| TX | 624 | 152 (76–283) | `Published_at_AG_website_Date__c`, declared publication; best available publication proxy. |
| HIBP | 1,061 | 128 (18–616) | `AddedDate`, entry into the service; exposure to breach, not ransomware, so outside the REACH ransomware estimate. |

CA had 22 negative differences and WA 5, kept in the artifact as date inconsistencies and excluded from the quantiles. RansomLook and ransomwatch only offer `discovered`, without a structured occurrence date; news provides `pubDate` but the occurrence in the text is variable and was not extracted; VT/DE have no per-record linkage key in the parquet. For these sources, latency is **not estimable** with the current fields. TX has a better-defined source latency, but there is no key that associates the 624 pairs to REACH rows.

## Probability of correct linkage

The methods were grouped according to the field `via`: domain (2,861 candidates according to counts per via in the summary), name (2,326), single word (1,569) and news (103). They are counts of companies per via, not validation denominators, and may overlap between methods. The links file does not contain an adjudicated label or reference sample. There is also no independent truth in the inventory that allows classifying the matches. Thus, the adjudicated number is zero for each method; PPV/probability of correct linkage and the respective intervals are not identifiable.

No manual audit was done: selecting examples and comparing them with the rule itself or the very file from which the match came would be circular validation. There is no frozen independent base to confirm entity, brand, subsidiary and domain. A manual sample will only be informative with an independent reference; the card in `E06/cartao_pendente.md` describes the need for protected adjudication. No company identifier was included in the versioned derivatives.

## Capture-recapture and sensitivity

The frozen estimate was not recomputed: US window 2021-09-01 to 2026-12-11; list A (RansomLook ∪ ransomwatch) 1,504, list B (five official registries) 708, overlap 231, union 1,981; eligible population 65,721; archived Chapman 4,598 (95% CI 4,153–5,044). HIBP does not compose the ransomware estimate. The values are not validated incidence: common case definition and linkage error were not confirmed.

The dependence analysis keeps the archived cells fixed (`n10=1,273`, `n01=477`, `n11=231`) and varies the capture OR. `N=n10+n01+n11+OR·n10·n01/n11` is a two-list scenario, not an estimate of OR. Under OR 0.25; 0.5; 1; 2; 4, the scenario total is 2,638; 3,295; 4,610; 7,238; 12,496, respectively. OR=1 represents independence in the table; the range is large and does not choose a true estimate.

| Assumption | Sensitivity / available evidence | What is not identified |
|---|---|---|
| Conditional independence | OR 0.25–4: scenario `N` of 2,638–12,496. | Real OR and net direction of the dependence. |
| Homogeneity | Archived aggregated Chapman 4,598 versus archived sum of estimable strata 4,229 (difference 369, ~8%). Three bands without an estimate include 23,488/65,721 companies (35.7%). | Residual heterogeneity and total for bands without sufficient overlap. |
| Closed population / temporal coverage | Already registered scenarios of relative observation multiplier 1×, 2×, 5×, 10× produce the same label ratios under constant incidence. They are illustrations, not a correction of `N`. | Entry/exit of cases, publication delay and real relative coverage per period. |
| Common case definition | A/B is the archived comparison; official sources record breaches under their own jurisdiction and extortion lists record posts. HIBP excluded as a third census. | Fraction of cases that simultaneously satisfies the definitions and false positives per list. |
| Correct linkage | There is no adjudicated sample nor PPV per method; a unique domain in the base reduces observed ambiguity, but it is not validation. | Number of false merges/misses and effect on the cells and on `N`. |

Additional quantitative sensitivity to the last three assumptions would require unobserved input parameters; inventing error or entry/exit rates would be false precision. The magnitude of these sensitivities remains unidentified. The Chapman estimate depends jointly on these assumptions and cannot be interpreted as a census or prevalence.

## Controls and identifiability

There is no positive control confirmed by independent adjudication nor confirmed negative control. A published match does not by itself confirm the incident definition; silence in any observer does not confirm absence. Therefore, sensitivity, specificity, overall PPV, true incidence and `P(correct capture | incident)` are not estimable. `Y_REACH = I·D·P·L` only holds under perfect specificity; in general there are false positives. Observed positives and absence of correspondence do not separate incidence from detection, publication and linkage.

## Reproduction, privacy and review

- `python3 E06/analise_timing_linkage.py` generates the aggregated CSVs of temporality, latency proxies and validation status; it reads only the frozen files and does not write individual rows.
- `E06/resultados/sensibilidade_or.csv`, `sobreposicao.csv`, `ransomlook_posts_ano.csv` and `cenarios_temporais.csv` are literal reproductions of the artifacts of the historical commit `private revision`; they were not recomputed nor altered.
- No name, domain, slug, CNPJ or personal/company identifier was written in derivatives of this front. No per-company data was copied to GitHub.

**Conclusion:** E06 is partial for mechanisms, declared dates and scenarios; the correct linkage probability per method and individual latency are inaccessible in the current collection. Incidence and total correct capture remain unidentifiable. It does not alter M3, H4 or historical results.
