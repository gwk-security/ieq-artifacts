<p align="center">
  <a href="https://gwksecurity.com">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset=".github/gwk-logo-light.png">
      <img alt="GWK Security" src=".github/gwk-logo-dark.png" width="320">
    </picture>
  </a>
</p>

<h1 align="center">IEQ 2026-S2: scientific artifacts</h1>

The Quantum Exposure Index (IEQ) is a score of exposure to quantum-breakable cryptography, computed from publicly
observable signals of an organisation's internet hosts. The results are descriptive and conditional on the observed hosts,
the acquisition, assigned data-confidentiality horizons and retrospective public incident records. They are **not** a
prospective probability of compromise, a causal effect or a validated decision benefit.

Protocols, analysis code, aggregate results (including negative, partial and inconclusive ones) and figure generators that
support the book and the technical report.

## What can be reproduced from this repository alone

```sh
./reproduce_figures.sh
```

regenerates **all 31 figure files used by the book** from aggregate tables: 29 by `livro/scripts/gerar_figuras.py`, one by
`livro/figuras/cap14_h4/plotar.py` (same data; label placement can differ with the Matplotlib version) and one by
`estudos/incidente_alvo/scripts/figuras_incidente.py`. Aggregate values in the report and book tables can be compared with
the files in `results/`, `aggregates/` and `estudos/`.

## What cannot

Everything that fits or scores a model (M3 refits, host-level resampling, read repeatability, linkage adjudication, incident
reconstruction) needs company-level or host-level inputs that are not released. The scripts in `code/` show what was run;
machine paths are replaced by placeholders such as `<local-path>`. No synthetic data are supplied in place of the real data.

## Contents

| Path | Content |
|---|---|
| `protocols/` | pre-registrations and protocols |
| `code/` | analysis code |
| `results/` | aggregate outputs and study reports; `historico_original/` keeps the original outputs of each study |
| `aggregates/` | aggregate tables behind the report |
| `estudos/` | files cited by path in the book |
| `livro/` | figure generators and their aggregate data |
| `LIMITATIONS.md` | limits of the evidence |

Many study documents are in Portuguese, the working language of the research. Cells with fewer than 20 units are suppressed
where the source applied that rule.

## Verify integrity

```sh
sha256sum -c SHA256SUMS.txt
```

## Companion publications

- **Book:** *Quantum Exposure of Internet-Facing Systems: Measurement, Calibration, and Empirical Analysis* (IEQ 2026-S2 Edition), published by GWK Security (Zenodo archival edition).
- **Technical reports:** IEQ Technical Report series (2026-S1, DOI `10.5281/zenodo.18139608`; 2026-S2, Zenodo archival edition).

## About GWK Security

[GWK Security](https://gwksecurity.com) develops quantitative intelligence for cryptographic and quantum exposure.

## Licence

Aggregate tables, protocols, study reports, and figure datasets are licensed under **CC BY 4.0**. Analysis and figure-generation scripts (`.py`, `.sql`, `.sh`) are licensed under **Apache-2.0**. Bundled typefaces retain their **SIL Open Font License 1.1** terms. GWK Security's proprietary scanning engine, collection infrastructure, and non-public company- or host-level records are excluded. See [`LICENSE`](LICENSE) for details.
