#!/usr/bin/env python3
"""Plot the frozen H4 consolidation: mean/seed M3, single-run bagging and seed spread."""
from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

os.environ.setdefault("SOURCE_DATE_EPOCH", "0")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "livro/figuras"))
import estilo  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

DATA = ROOT / "livro/figuras/dados/cap14_h4.csv"
OUT = Path(__file__).resolve().parent


def main() -> None:
    estilo.aplicar()
    plt.rcParams["figure.constrained_layout.use"] = False
    with DATA.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(line for line in stream if not line.startswith("#")))
    n = [int(row["n"]) for row in rows]
    m3 = [float(row["m3_mean_auc"]) for row in rows]
    spread = [float(row["m3_sd_auc"]) for row in rows]
    bag = [float(row["bag_auc"]) for row in rows]
    frozen_n = 19000
    frozen_auc = float(next(row["m3_seed_auc"] for row in rows if int(row["n"]) == frozen_n))
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(estilo.LARGURA_TEXTO, 90 * estilo.MM), sharex=True,
                                 gridspec_kw={"height_ratios": [2.3, 1]})
    fig.set_constrained_layout(False)
    ax.set_xscale("log")
    ax.errorbar(n, m3, yerr=spread, color=estilo.SERIE[0], marker="o", capsize=3,
                label="M3 mean ± SD across five seeds")
    ax.plot(n, bag, color=estilo.SERIE[1], marker="s", linestyle="--",
            label="Bagging, one run per size")
    ax.scatter([frozen_n], [frozen_auc], marker="D", s=40, color=estilo.SERIE[2], zorder=5,
               label="Frozen slice (19,000; seed 20261108)")
    ax.set_ylabel("AUC")
    ax.set_ylim(.675, .745)
    ax.legend(loc="upper left")
    bx.plot(n, spread, color=estilo.SERIE[0], marker="o")
    bx.set_xscale("log")
    bx.set_ylabel("M3 AUC SD")
    bx.set_xlabel("Training sample size (companies; log scale)")
    bx.set_ylim(0, max(spread) * 1.4)
    bx.annotate("Dispersion between seeds, not a confidence interval", xy=(.5, -.6), xycoords="axes fraction",
                ha="center", va="top", fontsize=8, color=estilo.TINTA_2)
    fig.subplots_adjust(hspace=.16, bottom=.17, left=.12, right=.98, top=.98)
    fig.savefig(OUT / "H4_curva_aprendizagem.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(OUT / "H4_curva_aprendizagem.png", dpi=200, metadata={"Software": None})
    plt.close(fig)
    print(f"wrote {OUT / 'H4_curva_aprendizagem.pdf'}")


if __name__ == "__main__":
    main()
