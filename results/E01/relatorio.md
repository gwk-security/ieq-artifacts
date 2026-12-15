# E01: informational dependence between V and E

**Disposition: completed as an observational, descriptive study, with the limits below.** V and E are statistically
associated in the eligible host population and, more weakly, among the critical hosts chosen by maximum-based
aggregation. Nothing here is causal.

## Question, protocol and data

V is the KEX-derived score (two levels, 0.35 and 1.0). E is the 21-signal M3 exposure score, discretised in ten bins
whose edges are the deciles of E over eligible hosts. Estimates are plug-in mutual information (MI) and conditional
MI given (sector, ISIC) (CMI), in bits. Intervals are 95% percentile intervals from 2,000 company bootstrap replicates
(seed 20261212), with critical host selection repeated inside each replicate.

`protocolo.md` is identical to the version committed in `private source revision`, before any estimate of this reconstruction. The
marginal MI of the frozen critical hosts was already known from an earlier study (0.07566 bits, with its own cut points;
reproduced here), so the preregistration was not blind to that value.

Acceptance: for all 248,317 companies, the reconstructed V, E and IEQ of the critical host equal the frozen values
exactly (`outputs/acceptance.json`). 40,246 companies have more than one host at the maximum IEQ (16,108 after the
second criterion), so the producer's tie-break decides which host is compared there.

**Coverage.** Eligible hosts are the 1,502,930 with a KEX state, out of 3,059,987 candidates: 1,550,826 still await the
KEX module and 6,231 were not read. "All hosts" below means all eligible hosts, about half of the candidates.

## Main results

| Population | MI | 95% percentile | CMI | 95% percentile |
|---|---:|---:|---:|---:|
| Eligible hosts (one weight per host) | 0.1557 | [0.1453, 0.1663] | 0.1688 | [0.1639, 0.1834] |
| Critical hosts (one per company) | 0.0752 | [0.0735, 0.0769] | 0.0827 | [0.0838, 0.0874] |
| Eligible hosts, one total weight per company | 0.1268 | [0.1250, 0.1285] | 0.1281 | [0.1280, 0.1315] |

The mean of E is lower at V = 1 than at V = 0.35 (by 0.063 over hosts and 0.058 over critical hosts). The association
must not be read as "higher V implies higher E".

## Why a point estimate falls outside its percentile interval

This is the expected behaviour of the plug-in estimator under the bootstrap, not an implementation error. The plug-in
MI has a **positive** finite-sample bias. A bootstrap replicate estimates from a resample of the observed table, so it
adds roughly that bias a second time. The percentile interval is therefore centred near the point estimate plus one
bias, while the point estimate itself already sits about one bias above the population value.

| CMI | Point | Bootstrap mean minus point | Bootstrap SD | Jackknife bias | Miller-Madow (independent units) | Draws at or below point |
|---|---:|---:|---:|---:|---:|---:|
| Eligible hosts | 0.1688 | 0.0050 | 0.0050 | 0.0075 | 0.0006 | 15.7% |
| Critical hosts | 0.0827 | 0.0028 | 0.0009 | 0.0033 | 0.0027 | 0.3% |

- **Bias under independence.** Shuffling V within each stratum, which makes the true CMI zero, still gives a mean
  plug-in CMI of 0.0040 bits for critical hosts (0.0008 for hosts treated as independent units).
- **Bootstrap distribution.** It is close to symmetric (skewness 0.05 for hosts, -0.04 for critical hosts). The
  displacement is a shift, not a skewed tail. For critical hosts the shift is about three bootstrap SDs.
- **Sparsity.** The bias comes from the total number of occupied cells (920 degrees of freedom over 182 strata for
  critical hosts), more than from the smallest strata. The 54 strata with fewer than 20 companies hold 358 companies
  and contribute 0.0005 bits to CMI; restricting to the other strata gives 0.0823. For hosts, 24 strata have fewer
  than 20 hosts, holding 218 hosts.
- **Clustering.** For hosts, the Miller-Madow value assumes independent hosts and is far too small. The company-level
  bootstrap and jackknife (200 groups of companies) give a bias about ten times larger, and disagree with each other
  (0.0050 and 0.0075), so the host-level correction is uncertain.

### Alternative intervals (exploratory, added after seeing the results)

The preregistered percentile intervals above stand. These are reported beside them.

| CMI | Percentile (preregistered) | Basic (reverse percentile) | Bias-corrected point and normal interval |
|---|---:|---:|---:|
| Eligible hosts | [0.1639, 0.1834] | [0.1541, 0.1736] | 0.1638 [0.1540, 0.1735] |
| Critical hosts | [0.0838, 0.0874] | [0.0781, 0.0817] | 0.0799 [0.0781, 0.0817] |

The bias correction uses the bootstrap bias. It is a first-order correction and does not address discretisation.
Marginal MI has negligible bias (at most 0.0004 bits) and the alternatives barely differ.
`outputs/diagnostics.json` holds every population and contrast.

## Selection versus weighting

All populations contain the same 248,317 companies and the same 182 strata, with one stratum per company. The host
population weights each company by its number of eligible hosts; the critical host population weights each company
once. The hosts are very unevenly distributed: the top 1% of companies holds 32.5% of them. A raw difference between
the two populations therefore mixes selection and weighting.

To separate them, two intermediate populations are used: all hosts with one total weight per company, and critical
hosts weighted by the company's number of hosts.

| Path | Component | MI | CMI |
|---|---|---:|---:|
| Total | critical minus hosts | -0.0806 [-0.0912, -0.0704] | -0.0860 [-0.0980, -0.0783] |
| A | weighting: company-weighted hosts minus hosts | -0.0289 [-0.0395, -0.0189] | -0.0406 [-0.0537, -0.0344] |
| A | selection: critical minus company-weighted hosts | -0.0516 [-0.0528, -0.0504] | -0.0454 [-0.0454, -0.0429] |
| B | selection: host-count-weighted critical minus hosts | -0.1455 [-0.1563, -0.1349] | -0.1420 [-0.1521, -0.1330] |
| B | weighting: critical minus host-count-weighted critical | 0.0649 [0.0623, 0.0670] | 0.0560 [0.0517, 0.0571] |

**The split is path dependent.** Selection lowers dependence under both weightings, but its size is about -0.05 bits
with company weights and -0.14 bits with host weights, and the weighting term changes sign between paths. There is no
unique "share due to selection". For a like-for-like statement about critical host selection, use path A's selection
row: same companies, same company weights, same strata. The CMI rows are differences of biased estimates with unequal
bias; see `diagnostics.json` for corrected values.

Stratum composition is a smaller part of the weighting term: reweighting the within-stratum host values to company
stratum shares moves host CMI from 0.1688 to 0.1602. The share of V = 1 also differs: 64.4% of hosts, 57.4% with
company weights, 71.3% of critical hosts.

## Sensitivity

| Variant (CMI unless stated) | Hosts | Critical hosts |
|---|---:|---:|
| 4 host quantile bins | 0.1401 | 0.0729 |
| 20 host quantile bins | 0.1793 | 0.0888 |
| Sector only | 0.1597 | 0.0784 |
| Strata with at least 30 companies | 0.1683 | 0.0821 |
| Known ISIC only | 0.1712 | 0.0835 |

The level depends on the number of bins, partly through resolution and partly through bias. The contrast between hosts
and critical hosts keeps its sign and its rough size in every variant.

## Ablations

Each row removes one acquisition group from M3, without refitting, recomputes E and repeats critical host selection.
V is unchanged. "Own bins" uses the deciles of the ablated E instead of the full-score deciles, which separates a shift
of the score's scale from a change of association.

| Removed group | Critical host changes | Host MI, full bins | Host MI, own bins | Critical MI, full bins | Critical MI, own bins |
|---|---:|---:|---:|---:|---:|
| None (full M3) | 0 | 0.1557 | 0.1557 | 0.0752 | 0.0752 |
| HSTS | 7,802 | 0.1593 | 0.1594 | 0.0797 | 0.0794 |
| Content Security Policy | 4,483 | 0.1611 | 0.1612 | 0.0759 | 0.0760 |
| X-Content-Type-Options | 8,124 | 0.1643 | 0.1623 | 0.0801 | 0.0800 |
| Self-signed certificate | 1,637 | 0.1524 | 0.1361 | 0.0723 | 0.0715 |
| Certificate expiry | 13,204 | 0.1505 | 0.1513 | 0.0713 | 0.0713 |
| Six web header, cookie, CDN and tenancy signals | 17,244 | 0.1278 | 0.1271 | 0.0629 | 0.0620 |
| Certificate SAN count | 2,656 | 0.1558 | 0.1375 | 0.0760 | 0.0746 |
| CAA and email authentication | 50,477 | 0.1792 | 0.1796 | 0.1059 | 0.1057 |
| DNSSEC | 0 | 0.1549 | 0.1542 | 0.0736 | 0.0734 |
| Exposed administrative ports | 907 | 0.1497 | 0.1553 | 0.0725 | 0.0743 |
| Exposed administrative UDP | 1,932 | 0.1705 | 0.1690 | 0.0765 | 0.0766 |
| Domain expiry | 51 | 0.1806 | 0.1620 | 0.0777 | 0.0777 |
| Domain locks | 366 | 0.1643 | 0.1635 | 0.0755 | 0.0754 |
| Public infrastructure blast radius | 16,428 | 0.1159 | 0.1148 | 0.0599 | 0.0584 |
| OCSP stapling | 18,718 | 0.0911 | 0.1049 | 0.0426 | 0.0478 |

Removing OCSP stapling, the public infrastructure blast radius or the six-signal group lowers the dependence most.
Removing CAA and email authentication raises it. CMI, and the variant that keeps the original critical host fixed, are
in `outputs/ablations.json`. For the self-signed certificate, SAN count, domain expiry and OCSP groups the choice of
bins moves host MI by more than 0.01 bits, so their full-bin deltas partly reflect a change of scale. The ablations
have no intervals, are not additive, and do not measure the causal effect of a signal. OCSP stapling is fully observed
in only 534,788 of the eligible hosts.

## Correction to an earlier statement

An intermediate E01 report (private revision, `E01/relatorio.md`) said that the plug-in estimator tends to
**underestimate** MI in finite samples. That is wrong for this estimator. The plug-in underestimates entropies, but its
MI, a difference in which the joint entropy is subtracted, is biased **upward**: it is positive on average even under
independence.

## Limits

- Observational and descriptive; no causal or HNDL-exposure claim.
- Only hosts with a measured KEX state (about half of the candidates). Missingness is not modelled and may be related
  to V or E.
- E is discretised: these are not estimates of the MI of the continuous score. V has only two levels.
- Missing signal groups enter M3 through an absence offset, so acquisition coverage is part of the measured E.
- No significance test or threshold of practical importance was applied.
- Bootstrap intervals cover company sampling variation only, not measurement error, classification error or the
  estimation of V's weight and of M3.

## Reproduction

Order: `codigo/replay.py --extract --reconstruct`, `codigo/inputs.py`, `codigo/analise.py`, `codigo/diagnostico.py`.
Host-level intermediates stay in restricted storage outside the repository. The acceptance, dependence and bootstrap
results were produced with Python 3.13 and NumPy 2.5; the ablations and diagnostics with Python 3.12 and NumPy 2.4,
which reproduced the published points and percentile intervals to within 1e-12.
