# E12-B and E12-C | Empirical grounding of adversarial persistence and decision utility

**Disposition.** E12-B: partial. Public measurements show that some stolen or exposed *access capability* survives for months to years. None of the sources read measures how long the *content* of intercepted data keeps value to an adversary, which is the quantity \(T_D\) stands for. E12-C: inconclusive. Public-record companies are over-represented in the upper IEQ band, but no independent outcome, intervention or cost is linked to the population, so incremental benefit and regret are not identifiable. No S2 parameter, score or E12-A result changes. E12-A was not rerun.

Both supplements are exploratory and follow [protocol.md](protocol.md), committed before the source comparisons were read, and the private source omitted.

## E12-B: how long does intercepted data keep adversarial value?

### Four quantities that are not interchangeable

1. **Residual capability**: a leaked secret or key still works.
2. **Attacker activity**: someone still tries to use what leaked.
3. **Realised harm**: fraud or compromise attributed to the data.
4. **Value of content**: what reading a captured message or record is still worth at a later date.

Harvest-now-decrypt-later needs (4) at the time decryption becomes possible. The measurements below concern (1) and (2), and only for credentials, API secrets and server keys.

### Measured results

| Source | Result | Time origin, unit, endpoint | Censoring and transfer limit |
|---|---|---|---|
| Nisenoff et al. 2023 | Five years after a breach became public, roughly half of affected accounts remained vulnerable. For one large breach it took 7.5 years for half of the vulnerable passwords to be changed. Mean vulnerability just under 5 years and maximum over 14, for passwords active at publication. | Breach publication; account-password; owner changes the password. | Observation ends in 2022. One university, accounts conditional on a successful guess, organisational password policy. Capability, not use or value. |
| Thomas et al. 2017 | 6.9% of matched Google users in third-party credential leaks had the leaked password as current password. For phishing kits, the match rate was 23.1% for the first six months of the window and 24.1% for the last six, within the margin of error. | Cross-sectional check over March 2016 to March 2017; user; password still matches. | Not a survival curve: leak age differs by file. One provider. Authors expect the leak rate to be an underestimate. |
| Onaolapo et al. 2016 | Of the unique accesses recorded to 100 decoy accounts, 80% (paste sites), 60% (forums) and 40% (malware) arrived within 25 days of the leak. Further bursts of malware-outlet accesses about 30 and 100 days after. | Leak of decoy credential; access; first visit. | Seven months of monitoring, so later accesses are unseen. Decoy webmail, no real content. Measures speed of activity, not duration of value. |
| Meli et al. 2019 | 19% of monitored secrets were removed from GitHub after 16 days; 81% were not. | Discovery of commit; secret; removal from the repository. | 16-day follow-up. Removal is neither revocation nor proof of validity. |
| Bhagavatula et al. 2020 | Of 63 participants with an account on a breached domain, 33% changed that password, 13% (of 63) within three months. | Breach announcement; participant; password change. | Small, non-representative sample; the authors claim no generalisation. |
| Durumeric et al. 2014 | 3% of HTTPS sites in the Alexa Top 1M remained vulnerable almost two months after disclosure. Of sites vulnerable at 48 h, 10% replaced certificates within the next month, and 14% of those kept the same key. | Vulnerability disclosure; site; patch or key replacement. | One vulnerability. Exposure of keys is possible, not observed. |
| Zhang et al. 2014 | Three weeks after Heartbleed, over 73% of vulnerable certificates had not been reissued and over 87% had not been revoked. | Disclosure; certificate; reissue or revocation. | Same event as above; not an independent event. |
| GitGuardian 2025 (vendor) | 70% of secrets exposed in public repositories in 2022 were reported still valid. | Exposure year; secret; validity. | Commercial report; the page read does not document sampling or the validity test. Lower evidential weight. |

### Qualitative and historical evidence

- GAO-07-737 (2007) reports that, according to law-enforcement officials, stolen data may in some cases be held for a year or more before use, and that fraud may continue for years once data are sold or posted. This is testimony. The same report found clear links to fraud in few of the 24 large breaches it reviewed.
- The Venona introduction (Benson and Warner 1996) documents state exploitation of 1940s ciphertext through a programme formally closed in 1980, with some messages unreadable after 37 years of effort. It shows that an adversary with a high-value archive can keep working on it for decades. It is one selected intelligence case and yields no rate or distribution.

### Models and assumptions (not observations)

- Blanco-Romero et al. 2026 (preprint) model the cost of retaining captured traffic and take confidentiality lifetimes such as 25 to 50 years for health records from cited literature. Their retention span follows from expert Q-day estimates. These are inputs, not measured persistence of value.
- Kumar et al. 2026 propose a retained-value model with information depreciation and an exploratory citation-based persistence analysis. Only the abstract was read (PDF refused), so no number from it is used. Citation persistence is not adversarial utility.

### Regulatory periods

Retention, custody, confidentiality and exclusivity periods are evidence of duties on a holder. They do not observe what an adversary can do with a stolen copy. Chapter 2 of the book already states this; nothing found here contradicts it.

### The pre-registered validation is not computable

The protocol asks for an integrated Brier score at least 10% below a stratified Kaplan-Meier model and absolute calibration error at most 0.10 at 1, 3, 5, 10 and 20 years. This needs prior elicited forecasts and an independent longitudinal holdout of adversarial utility by stratum. Neither exists. The sources above have different units and endpoints, none is stratified by ISIC profile or data type, and only one follows capability beyond five years. They must not be pooled into one curve. The S2 \(T_D\) values therefore remain scheme assumptions, and the E12-A sensitivity results remain the statement of how much they matter.

**Claim supported for the book:** some leaked credentials and keys remain technically usable for years, so a short-lived-value assumption is not safe in general. **Claims not supported:** any particular \(T_D\) by sector; that content value persists as long as legal duties; a decay rate for intercepted content.

## E12-C: decision utility under a budget

### Sources, linkage and denominators

The company-to-record linkage was rebuilt read-only from the registry. Both extracts matched the pinned SHA-256 values byte for byte, and [overlap.py](overlap.py) reproduced [aggregate.json](aggregate.json) exactly. No disagreement with the E02 linkage or with the historical M3 labels.

| Companies with at least one record | Registry (284,188) | Scored (248,317) | Not scored (35,871) | Scored with ISIC (236,666) |
|---|---:|---:|---:|---:|
| Any public record | 5,928 | 5,749 | 179 | 5,631 |
| REACH | 3,786 | 3,676 | 110 | 3,617 |
| Record outside REACH | 2,142 | 2,073 | 69 | 2,014 |
| Only in other source families | 1,107 | 1,073 | 34 | 1,048 |

The earlier figure of 5,928 and the E02 figure of 5,749 are the same record set at two levels: the difference of 179 is registry companies outside the frozen scored population.

### Independence audit

| Candidate outcome | Relation to the index | Verdict |
|---|---|---|
| REACH | Training target of E (19,000 fit companies, 187 positives); development data used in model choice; a confirmation part of 50,000 (677 positives) held out for H4. | Not independent of the score. The confirmation part tests ranking of the company E model, not an intervention or the IEQ. |
| Other records from RansomLook, ransomwatch, HIBP (1,035 registry companies) | Same source families and same event construct as the target. | Not independent. |
| State notices and news without a primary-source record | Different publishers, same entity resolution and the same dependence on visibility; may report the same kind of event. Only 2 registry companies have a state notice matched by domain in the title and no primary record. | Partly separated source, not an independent audit. |
| V, E, IEQ, bands | Ingredients of the index. | Excluded by protocol. |
| Cost, adopted intervention, measured loss | Absent. | Unavailable. |

Three further limits apply to every record source. Absence of a record is censored status, not a negative. The records mostly precede measurement (the book reports 94% of REACH companies with a first record published before their first collection) and the M3 labels reach December 2026, so no prospective split is available for the frozen model. The company score is a maximum over hosts, which rises with the number of hosts (private source omitted); company size and visibility plausibly raise both the host count and the chance of a public record. This comparison does not adjust for either.

### The admissible comparison: coverage at equal company count

The protocol allows one descriptive comparison: the whole upper band (IEQ at least 80; 102,077 companies, 43.1% of the 236,666) against the expected number of record companies under uniform selection of the same number, overall and keeping the number selected in each of 14 sector categories. The band is an S2 category used to keep ties intact; it is not a budget set by an organisation, and one company is not one unit of cost.

| Record group | Companies | In band | Share | Uniform expectation | Sector-conditional expectation |
|---|---:|---:|---:|---:|---:|
| Any public record | 5,631 | 3,019 | 53.6% | 2,428.7 | 2,295.0 |
| REACH | 3,617 | 1,898 | 52.5% | 1,560.1 | 1,449.7 |
| Record outside REACH | 2,014 | 1,121 | 55.7% | 868.7 | 845.3 |
| Same source families, outside REACH | 966 | 489 | 50.6% | 416.6 | 362.1 |
| Only other source families | 1,048 | 632 | 60.3% | 452.0 | 483.2 |
| State notice, no primary record | 1,009 | 611 | 60.6% | 435.2 | 465.8 |
| State title-domain match, no primary record | 2 | 1 | 50.0% | 0.9 | 0.7 |

Observed counts exceed both expectations by roughly 20% to 40% in every group of meaningful size, including the groups with no primary-source record. These are finite-population descriptions of where published records fall. They are not precision, recall of incidents, discrimination against confirmed negatives, or avoided loss. The figures include companies used to fit M3. No significance test was run.

### What is not identified

| Comparator or estimand in the protocol | Status |
|---|---|
| Usual practice | Not observed. |
| Priority by independent risk or impact assessment | No such assessment is linked. |
| Regulatory priority | No independent ordering is linked, and \(T_D\) already enters the index. |
| Cost-based or uniform allocation | No costs. Uniform selection by count gives the coverage table only. |
| Incremental net benefit, regret, harm margin | Not identifiable without interventions, costs and follow-up. |

The success criterion (lower 95% limit of incremental benefit above zero) cannot be evaluated. The result is neither evidence that IEQ-guided allocation helps nor evidence that it does not.

### What would make it testable

The private source omitted stands: participating organisations fix unit, action, cost, window and audited outcome before seeing scores, under randomised or staggered assignment. For E12-B it requires elicitation plus an independent longitudinal holdout. Both need participants and consent that do not exist.

## Sources and what was read

All accessed 12 December 2026. "Passages" means the named parts of the text, not the whole work.

| Source | Identifier | Read |
|---|---|---|
| Nisenoff et al., A two-decade retrospective analysis of a university's vulnerability to attacks exploiting reused passwords, USENIX Security 2023 | [usenix.org](https://www.usenix.org/conference/usenixsecurity23/presentation/nisenoff-retrospective) | Abstract, introduction, vulnerability-duration passages, limitations. |
| Thomas et al., Data breaches, phishing, or malware?, CCS 2017 | [10.1145/3133956.3134067](https://doi.org/10.1145/3133956.3134067) | Abstract; password match-rate section. |
| Onaolapo, Mariconti, Stringhini, What happens after you are pwnd, IMC 2016 | [10.1145/2987443.2987475](https://doi.org/10.1145/2987443.2987475) | Abstract; time from leak to first access; start of limitations. |
| Meli, McNiece, Reaves, How bad can it git?, NDSS 2019 | [10.14722/ndss.2019.23418](https://doi.org/10.14722/ndss.2019.23418) | Introduction passages; secret-lifetime section. |
| Bhagavatula, Bauer, Kapadia, (How) do people change their passwords after a breach? | [arXiv:2010.09853](https://arxiv.org/abs/2010.09853) | Abstract, result passages, limitations. |
| Durumeric et al., The matter of Heartbleed, IMC 2014 | [10.1145/2663716.2663755](https://doi.org/10.1145/2663716.2663755) | Abstract and introduction passages. |
| Zhang et al., Analysis of SSL certificate reissues and revocations in the wake of Heartbleed, IMC 2014 | [10.1145/2663716.2663758](https://doi.org/10.1145/2663716.2663758) | Abstract and introduction passages. |
| GitGuardian, Why exposed secrets stay valid | [blog.gitguardian.com](https://blog.gitguardian.com/why-exposed-secrets-stay-valid) | Web article. |
| GAO-07-737, Personal information: data breaches are frequent, but evidence of resulting identity theft is limited | [govinfo.gov](https://www.govinfo.gov/content/pkg/GAOREPORTS-GAO-07-737/html/GAOREPORTS-GAO-07-737.htm) | Summary and the passage on obstacles to linking breaches and theft. |
| Benson and Warner (eds.), Venona, 1996, front matter | [cia.gov](https://www.cia.gov/resources/csi/static/Venona-Front-Matter-Introduction-chronology-abbreviations.pdf) | Passages on programme closure and exploitability. |
| Blanco-Romero et al., On the practical feasibility of harvest-now, decrypt-later attacks | [arXiv:2603.01091](https://arxiv.org/abs/2603.01091) | Retention-cost and assumption passages. |
| Kumar et al., Quantifying attacker payoff in harvest now, decrypt later attacks | [10.62915/2472-2707.1348](https://doi.org/10.62915/2472-2707.1348) | Abstract only. |

The search was targeted, not systematic: web search plus the titles in the book's bibliography file. It does not establish that no longitudinal study of content value exists. The institutional reference library and Drive libraries were not queried in this work stream. None of these sources was added to the bibliography here.

## Reproduction

From a restricted directory, with read-only access to the registry:

1. Run `E02/extrair_vinculos.sql` of private revision with `psql -XAt`, and [linkage.sql](linkage.sql) with `psql -XqAt -v ON_ERROR_STOP=1`.
2. Run [overlap.py](overlap.py) with `--scores`, `--e02`, `--base` (historical M3 base matrix), `--confirmation` (confirmation indices) and `--registry`; NumPy 2.2.6. It stops on any hash mismatch.

The extracts are row level and stay outside git. The expected hashes are in `aggregate.json`. A later registry snapshot will fail the hash check.
