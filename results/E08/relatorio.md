# E08: what the recorded data say about read repeatability and the instrument

2026-12-12. Recovers `private source revision:E08` and the later exploratory reopenings, and adds one pairing that they did not have. This analysis is exploratory: it was defined after seeing the data layout, with no pre-registration. Aggregates are in `resultados/`; target-level pairs stay in the restricted directory.

## Outcome

| Question | Status |
|---|---|
| Same target read more than once, with recorded times | Found: 77,433 targets with two TLS reads |
| Agreement between the two reads | Estimated, conditional on a selected set of targets |
| Variance of collector node, version, time and system, separately | Not identifiable |
| Repeats for modules other than TLS | Not found in the material held locally |

No coefficient here is a general repeatability of the instrument or of the IEQ.

## The observational designs

| Design | What it holds | What it can say |
|---|---|---|
| Archive main and periphery files, different dates between companies (`private source revision`) | One composed record per company and host, latest read per module | 0 company-module pairs on two dates. Date diversity between companies is not within-company repeatability |
| Test-retest of 793 companies (`estudos/ausencia_informacao`) | Two events a few hours apart, same collector, companies selected on the first read | Short-term change of read status in that selected set (TLS 2.4%, HTTP headers 7.8%, QUIC 3.9%). RDAP used different sources |
| Target list shards | 45,852 domains listed on two or more dates | Repeated listing only; no results |
| Registry read-noise tables | Batch effect inside one campaign | No target is read twice |
| Registry observations (see E09) | One collector label, `oracle-snapshot/1` | No identifiable repeated read |
| **This pairing: archive TLS read and raw results of one TLS campaign** | Same host, two read times | Below |

The current archive has exactly one record in each of the 284,452 main files, and no file keeps two read times for one host and module. The 793 retest cannot be recomputed from it; its aggregates stand as recorded.

## The new pairing

The raw results of the TLS run of campaign `1793146158895` (710 lots, 1,418,476 reads, 5 to 10 November) are held locally. They carry the collector node, the time and the collection method. The composed archive holds, for some of the same hosts, a TLS read with a different time.

| Step | Count |
|---|---|
| Distinct hosts in the campaign | 1,418,403 |
| Found in the archive | 488,796 |
| Archive read is the campaign read itself (same time): not a repeat | 411,400 rows |
| Two reads with different times, one pair per host | 77,433 (12,474 archive directories) |

In 96% of the pairs the archive read is the **later** one, by a median of 3.3 days; 94% of the archive reads are dated 11 November.

**The pairs are a selected set.** No archive read in them is an error. Of the paired campaign reads, 85% were successful and 60% used the fallback method, against 29% and 22% in the whole campaign. The rule that chose targets for a second read, and the rule that replaced values in the archive, were not recovered, so no transition count below is a rate of change in the collection.

**Time order of the status transitions.** `analisar_pares.py` tabulates status in file order (archive read, then campaign read: `status_archive_to_campaign`), which is not time order. The lag is the campaign time minus the archive time; it is negative when the archive read is the later one, as in 74,224 of the 77,433 pairs (95.9%). Read in time order (`status_chronological_first_to_second`), the 77,433 pairs split as follows (first read -> second read):

| First -> second | Pairs |
|---|---|
| ok -> ok | 65,905 |
| no session -> no session | 10,115 |
| ok -> error | 935 |
| ok -> no session | 140 |
| error -> ok | 140 |
| no session -> ok | 87 |
| no session -> error | 105 |
| error -> no session | 6 |

Transitions from failure (error or no session) to success are therefore observed: 227 pairs, against 1,075 from success to failure. In the 74,224 pairs where the archive read is the later one, 149 go from failure to success and 11 from success to no session; the 935 ok -> error pairs all lie in the 3,209 pairs where the campaign read is the later one, because an error never occurs in the archive read. Both directions exist, but the pairs are a selected set and the selection rule is unknown, so the counts say that the transitions can occur and not how often they occur in the collection. Earlier text that read the file-order labels (`ok->error`, 1,075) as success followed by failure, and concluded that failure-to-success could not be observed, was wrong and is withdrawn. The numeric results in `concordancia.json` are unchanged; the new keys only add the time order.

## Agreement

Percentages are exact agreement between the two reads; intervals are 95% percentile intervals from 2,000 resamples of archive directories. Fields other than status use pairs successful both times.

| Field | All pairs | Same method | Same method, n |
|---|---|---|---|
| Read status (ok, no session, error) | 98.2 (97.5 to 98.8) | 99.1 (98.9 to 99.3) | 76,267 |
| Maximum TLS version | 99.95 (99.93 to 99.97) | 99.97 (99.95 to 99.98) | 65,473 |
| Certificate fingerprint | 98.4 (96.7 to 99.5) | 98.7 (97.4 to 99.6) | 65,407 |
| Certificate issuer | 99.3 (98.7 to 99.7) | 99.5 (99.0 to 99.8) | 65,407 |
| Set of Shor-vulnerable suites | 99.1 (98.5 to 99.6) | 99.8 (99.6 to 99.9) | 65,473 |

When the collection method differs (1,166 pairs, 432 successful twice), read status agrees in 37% (21 to 51), the certificate fingerprint in 43% and the suite set in 0.7% (0.0 to 2.4). The maximum version still agrees in 98%. The methods therefore do not return comparable suite sets. The method was chosen by the collector as a fallback, not assigned, so this is not an effect of method alone.

Where the certificate is the same in both reads (64,754 pairs), version agrees in 99.99% and the suite set in 99.6% (99.4 to 99.8). Where it changed (1,085 pairs), the suite set agrees in 69%. A changed certificate is evidence that the observed system or endpoint changed; an unchanged one does not prove that nothing changed.

Lag matters for what is being compared. When the archive read is the older one, its age reaches weeks and certificate agreement falls to between 38% and 50%. These are different subsets, not a measured decay with time.

## Collector node, version, time and system

- **Node.** Recorded for the campaign read only. Agreement is similar across the four campaign nodes (status 98.0% to 98.6%), but each node read different targets and the node of the archive read is unknown. Node and target are not crossed. Over the whole campaign the four nodes succeeded in 29.2% to 29.9% of targets; lot assignment was not randomised.
- **Version.** Both sides carry the schema label `<private-source-path>-modular/1`. No code revision or configuration is stored per read. A version effect cannot be estimated.
- **Time.** Each host has one lag, tied to the pass that produced the second read.
- **System.** Only the certificate proxy above. DNS answer, address and path are not held for the TLS reads.
- **Repeats inside the campaign.** 73 hosts have two lines, median 52 hours apart, 17 on the same node. Status agrees in 72; only 12 were successful twice. Too few, and selected by the queue, for any rate.

No ICC, variance component or host-by-collector interaction is reported.

## What would settle it

1. Apply the same pairing to the raw results of the other modules and campaigns, if they are retrieved from the collection servers. They were not accessed here.
2. A controlled re-read: random targets, each read at least twice by crossed nodes, every read stored with code revision, method, node, time and resolved address.

For the book: two reads of the same host agree closely on the TLS version and, with the same method, on the offered suites, in a selected set a few days apart. This does not validate the simulated batch re-read of chapter 10, and it does not give the uncertainty of an IEQ.

## Reproduction

```
parear_tls.py --archive <archive> --bruto <campaign TLS run> --privado <restricted dir> --saida resultados
analisar_pares.py --privado <restricted dir> --bruto <campaign TLS run> --saida resultados/concordancia.json
```
