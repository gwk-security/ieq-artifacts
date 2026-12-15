# E12 | ISIC lineage and intersectoral sensitivity

The registry reconstruction matched the frozen NPZ on **248,317 of 248,317 companies (100%)**, both as code sets and as exact text. The population included 11,651 companies without a recorded ISIC code, 104,539 with one code and 132,127 with multiple codes. The two saved lineage checks agree on these counts and record zero ambiguous or missing reference links and zero mismatches. Exact text equality allows reuse of the frozen ISIC field for the counterfactual, including its full multi-code lists and their order. [Registry reconstruction](relatorio-linhagem.md) · [Lineage aggregate](saidas/linhagem-agregado.json) · [Independent lineage checkpoint](saidas/auditoria_linhagem.json)

## S2 coverage

Code resolution follows `private source omitted@private source revision`. Each numeric code resolves to the most specific available profile and a section letter expands into its divisions. The company uses the **maximum available $T_D$** in each horizon scenario and the **minimum operational θ** across its resolved profiles. The local cross-check against the canonical resolver covered all 155 distinct code sets in the frozen population and matched the profiles, three horizons and θ on every set. [Pre-registration](protocolo.md) · [Profile and comparison specification](contrafactual-protocolo.md) · [Profile table](mapa-perfis-isic.csv)

| Coverage | Companies |
|---|---:|
| Target population | 248,317 |
| Scorable under S2 | 236,666 |
| Scorable under S2 with at least one profile lacking a horizon | 36 |
| Scorable if each resolved profile must supply a horizon | 236,630 |
| Outside the S2 comparison because ISIC is empty | 11,651 |

The original worktree's stricter eligibility rule excluded 36 multi-code companies because each includes profile 99 (ISIC section U), which has no approved horizon. Each company also has another profile with an approved horizon. S2 takes the maximum over available horizons and includes profile 99 in the θ minimum. The supplemental run verified the coverage difference without assigning a horizon to profile 99. The original worktree also used a recalculated central IEQ as its comparison baseline and divided inversions by pairs strictly ordered in both scores. The consolidated analysis uses the frozen M3 IEQ as its reference and divides inversions by pairs strictly ordered in that reference. Those choices produce different estimands. [Coverage reconciliation and matrices](saidas/contrafactual-3x3.json)

## Counterfactual

The analysis holds frozen M3 V and E fixed. The 3 × 3 grid uses the same 236,666 scorable companies in every cell. It reproduced the seven existing point estimates and added the two missing central-horizon θ sensitivities and all nine class-transition matrices. The earlier stratified bootstrap results remain available with 1,000 resamples per ISIC section. Companies can belong to multiple sections, and the intervals describe variation from company resampling within each section. [Saved report and intervals](relatorio-intersetorial.md) · [Supplemental grid](saidas/contrafactual-3x3.json)

| $T_D$ scenario | θ multiplier | Reference-ordered pairs inverted | Companies changing IEQ band |
|---|---:|---:|---:|
| Low | 0.5 | 21.4590% | 95.1421% |
| Low | 1 | 20.2001% | 96.4811% |
| Low | 2 | 19.4730% | 96.7393% |
| Central | 0.5 | 1.7745% | 32.4242% |
| Central | 1 | 0.00000462% | 0.2497% |
| Central | 2 | 1.6733% | 34.7845% |
| High | 0.5 | 11.6431% | 51.3973% |
| High | 1 | 16.4156% | 36.5638% |
| High | 2 | 17.4291% | 41.3976% |

At central $T_D$ and base θ, 591 companies changed band and 1,290 pairs inverted. The full grid fails the pre-registered stability criterion of at most 5% pair inversions and at most 10% band changes in every scenario. The ranking and band results quantify sensitivity of the IEQ to its own parameters. E12-B remains pending for external evidence about the persistence of adversarial value. E12-C remains pending for a comparison of intervention decisions against independent outcomes under a fixed budget. [Protocol and interpretation limits](protocolo.md)

## Regulatory evidence for $T_D$

The pinned panel's `<private-source-path>` records the legal text, jurisdiction, record scope and applicability. For example, its entry for 7 CFR § 205.103(b)(4) records a 5-year minimum for specified records of certified organic operations. Its entry for 17 CFR § 240.17a-4(a) records a 6-year minimum for designated records of covered entities. These entries support the specified retention obligations. The separate profile table uses evidence and judgment about the useful lifetime of particular data to an adversary. It includes explicit stress horizons and leaves the horizon unavailable for profiles 97, 98 and 99. This review used the source checks recorded in the pinned panel inventory and did no fresh legal retrieval. private source omitted · private source omitted

## Provenance and reproduction

- 
- Original commits `private revision` and `private revision` record the pre-registration. `b617fc9` reports the registry reconstruction. `private revision` records the S2 comparison rules before the intersectoral execution at `4f685d2`.
- Worktree `0-delegate-440ad5821f8f-37` supplied the original protocol and the second lineage aggregate. Its saved strict counterfactual `E12/saidas/resultados_integral.json` has SHA-256 `c16b8b882e25c7fd8a286fd374c5da9cc13228e9f3608d628fb2a84931e8892a`. Worktree `0-delegate-440ad5821f8f-49` supplied the registry reconstruction, and `0-delegate-269b2f816ec4-2` supplied the S2 counterfactual and bootstrap. The aggregate from that counterfactual is byte-identical to its restricted local copy.
- The E12 deliverables contain aggregate results, protocols and code. The resumed run used local checkpoints and the frozen NPZ. It made no registry or Oracle queries and used no network collection or GPU. The external inventory at `<local-path>` still has the previous status. The §7 update is staged as an applicable [inventory patch](inventario-secao-7.patch) inside the assigned worktree.

Run the supplemental verification with local NumPy and SciPy and a fresh output path. It checks the frozen input and lineage hashes before calculating the grid. It compares the existing point estimates and leaves the bootstrap checkpoint intact.

```sh
python -B E12/contrafactual_intersetorial.py --suplemento E12/saidas/reproduced-3x3.json
cmp E12/saidas/contrafactual-3x3.json E12/saidas/reproduced-3x3.json
```
