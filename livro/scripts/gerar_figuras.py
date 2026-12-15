#!/usr/bin/env python3
"""Canonical generator of the data figures of the IEQ book (private source omitted).

Each figure is a function registered in FIGURAS. It reads its data from livro/figuras/dados/<arquivo>.csv, whose
header says where each number comes from, and writes livro/figuras/<capitulo>/<nome>.pdf (vector, what the book
includes) and a preview in livro/figuras/previas/<nome>.png. Before writing, it measures the boxes of all text of the figure and
rejects it if two texts overlap or if any goes outside the area: a rejected figure is not written.

The style comes only from livro/figuras/estilo.py. A hand-drawn data chart inside a chapter is forbidden.

    .venv/bin/python livro/scripts/gerar_figuras.py                  # all
    .venv/bin/python livro/scripts/gerar_figuras.py repetibilidade   # one
"""
import csv
import sys
from decimal import Decimal
from collections import Counter
from pathlib import Path

import os  # noqa: E402
os.environ.setdefault("SOURCE_DATE_EPOCH", "0")   # reproducible output: no date in the metadata
LIVRO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIVRO / "figuras"))
import estilo  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.text import Text  # noqa: E402
from matplotlib.backends.backend_pdf import PdfFile  # noqa: E402


def _prefixo_estavel(charset):
    """matplotlib 3.11 randomizes the prefix of the name of embedded fonts (hash of a dict_values object, which changes at each
    execution). Here the prefix comes from the characters actually used: same figure, same file, byte for byte."""
    import hashlib
    import string
    n = int(hashlib.sha256(",".join(map(str, sorted(charset))).encode()).hexdigest(), 16)
    letras = ""
    for _ in range(6):
        n, r = divmod(n, 26)
        letras += string.ascii_uppercase[r]
    return letras + "+"


PdfFile._get_subset_prefix = staticmethod(_prefixo_estavel)

DADOS = LIVRO / "figuras" / "dados"
PREVIAS = LIVRO / "figuras" / "previas"


def ler_csv(nome):
    with open(DADOS / nome, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(linha for linha in f if not linha.startswith("#")))


# ---------------------------------------------------------------- checagem

def checar(fig, nome):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    area = fig.bbox
    fora_da_escala = set()   # ticks outside the axis interval exist as objects, but are not drawn
    for ax in fig.axes:
        for eixo, (lo, hi) in ((ax.xaxis, sorted(ax.get_xlim())), (ax.yaxis, sorted(ax.get_ylim()))):
            for tick in eixo.get_major_ticks() + eixo.get_minor_ticks():
                if not (lo - 1e-9 <= tick.get_loc() <= hi + 1e-9):
                    fora_da_escala.update({tick.label1, tick.label2})
    textos = [t for t in fig.findobj(Text)
              if t.get_visible() and t.get_text().strip() and t not in fora_da_escala]
    caixas = [(t, t.get_window_extent(renderer)) for t in textos]
    erros = []
    for t, c in caixas:
        if c.x0 < area.x0 - 0.5 or c.y0 < area.y0 - 0.5 or c.x1 > area.x1 + 0.5 or c.y1 > area.y1 + 0.5:
            erros.append(f"goes outside the figure: {t.get_text()!r}")
    for i in range(len(caixas)):
        for j in range(i + 1, len(caixas)):
            if caixas[i][1].overlaps(caixas[j][1]):
                erros.append(f"overlap: {caixas[i][0].get_text()!r} and {caixas[j][0].get_text()!r}")
    erros += _legenda_sobre_dado(fig, renderer)
    if erros:
        raise SystemExit(f"{nome}: figure rejected\n  " + "\n  ".join(erros))


def _legenda_sobre_dado(fig, renderer):
    """A legend inside an axis cannot cover a point or line vertex of that axis (the text check does not see this:
    the legend of ch. 6 covered a point and passed)."""
    import numpy as np
    from matplotlib.collections import PathCollection
    from matplotlib.lines import Line2D
    erros = []
    for ax in fig.axes:
        leg = ax.get_legend()
        if leg is None or not leg.get_visible():
            continue
        caixa = leg.get_window_extent(renderer)
        for art in ax.get_children():
            if isinstance(art, PathCollection) and len(art.get_offsets()):
                pts = art.get_offset_transform().transform(np.asarray(art.get_offsets(), float))
            elif isinstance(art, Line2D) and art.get_visible() and len(art.get_xydata()) and art.get_marker() not in (None, "", "None"):
                pts = art.get_transform().transform(np.asarray(art.get_xydata(), float))
            elif isinstance(art, Line2D) and art.get_visible() and len(art.get_xydata()) > 1:
                xy = np.asarray(art.get_xydata(), float)   # line without marker: dense sample of the trace
                t = np.linspace(0, 1, 200)
                xs = np.interp(t, np.linspace(0, 1, len(xy)), xy[:, 0])
                ys = np.interp(t, np.linspace(0, 1, len(xy)), xy[:, 1])
                pts = art.get_transform().transform(np.column_stack([xs, ys]))
            else:
                continue
            dentro = ((pts[:, 0] >= caixa.x0) & (pts[:, 0] <= caixa.x1) & (pts[:, 1] >= caixa.y0) & (pts[:, 1] <= caixa.y1))
            if dentro.any():
                erros.append(f"legend covers data ({art.get_label() or type(art).__name__})")
    return erros


def gravar(fig, capitulo, nome):
    checar(fig, nome)
    destino = LIVRO / "figuras" / capitulo
    destino.mkdir(parents=True, exist_ok=True)
    PREVIAS.mkdir(parents=True, exist_ok=True)
    # No creation date in the metadata: the same input generates exactly the same file.
    fig.savefig(destino / f"{nome}.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(PREVIAS / f"{nome}.png", dpi=200, metadata={"Software": None})
    plt.close(fig)
    print(f"ok  {capitulo}/{nome}.pdf")


# ---------------------------------------------------------------- figuras

def repetibilidade():
    """Chapter 5: the test and retest statistics with at least 30 valid pairs, sorted."""
    valores = sorted(float(r["valor"]) for r in ler_csv("repetibilidade.csv")
                     if r["valor"].strip() and int(r["pares_validos"] or 0) >= 30)
    faixas = Counter("baixa" if v < 0.7 else "media" if v < 0.9 else "alta" for v in valores)
    if len(valores) != 69 or faixas != {"alta": 61, "media": 6, "baixa": 2}:
        raise SystemExit(f"repetibilidade: unexpected data: n={len(valores)}, faixas={dict(faixas)}")
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, estilo.ALTURA_PADRAO))
    ordem = range(1, len(valores) + 1)
    ax.scatter(valores, ordem, s=14, color=estilo.SERIE[0], linewidths=0, zorder=3)
    for limite in (0.7, 0.9):
        ax.axvline(limite, color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)), zorder=2)
    ax.set_xlim(0.55, 1.02)
    ax.set_ylim(0, len(valores) + 12)
    ax.set_yticks([0, 20, 40, 60])
    ax.set_xlabel("Reported repeatability statistic")
    ax.set_ylabel("Statistic, ranked")
    ax.grid(axis="y", visible=False)
    altura = len(valores) + 5   # above the highest point, below the top of the axis
    for x, texto in ((0.625, "2 below 0.70"), (0.80, "6 from 0.70 to 0.90"), (0.95, "61 at 0.90 or above")):
        ax.text(x, altura, texto, ha="center", va="bottom", fontsize=8, color=estilo.TINTA_2,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    gravar(fig, "capitulo05", "repetibilidade")


def estruturas():
    """Chapter 5: cumulative inertia of the FAMD (a) and mean homogeneity per cut of ClustOfVar (b)."""
    inercia = ler_csv("famd_inercia.csv")
    homog = ler_csv("clustofvar_homogeneidade.csv")
    fig, (a, b) = plt.subplots(2, 1, figsize=(estilo.LARGURA_TEXTO, 145 * estilo.MM))

    x = [int(r["eixos"]) for r in inercia]
    y = [float(r["inercia_acumulada_pct"]) for r in inercia]
    a.plot(x, y, color=estilo.SERIE[0], marker=estilo.MARCADOR[0], zorder=3)
    a.set_xlabel("Number of axes")
    a.set_ylabel("Cumulative inertia (%)")
    a.set_xlim(0, 31)
    a.set_ylim(0, 80)
    a.set_xticks([1, 5, 10, 15, 20, 30])
    estilo.rotulo_painel(a, "a")

    k = [int(r["k"]) for r in homog]
    series = [("C", "Registered domains"), ("D", "Periphery, host-weighted"), ("E", "Periphery, company-weighted")]
    for i, (col, rotulo) in enumerate(series):
        b.plot(k, [float(r[col]) for r in homog], color=estilo.SERIE[i], marker=estilo.MARCADOR[i],
               label=rotulo, zorder=3 + i)
    b.set_xlabel("Number of clusters")
    b.set_ylabel("Mean homogeneity")
    b.set_xlim(5, 85)
    b.set_ylim(0.5, 1.0)
    b.set_xticks(k)
    estilo.rotulo_painel(b, "b")
    fig.legend(*b.get_legend_handles_labels(), loc="outside upper center", ncol=1, borderaxespad=0.2, fontsize=8)
    gravar(fig, "capitulo05", "estruturas")


def reach_isic():
    """Chapter 7: out-of-section AUC for the signed predictor and constrained comparator."""
    rows = ler_csv("reach_isic.csv")
    fig, axes = plt.subplots(2, 1, figsize=(estilo.LARGURA_TEXTO, 145 * estilo.MM), sharey=True)
    for ax, version in zip(axes, ("V1", "V2")):
        subset = [r for r in rows if r["version"] == version]
        x = list(range(len(subset)))
        labels = [f"{r['section']}\n{r['positive_cases']}" for r in subset]
        if version == "V1":
            ax.errorbar(x, [float(r["auc_l"]) for r in subset],
                        xerr=([[float(r["auc_l"]) - float(r["l_ci_low"]) for r in subset],
                               [float(r["l_ci_high"]) - float(r["auc_l"]) for r in subset]]),
                        fmt="none", ecolor=estilo.SERIE[0], elinewidth=0.8, capsize=2, zorder=2)
        ax.scatter(x, [float(r["auc_l"]) for r in subset], color=estilo.SERIE[0],
                   marker=estilo.MARCADOR[0], label=r"Signed fit ($\ell$)", zorder=3)
        ax.scatter(x, [float(r["auc_c1"]) for r in subset], color=estilo.SERIE[1],
                   marker=estilo.MARCADOR[1], label=r"Constrained fit ($c_1^E$)", zorder=3)
        ax.axhline(0.5, color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)), zorder=1)
        ax.set_xticks(x, labels)
        ax.set_xlabel(f"Held-out ISIC section ({version}); cases shown below")
        ax.set_xlim(-0.6, len(subset) - 0.4)
        ax.set_ylim(0.45, 0.86)
    axes[0].set_ylabel("Area under the ROC curve")
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncol=2, borderaxespad=0.2)
    gravar(fig, "capitulo07", "reach_isic")


def kex_transfer():
    """Chapter 6: collection-to-collection transfer for the TLS-session target."""
    rows = ler_csv("kex_transfer.csv")
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, estilo.ALTURA_PADRAO + 4 * estilo.MM))
    y = list(range(len(rows)))
    offsets = [-0.12, 0.12]
    series = [("rho_c1", r"Non-negative fit ($f_{+}$)"), ("rho_c2", r"Unconstrained fit ($f_{\mathrm{LS}}$)")]
    for i, (col, label) in enumerate(series):
        ax.scatter([float(r[col]) for r in rows], [v + offsets[i] for v in y],
                   color=estilo.SERIE[i], marker=estilo.MARCADOR[i], label=label, zorder=3)
    ax.axvline(0, color=estilo.REFERENCIA, linewidth=0.8, zorder=1)
    ax.set_yticks(y, [f"{r['direction']}\n{r['subset']} (n={int(r['n']):,})" for r in rows])
    ax.set_xlabel("Spearman rank correlation in destination collection")
    ax.set_xlim(-0.08, 0.7)
    ax.set_ylim(-0.55, len(rows) - 0.45)
    ax.invert_yaxis()
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncol=2, borderaxespad=0.2)
    gravar(fig, "capitulo06", "kex_transfer")


FIGURAS = {"repetibilidade": repetibilidade, "estruturas": estruturas, "reach_isic": reach_isic,
           "kex_transfer": kex_transfer}
SECOES_CURTAS = {
    "A": "Agriculture, forestry, fishing", "B": "Mining and quarrying", "C": "Manufacturing",
    "D": "Electricity and gas", "E": "Water supply and waste", "F": "Construction", "G": "Wholesale and retail trade",
    "H": "Transport and storage", "I": "Accommodation and food", "J": "Information and communication",
    "K": "Finance and insurance", "L": "Real estate", "M": "Professional and scientific",
    "N": "Administrative and support", "O": "Public administration", "P": "Education", "Q": "Health and social work",
    "R": "Arts and recreation", "S": "Other services", "T": "Households", "U": "Extraterritorial bodies",
    "none": "No ISIC code"}
PORTES = ["1-10", "11-50", "51-200", "201-500", "501-1000", "1001-5000", "5001-10000", "10001+", "none"]


def cap02_celulas():
    """Chapter 2: the base by ISIC section and size band, the cells of the stratified sampling."""
    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    linhas = ler_csv("cap02_celulas.csv")
    total = sum(int(r["empresas"]) for r in linhas)
    if total != 324133:
        raise SystemExit(f"cap02_celulas: unexpected total {total}")
    secoes = [s for s in SECOES_CURTAS if any(r["secao"] == s for r in linhas)]
    m = np.zeros((len(secoes), len(PORTES)))
    for r in linhas:
        m[secoes.index(r["secao"]), PORTES.index(r["porte"])] += int(r["empresas"])
    rampa = LinearSegmentedColormap.from_list("vinho", [estilo.FUNDO_RAMPA, estilo.SERIE[0], estilo.RAMPA_ESCURA])
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 125 * estilo.MM))
    mm = np.where(m > 0, m, np.nan)
    im = ax.imshow(mm, cmap=rampa, norm=LogNorm(vmin=10, vmax=m.max()), aspect="auto", interpolation="none")
    rotulos = {"1-10": "1 to 10", "11-50": "11 to 50", "51-200": "51 to 200", "201-500": "201 to 500",
               "501-1000": "501 to 1,000", "1001-5000": "1,001 to 5,000", "5001-10000": "5,001 to 10,000",
               "10001+": "10,001 or more", "none": "no band"}
    ax.set_xticks(range(len(PORTES)), [rotulos[p] for p in PORTES], fontsize=7.5, rotation=90, ha="center")
    ax.set_yticks(range(len(secoes)), [f"{s}  {SECOES_CURTAS[s]}" if s != "none" else SECOES_CURTAS[s] for s in secoes])
    ax.tick_params(axis="both", length=0)
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(PORTES)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(secoes)), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.2)
    ax.tick_params(which="minor", length=0)
    ax.axvline(3.5, color=estilo.TINTA, linewidth=0.9, linestyle=(0, (3, 2)))
    ax.text(6.0, -1.45, "kept in full from 501 employees", ha="center", va="bottom", fontsize=7.5,
            color=estilo.TINTA_2)
    ax.text(1.5, -0.7, "90,000 drawn at random", ha="center", va="bottom", fontsize=7.5, color=estilo.TINTA_2)
    ax.set_xlabel("PDL employee band")
    for i, s in enumerate(secoes):
        ax.text(len(PORTES) - 0.3, i, f"{int(m[i].sum()):,}", ha="left", va="center", fontsize=7.5, color=estilo.TINTA_2)
    ax.set_xlim(-0.5, len(PORTES) - 0.5)
    ax.set_ylim(len(secoes) - 0.5, -2.0)
    cb = fig.colorbar(im, ax=ax, location="bottom", fraction=0.04, pad=0.02, shrink=0.45, anchor=(0.0, 1.0))
    cb.set_ticks([10, 100, 1000, 10000], labels=["10", "100", "1,000", "10,000"])
    cb.minorticks_off()
    cb.set_label("Companies per cell (log scale)")
    cb.outline.set_visible(False)
    gravar(fig, "capitulo02", "celulas")


def cap02_horizonte():
    """Chapter 2: central T_D of the divisions of each section and the value of the section (the maximum of the divisions)."""
    linhas = ler_csv("cap02_horizonte.csv")
    if len(linhas) != 85:   # 88 divisions in the scheme, 3 without T_D (N/D)
        raise SystemExit(f"cap02_horizonte: {len(linhas)} division profiles with T_D, expected 85")
    secoes = [s for s in SECOES_CURTAS if any(r["secao"] == s for r in linhas)]
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 92 * estilo.MM))
    for i, s in enumerate(secoes):
        rs = [r for r in linhas if r["secao"] == s]
        for marca, cor, rot, filtro in ((estilo.MARCADOR[0], estilo.SERIE[0], "Division profile", "no"),
                                        (estilo.MARCADOR[1], estilo.SERIE[1], "Division with a duty of no stated term", "yes")):
            xs = sorted(float(r["td_central"]) for r in rs if r["sem_prazo"] == filtro)
            ys, vistos = [], Counter()
            for x in xs:   # divisions with the same value stay side by side vertically, not one over the other
                ys.append(i + (0.17 if filtro == "yes" else -0.17) + 0.0 * vistos[x]); vistos[x] += 1
            ax.scatter(xs, ys, s=[18 + 10 * (vistos[x] - 1) for x in xs], marker=marca, color=cor, alpha=0.9,
                       linewidths=0, zorder=3, label=rot if i == 0 else None)
        mx = max(float(r["td_central"]) for r in rs)
        ax.plot([mx, mx], [i - 0.36, i + 0.36], color=estilo.TINTA, linewidth=1.4, zorder=4,
                label="Section value (maximum)" if i == 0 else None)
    ax.set_yticks(range(len(secoes)), [f"{s}  {SECOES_CURTAS[s]}" for s in secoes])
    ax.invert_yaxis()
    ax.set_xlim(0, 54)
    ax.set_xlabel("Central confidentiality horizon $T_D$ (years)")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    fig.legend(loc="outside upper center", ncol=3, handletextpad=0.4, columnspacing=1.5, fontsize=7.5)
    gravar(fig, "capitulo02", "horizonte")


def _tres(x):
    """Three places with commercial rounding (0.6585 -> 0.659), as in the text."""
    from decimal import ROUND_HALF_UP
    return str(Decimal(str(x)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


def _ic(ax, x, y, lo, hi, cor, marca, rotulo=None, tam=4.5):
    ax.errorbar([x], [y], xerr=[[x - lo], [hi - x]], fmt=marca, color=cor, ecolor=cor, elinewidth=1.0, capsize=0,
                markersize=tam, zorder=3, label=rotulo)


def cap07_escada():
    """Chapter 7: out-of-sample AUC of the observables alone and over the baselines, with 95% CI."""
    d = {r["preditor"]: r for r in ler_csv("cap07_escada.csv")}
    def r_auc(chave):
        return Decimal(d[chave]["auc"])

    def v(chave):
        r = d[chave]
        return float(r["auc"]), float(r["lo"]), float(r["hi"])
    blocos = [
        ("Observables alone", [
            ("Values, coded direction", "c (so valores, pesos >= 0)", False),
            ("Values, measured direction", "c2 (so valores, sinal livre)", False),
            ("Values and readability (full predictor)", "l (valores com sinal livre + indicadores de leitura)", False)]),
        ("Over company size and industry", [
            ("Company size", "(i) so porte", True),
            ("Size by ISIC section", "(iv') porte x setor (taxa da celula)", True),
            ("Size by section, plus full predictor", "(vi l) celula porte x secao + l", False)]),
        ("Over size, industry, country and domain", [
            ("Size by section, country, top-level domain", "(vii) celula porte x secao + pais + dominio de topo", True),
            ("The same, plus full predictor", "(viii) = (vii) + l", False)]),
    ]
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 110 * estilo.MM))
    y, ticks, rot = 0, [], []
    pos = {}
    for titulo, itens in blocos:
        ax.text(0.01, y - 0.1, titulo.upper(), ha="left", va="bottom", fontsize=7, color=estilo.SERIE[0],
                transform=ax.get_yaxis_transform())
        y += 0.75
        for nome, chave, base in itens:
            a, lo, hi = v(chave)
            _ic(ax, a, y, lo, hi, estilo.REFERENCIA if base else estilo.SERIE[0], "o" if base else "s")
            ax.text(hi + 0.004, y, _tres(r_auc(chave)), ha="left", va="center", fontsize=7.5, color=estilo.TINTA_2)
            ticks.append(y); rot.append(nome); pos[chave] = (a, y)
            y += 1
        y += 0.35
    for base, alvo in (("(iv') porte x setor (taxa da celula)", "(vi l) celula porte x secao + l"),
                       ("(vii) celula porte x secao + pais + dominio de topo", "(viii) = (vii) + l")):
        (a0, y0), (a1, y1) = pos[base], pos[alvo]
        ax.annotate("", xy=(a1, y1 - 0.18), xytext=(a0, y0 + 0.18),
                    arrowprops=dict(arrowstyle="->", color=estilo.SERIE[0], lw=0.8))
        lo0 = float(d[base]["lo"])
        ganho = Decimal(d[alvo]["auc"]) - Decimal(d[base]["auc"])
        ax.text(lo0 - 0.012, (y0 + y1) / 2, f"gain +{_tres(ganho)}", ha="right", va="center", fontsize=8,
                color=estilo.SERIE[0])
    ax.axvline(0.5, color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)))
    quebras = {"Values and readability (full predictor)": "Values and readability\n(full predictor)",
               "Size by section, plus full predictor": "Size by section, plus\nfull predictor",
               "Size by section, country, top-level domain": "Size by section, country,\ntop-level domain",
               "The same, plus full predictor": "The same, plus full\npredictor"}
    ax.set_yticks(ticks, [quebras.get(rotulo, rotulo) for rotulo in rot])
    ax.invert_yaxis()
    ax.set_xlim(0.48, 0.80)
    ax.set_xlabel("Out-of-sample AUC (pooled over five folds;\n95% bootstrap interval)")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    gravar(fig, "capitulo07", "escada")


def cap07_secoes():
    """Chapter 7: AUC in each ISIC section left out, full predictor and values in the direction of the code."""
    linhas = ler_csv("cap07_secoes.csv")
    if len(linhas) != 13:   # 13 with the section code (letter) counting as the section (F enters), 06/11
        raise SystemExit(f"cap07_secoes: {len(linhas)} sections, expected 13")
    linhas.sort(key=lambda r: float(r["auc_l"]))
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 90 * estilo.MM))
    for i, r in enumerate(linhas):
        _ic(ax, float(r["auc_l"]), i + 0.15, float(r["lo_l"]), float(r["hi_l"]), estilo.SERIE[0], estilo.MARCADOR[0],
            "Signed values and unread terms ($l$)" if i == 0 else None)
        _ic(ax, float(r["auc_c"]), i - 0.15, float(r["lo_c"]), float(r["hi_c"]), estilo.SERIE[1], estilo.MARCADOR[1],
            "Non-negative weights on values only ($c$)" if i == 0 else None)
    ax.axvline(0.5, color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)))
    ax.set_yticks(range(len(linhas)), [f"{r['secao']}  {SECOES_CURTAS[r['secao']]}  ({int(r['vitimas'])})"
                                       for r in linhas])
    ax.set_xlim(0.38, 0.86)
    ax.set_xlabel("AUC on the ISIC section left out of the fit\n(95% bootstrap interval)")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    fig.legend(loc="outside upper center", ncol=2, fontsize=7.5, handletextpad=0.4, columnspacing=1.5)
    gravar(fig, "capitulo07", "secoes")


GRUPOS_LEITURA = [("hsts_ativo", "HTTP response"), ("cert_self_signed", "Certificate"),
                  ("blast_radius_infra_publico", "Hosting autonomous system"), ("dominio_expiracao", "Domain expiry date"),
                  ("dominio_locks_ausentes", "Domain registry status"), ("ocsp_stapling_ausente", "OCSP stapling"),
                  ("admin_udp_exposto", "UDP services")]


def cap07_leitura():
    """Chapter 7: (a) fraction read per group with and without a record; (b) the difference within the size bands."""
    lei = {r["observavel"]: r for r in ler_csv("cap07_leitura.csv")}
    por = ler_csv("cap07_leitura_porte.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(estilo.LARGURA_TEXTO, 70 * estilo.MM), width_ratios=[1.25, 1],
                               sharey=True)
    ys = range(len(GRUPOS_LEITURA))
    for j, (g, _) in enumerate(GRUPOS_LEITURA):
        x0, x1 = 100 * float(lei[g]["frac_medido_nao_vitimas"]), 100 * float(lei[g]["frac_medido_vitimas"])
        a.plot([x0, x1], [j, j], color=estilo.GRADE, linewidth=2.4, solid_capstyle="butt", zorder=2)
    for i, (rot, col) in enumerate((("With a record", "frac_medido_vitimas"), ("Without a record", "frac_medido_nao_vitimas"))):
        a.scatter([100 * float(lei[g][col]) for g, _ in GRUPOS_LEITURA], list(ys), s=20, marker=estilo.MARCADOR[i],
                  color=estilo.SERIE[i], linewidths=0, zorder=3, label=rot)
    a.set_yticks(list(ys), [n for _, n in GRUPOS_LEITURA])
    a.invert_yaxis()
    a.set_xlim(40, 100)
    a.set_xlabel("Organisations read (%)")
    a.grid(axis="y", visible=False)
    a.tick_params(axis="y", length=0)
    estilo.rotulo_painel(a, "a")
    grandes = ["501-1000", "1001-5000", "5001-10000", "10001+"]
    for j, (g, _) in enumerate(GRUPOS_LEITURA):
        rs = [r for r in por if r["grupo de aquisicao"].split(",")[0].strip() == g]
        dif = [100 * float(r["diferenca"]) for r in rs if r["faixa"] in grandes]
        tot = [100 * float(r["diferenca"]) for r in rs if r["faixa"] == "todas"]
        if dif:
            b.plot([min(dif), max(dif)], [j, j], color=estilo.SERIE[0], alpha=0.35, linewidth=5,
                   solid_capstyle="butt", zorder=2, label="Range within the four bands of 501+" if j == 0 else None)
        if tot:
            b.scatter(tot, [j], s=20, marker="D", color=estilo.TINTA, zorder=3,
                      label="All organisations" if j == 0 else None)
    b.axvline(0, color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)))
    b.set_xlim(-5, 22)
    b.set_xlabel("Difference (points)")
    b.grid(axis="y", visible=False)
    b.tick_params(axis="y", length=0)
    estilo.rotulo_painel(b, "b")
    h = a.get_legend_handles_labels(); h2 = b.get_legend_handles_labels()
    fig.legend(h[0] + h2[0], h[1] + h2[1], loc="outside upper center", ncol=2, fontsize=7.5, handletextpad=0.3,
               columnspacing=1.2)
    gravar(fig, "capitulo07", "leitura")


def cap07_ct():
    """Chapter 7: record rate and HTTP reading by number of subdomains in CT, in the two batches of the queue."""
    linhas = [r for r in ler_csv("cap07_ct.csv") if r["corte"] == "subdominios no CT" and r["categoria"] != "sem registro no CT"]
    faixas = ["1-2", "3-5", "6-20", "21-100", "101+"]
    lotes = [("primeiro modulo ate 11/10", "Enabled first (live CT stream)"),
             ("primeiro modulo de 12/10 em diante", "Enabled later (CT history search)")]
    fig, (a, b) = plt.subplots(1, 2, figsize=(estilo.LARGURA_TEXTO, 62 * estilo.MM))
    for i, (lote, rot) in enumerate(lotes):
        rs = {r["categoria"]: r for r in linhas if r["lote"] == lote}
        a.plot(range(len(faixas)), [float(rs[f]["taxa_vitimas_pct"]) for f in faixas], color=estilo.SERIE[i],
               marker=estilo.MARCADOR[i], label=rot)
        b.plot(range(len(faixas)), [float(rs[f]["http_lido_pct"]) for f in faixas], color=estilo.SERIE[i],
               marker=estilo.MARCADOR[i])
    for ax in (a, b):
        ax.set_xticks(range(len(faixas)), ["1 to 2", "3 to 5", "6 to 20", "21 to\n100", "101 or\nmore"])
    fig.supxlabel("Subdomains of the organisation in CT logs")
    a.set_ylabel("With a record (%)")
    a.set_ylim(0, 10)
    b.set_ylabel("HTTP read (%)")
    b.set_ylim(50, 100)
    fig.legend(loc="outside upper center", ncol=2, fontsize=7.5, handletextpad=0.4, columnspacing=1.5)
    estilo.rotulo_painel(a, "a")
    estilo.rotulo_painel(b, "b")
    gravar(fig, "capitulo07", "ct")


def cap06_estados():
    """Chapter 6: key exchange state of the hosts with a TLS session, in the two collections and by what stands in front."""
    linhas = ler_csv("cap06_estados.csv")
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 64 * estilo.MM))
    pos = [6.2, 5.2, 3.4, 2.4, 1.4, 0.4]
    claro = "#d9a7ad"
    for r, y in zip(linhas, pos):
        h, s_ = float(r["hibrido"]), float(r["sem_hibrido"])
        ax.barh(y, h, color=claro, height=0.7, edgecolor="white", linewidth=1.0,
                label="Hybrid key exchange negotiated (0.35)" if y == pos[0] else None)
        ax.barh(y, s_, left=h, color=estilo.SERIE[0], height=0.7, edgecolor="white", linewidth=1.0,
                label="No hybrid negotiated (1.00)" if y == pos[0] else None)
        if h >= 8:
            ax.text(h / 2, y, f"{h:.0f}%", ha="center", va="center", fontsize=7.5, color=estilo.TINTA)
        if s_ >= 8:
            ax.text(h + s_ / 2, y, f"{s_:.0f}%", ha="center", va="center", fontsize=7.5, color="white")
        ax.text(101.5, y, f"n = {int(r['n']):,}", va="center", fontsize=7.5, color=estilo.TINTA_2)
    ax.set_yticks(pos, [r["grupo"] for r in linhas])
    ax.text(0, 6.85, "ALL HOSTS WITH A TLS SESSION", fontsize=7, color=estilo.SERIE[0], va="bottom")
    ax.text(0, 4.05, "OCTOBER, BY WHAT SITS IN FRONT OF THE HOST", fontsize=7, color=estilo.SERIE[0], va="bottom")
    ax.set_xlim(0, 118)
    ax.set_ylim(-0.1, 7.4)
    ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    fig.legend(loc="outside upper center", ncol=2, fontsize=7.5, handletextpad=0.4, columnspacing=1.5)
    gravar(fig, "capitulo06", "estados")


def cap06_secoes():
    """Chapter 6: Spearman correlation with the KEX in each ISIC section left out."""
    linhas = sorted(ler_csv("cap06_secoes.csv"), key=lambda r: float(r["rho_c1"]))
    perm = next(float(r["valor"]) for r in ler_csv("cap06_robustez.csv")
                if r["teste"] == "Leave one ISIC section out" and r["linha"] == "permutation_max")
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 98 * estilo.MM))
    ax.axvspan(-0.15, perm, color=estilo.GRADE, linewidth=0, zorder=1)
    ax.text(perm + 0.008, len(linhas) - 0.2, f"permutation maximum {perm:.2f}", fontsize=7, color=estilo.TINTA_2,
            va="center")
    ys = range(len(linhas))
    series = [("rho_uniforme", "Uniform weights", estilo.SERIE[2], estilo.MARCADOR[2]),
              ("rho_sinal_unico", "CDN or WAF count alone", estilo.SERIE[1], estilo.MARCADOR[1]),
              ("rho_c1", "Fitted, 22 observables", estilo.SERIE[0], estilo.MARCADOR[0])]
    for col, rot, cor, marca in series:
        ax.scatter([float(r[col]) for r in linhas], list(ys), s=22, marker=marca, color=cor, linewidths=0, zorder=3,
                   label=rot)
    ax.axvline(0, color=estilo.TINTA_2, linewidth=0.6)
    ax.set_yticks(list(ys), [f"{r['secao']}  {SECOES_CURTAS[r['secao']]}  ({int(r['N_hosts']):,})" for r in linhas])
    ax.set_xlim(-0.15, 0.75)
    ax.set_ylim(-0.7, len(linhas) + 0.3)
    ax.set_xlabel("Spearman correlation with the KEX target,\nheld-out section")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    fig.legend(loc="outside upper center", ncol=3, fontsize=7.5, handletextpad=0.4, columnspacing=1.5)
    gravar(fig, "capitulo06", "secoes")


def cap06_robustez():
    """Chapter 6: out-of-sample correlation per predictor, in three test designs."""
    linhas = ler_csv("cap06_robustez.csv")
    testes = ["Leave one ISIC section out", "October to August", "August to October"]
    ordem = [("fitted", "Fitted, 22 observables", estilo.SERIE[0], "o", True),
             ("single", "CDN or WAF count alone", estilo.SERIE[1], "D", True),
             ("without_cdn", "Fitted without the CDN or WAF count", estilo.SERIE[0], "^", False),
             ("stratum_no_cdn", "The same, hosts with no CDN or WAF", estilo.SERIE[0], "v", False),
             ("uniform", "Uniform weights", estilo.SERIE[2], "s", True),
             ("permutation_max", "Permutation maximum", estilo.TINTA_2, "|", True)]
    fig, axs = plt.subplots(3, 1, figsize=(estilo.LARGURA_TEXTO, 160 * estilo.MM))
    for ax, t in zip(axs, testes):
        d = {r["linha"]: r for r in linhas if r["teste"] == t}
        for i, (chave, rot, cor, marca, cheio) in enumerate(ordem):
            if chave not in d:
                continue
            y = len(ordem) - 1 - i
            v = float(d[chave]["valor"])
            if chave == "fitted":
                lo, hi = float(d[chave]["lo"]), float(d[chave]["hi"])
                ax.errorbar([v], [y], xerr=[[v - lo], [hi - v]], fmt="o", color=cor, ecolor=cor, elinewidth=1.1,
                            capsize=2.5, markersize=4, zorder=3)
            else:
                ax.scatter([v], [y], s=24 if marca != "|" else 70, marker=marca, zorder=3,
                           color=cor if cheio else "white", edgecolors=None if marca == "|" else cor, linewidths=1.0)
            xt = (float(d[chave]["hi"]) + 0.03) if chave == "fitted" else v + 0.05
            ax.text(xt, y, f"{v:.2f}", va="center", fontsize=7, color=estilo.TINTA_2)
        ax.axvline(0, color=estilo.TINTA_2, linewidth=0.6)
        ax.set_xlim(-0.05, 0.85)
        ax.set_xticks([0, 0.25, 0.5, 0.75])
        ax.set_title(t, fontsize=8, color=estilo.TINTA)
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="y", length=0)
        ax.set_yticks(range(len(ordem)), [o[1] for o in ordem][::-1])
    fig.supxlabel("Spearman correlation with key-exchange exposure, held-out data", fontsize=8.5)
    gravar(fig, "capitulo06", "robustez")


def _thetas():
    """minimum, median and maximum structural theta per profile, derived in cap01_parametros.csv."""
    ts = sorted(float(r["theta_structural"]) for r in ler_csv("cap01_parametros.csv"))
    if len(ts) != 142:
        raise SystemExit(f"cap01_parametros: {len(ts)} profiles, expected 142")
    return ts[0], ts[len(ts) // 2], ts[-1]


def cap01_disputa():
    """Chapter 1: P(exploitation | CRQC) = u/(u+theta) and the relative elasticity beta/a = gamma/b = theta/(u+theta),
    over the domain u = V^a E^b in (0, 1], with the theta range of the profiles and the median profile."""
    import numpy as np
    t_min, t_med, t_max = _thetas()
    u = np.linspace(0.0, 1.0, 401)
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 66 * estilo.MM))
    for cor, f, rot in ((estilo.SERIE[0], lambda t: u / (u + t), "Attacker wins first, $\\lambda_A/(\\lambda_A+\\lambda_D)$"),
                        (estilo.SERIE[1], lambda t: t / (u + t), "Elasticity relative to its exponent, $\\beta/a = \\gamma/b$")):
        ax.fill_between(u, f(t_min), f(t_max), color=cor, alpha=0.16, linewidth=0, zorder=2)
        ax.plot(u, f(t_med), color=cor, zorder=3, label=rot)
    ax.axvline(t_med, color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)), zorder=1)
    ax.text(t_med + 0.012, 0.03, f"$u = \\theta$ = {t_med:.3f}", fontsize=7.5, color=estilo.TINTA_2, ha="left", va="bottom")
    for cor, y in ((estilo.SERIE[0], 1 / (1 + t_med)), (estilo.SERIE[1], t_med / (1 + t_med))):
        ax.text(1.0, y + (0.035 if cor == estilo.SERIE[0] else -0.035), f"{y:.2f}", fontsize=7.5, color=estilo.TINTA_2,
                ha="right", va="bottom" if cor == estilo.SERIE[0] else "top")
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    ax.set_xlabel("Joint exposure $u = V^aE^b$")
    ax.set_ylabel("Probability or relative elasticity")
    fig.legend(loc="outside upper center", ncol=2, handletextpad=0.5, columnspacing=1.6, fontsize=7.5)
    gravar(fig, "capitulo01", "disputa")


def cap01_horizonte():
    """Chapter 1: H = F_q(t0 + T_D, mu_s) as a function of T_D, with t0 = 2026, the common mu_s of the profiles and the central T_D of
    each division profile (cap02_horizonte.csv) marked on the curve."""
    import math
    import numpy as np
    mus = {float(r["mu_s"]) for r in ler_csv("cap01_parametros.csv")}
    if len(mus) != 1:
        raise SystemExit(f"cap01_horizonte: mu_s is not common to the profiles: {sorted(mus)}")
    mu, t0, k = mus.pop(), 2026.0, math.log(9) / 10
    tds = Counter(float(r["td_central"]) for r in ler_csv("cap02_horizonte.csv"))
    if sum(tds.values()) != 85:
        raise SystemExit("cap01_horizonte: expected 85 division profiles with T_D")
    h = lambda td: 1 / (1 + np.exp(-k * (t0 + td - mu)))  # noqa: E731
    x = np.linspace(0, 55, 400)
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 64 * estilo.MM))
    ax.plot(x, h(x), color=estilo.SERIE[0], zorder=2, label="$H = F_q(t_0 + T_D,\\ \\mu_s)$")
    xs = sorted(tds)
    ax.scatter(xs, [h(v) for v in xs], s=[14 + 4.5 * tds[v] for v in xs], color=estilo.SERIE[0], edgecolors="white",
               linewidths=0.8, zorder=3, label="Division profile (area proportional to count)")
    for v in xs:
        ax.text(v, h(v) - 0.055, f"{tds[v]}", fontsize=7, color=estilo.TINTA_2, ha="center", va="top")
    ax.axvline(mu - t0, color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)), zorder=1)
    ax.text(mu - t0 + 0.6, 0.97, f"$t_0 + T_D = \\mu_s$ = {mu:.0f}", fontsize=7.5, color=estilo.TINTA_2, va="top")
    ax.set_xlim(0, 55)
    ax.set_ylim(0, 1.04)
    ax.set_xlabel("Confidentiality horizon $T_D$ (years), $t_0$ = 2026")
    ax.set_ylabel("Temporal hazard $H$")
    fig.legend(loc="outside upper center", ncol=2, handletextpad=0.5, columnspacing=1.6, fontsize=7.5)
    gravar(fig, "capitulo01", "horizonte_h")



def taxonomia_mapa():
    """Chapter 12: companies in H x log r per KEX state, with the model reference lines H = 0.5 and r = 1."""
    import numpy as np
    from matplotlib.colors import LogNorm
    rows = ler_csv("taxonomia_mapa.csv")
    fig, axs = plt.subplots(1, 2, figsize=(estilo.LARGURA_TEXTO, estilo.ALTURA_PADRAO * 1.15), sharey=True)
    for ax, v, titulo in zip(axs, ("0.35", "1.0"), ("KEX state V = 0.35", "KEX state V = 1")):
        rr = [r for r in rows if r["V"] == v]
        xs = np.array([float(r["log_r_bin_center"]) for r in rr]); ys = np.array([float(r["H"]) for r in rr])
        n = np.array([int(r["companies"]) for r in rr])
        sc = ax.scatter(xs, ys, c=n, s=9, marker="s", cmap="Reds", norm=LogNorm(1, 6000), linewidths=0, zorder=3)
        ax.axvline(0, color=estilo.REFERENCIA, linewidth=0.8, zorder=2); ax.axhline(0.5, color=estilo.REFERENCIA, linewidth=0.8, zorder=2)
        ax.set_xlim(-1.1, 1.3); ax.set_ylim(0, 1.05); ax.set_title(f"{titulo} ({n.sum():,} companies)", fontsize=8)
        ax.set_xlabel("log r"); ax.grid(color=estilo.GRADE, linewidth=0.5, zorder=0)
    axs[0].set_ylabel("H")
    fig.colorbar(sc, ax=axs, label="companies per cell", fraction=0.04, pad=0.02)
    gravar(fig, "capitulo12", "F1_taxonomia_mapa")


def taxonomia_grupos():
    """Chapter 12: published IEQ within the 14 largest supported comparable peer groups."""
    rows = ler_csv("taxonomia_grupos.csv")
    rows = sorted(rows, key=lambda r: float(r["p50"]))
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, estilo.ALTURA_PADRAO * 1.5))
    for i, r in enumerate(rows):
        p10, p25, p50, p75, p90 = (float(r[k]) for k in ("p10", "p25", "p50", "p75", "p90"))
        ax.plot([p10, p90], [i, i], color=estilo.REFERENCIA, linewidth=0.8, zorder=2)
        ax.barh(i, p75 - p25, left=p25, height=0.55, color=estilo.SERIE[1], zorder=3)
        ax.plot([p50, p50], [i - 0.28, i + 0.28], color=estilo.TINTA, linewidth=1.2, zorder=4)
    ax.set_yticks(range(len(rows)), [f"{r['peer_group']} ({int(r['companies']):,})" for r in rows], fontsize=6.5)
    ax.set_xlim(30, 101); ax.set_xlabel("Research/population score"); ax.grid(axis="x", color=estilo.GRADE, linewidth=0.5, zorder=0)
    gravar(fig, "capitulo12", "F2_taxonomia_grupos")


def taxonomia_absrel():
    """Chapter 12: absolute exposure (published IEQ) against the peer percentile of Q, per final structural regime."""
    import numpy as np
    from matplotlib.colors import LogNorm
    rows = ler_csv("taxonomia_absrel.csv")
    regimes = ["V=0.35, H<0.5", "V=0.35, H>=0.5", "V=1, H<0.5", "V=1, H>=0.5"]
    fig, axs = plt.subplots(1, 4, figsize=(estilo.LARGURA_TEXTO, estilo.ALTURA_PADRAO), sharey=True)
    for ax, g in zip(axs, regimes):
        rr = [r for r in rows if r["regime"] == g]
        if rr:
            ax.scatter([float(r["ieq_bin_center"]) for r in rr], [float(r["peer_percentile_bin_center"]) for r in rr],
                       c=[int(r["companies"]) for r in rr], s=5, marker="s", cmap="Reds", norm=LogNorm(1, 2000), linewidths=0, zorder=3)
        ax.set_title(g.replace(">=", "≥"), fontsize=7); ax.set_xlim(0, 101); ax.set_xlabel("IEQ", fontsize=7)
        ax.grid(color=estilo.GRADE, linewidth=0.5, zorder=0)
    axs[0].set_ylabel("Peer percentile of Q")
    gravar(fig, "capitulo12", "F3_taxonomia_absrel")


def taxonomia_modos():
    """Chapter 12: Q histogram, stacked by KEX state and profile H level."""
    import numpy as np
    rows = ler_csv("taxonomia_modos.csv")
    bins = sorted({float(r["Q_bin_center"]) for r in rows})
    grupos = sorted({(r["V"], r["H"]) for r in rows}, key=lambda g: (g[0], g[1] == "other", g[1]))
    idx = {b: i for i, b in enumerate(bins)}
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, estilo.ALTURA_PADRAO * 1.6))
    base = np.zeros(len(bins)); cmap = plt.get_cmap("viridis")
    hs = sorted({g[1] for g in grupos if g[1] != "other"})
    for v, h in grupos:
        y = np.zeros(len(bins))
        for r in rows:
            if r["V"] == v and r["H"] == h:
                y[idx[float(r["Q_bin_center"])]] = int(r["companies"])
        cor = "#cfcac8" if h == "other" else cmap(0.9 * hs.index(h) / max(1, len(hs) - 1))
        ax.bar(bins, y, bottom=base, width=0.01, color=cor, hatch="////" if v == "0.35" else None,
               edgecolor="white" if v == "0.35" else cor, linewidth=0, label=f"V={v}, H={h}")
        base += y
    ax.set_xlim(0, 1); ax.set_xlabel("Q"); ax.set_ylabel("Companies")
    ax.legend(fontsize=5.5, ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    fig.subplots_adjust(bottom=0.42)
    gravar(fig, "capitulo12", "F4_taxonomia_modos")


def taxonomia_f2():
    """Chapter 12: split-half stability of supported V x full-ISIC peer cells."""
    rows = ler_csv("taxonomia_f2.csv")
    values = sorted(float(r["max_ieq_pp"]) for r in rows)
    limite = max(values)
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, estilo.ALTURA_PADRAO))
    ax.scatter(values, range(1, len(values) + 1), s=15, color=estilo.SERIE[0], linewidths=0, zorder=3)
    ax.axvline(limite, color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)), zorder=2)
    ax.set_xlim(0, 7.1)
    ax.set_ylim(0, len(values) + 3)
    ax.set_xlabel("Maximum split-half difference in estimated peer percentile (points)")
    ax.set_ylabel("Supported cells, ranked")
    ax.text(limite - 0.1, len(values) + 1, "overall maximum", ha="right", va="bottom", fontsize=7, color=estilo.TINTA_2)
    gravar(fig, "capitulo12", "F2_taxonomia_estabilidade")


def taxonomia_f3():
    """Chapter 12: marginal, shared and conditional E quantities are distinct estimands."""
    rows = ler_csv("taxonomia_f3.csv")
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, estilo.ALTURA_PADRAO))
    y = range(len(rows))
    vals = [float(r["value_pct"]) for r in rows]
    ax.barh(y, vals, color=[estilo.SERIE[i] for i in (0, 1, 2)], height=0.6, zorder=3)
    ax.set_yticks(list(y), [r["estimand"] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 105)
    ax.set_xlabel("Reported value (%)")
    ax.grid(axis="x", color=estilo.GRADE, linewidth=0.5, zorder=0)
    for i, v in enumerate(vals):
        ax.text(v + 1.5, i, f"{v:.2f}%", va="center", fontsize=7, color=estilo.TINTA_2)
    gravar(fig, "capitulo12", "F3_taxonomia_E")



NOMES_MODULO = {"alpn": "ALPN", "extras_http": "HTTP extras", "http_headers": "HTTP headers", "jarm": "JARM",
                "pqc_readiness": "Hybrid key exchange", "quic": "QUIC", "tls": "TLS"}


def cap05_leitura():
    """Chapter 5: information of the reading state against REACH (what the coverage keeps and what it discards) and
    stability of the state in test and retest, in the modules in which the two measures are defined."""
    linhas = [r for r in ler_csv("leitura_informacao.csv") if r["modulo"] in NOMES_MODULO]
    if len(linhas) != 7 or any(not r["rho"] for r in linhas):
        raise SystemExit(f"leitura_informacao: unexpected data ({len(linhas)} modules)")
    linhas.sort(key=lambda r: float(r["delta"]) / float(r["i_r"]))
    nomes = [NOMES_MODULO[r["modulo"]] for r in linhas]
    y = range(len(linhas))
    fig, (esq, dir_) = plt.subplots(1, 2, figsize=(estilo.LARGURA_TEXTO, estilo.ALTURA_PADRAO * 1.15), sharey=True,
                                    gridspec_kw={"width_ratios": [1.25, 1]}, layout="constrained")
    guarda = [1000 * float(r["i_c"]) for r in linhas]
    perde = [1000 * float(r["delta"]) for r in linhas]
    esq.barh(y, guarda, height=0.55, color=estilo.SERIE[1], label="Kept by coverage, $I(C;Y)$", zorder=3)
    esq.barh(y, perde, left=guarda, height=0.55, color=estilo.SERIE[0], edgecolor="white", linewidth=1,
             label="Discarded by coverage, $\\Delta$", zorder=3)
    for i, r in enumerate(linhas):
        fracao = float(r["delta"]) / float(r["i_r"])
        if fracao >= 0.05:
            esq.text(guarda[i] + perde[i] + 0.03, i, f"{100 * fracao:.0f}%", va="center", fontsize=7.5,
                     color=estilo.TINTA_2)
    esq.set_xlim(0, 1.45)
    esq.set_yticks(list(y), nomes)
    esq.set_xlabel("$I(R;Y)$ against REACH ($10^{-3}$ bit)")
    esq.grid(axis="y", visible=False)
    for i, r in enumerate(linhas):
        _ic(dir_, float(r["rho"]), i, float(r["rho_lo"]), min(float(r["rho_hi"]), 1.0), estilo.SERIE[1], "o")
    dir_.set_xlim(0.5, 1.02)
    dir_.set_xlabel("Stability $\\rho$ in test and retest")
    dir_.grid(axis="y", visible=False)
    fig.legend(loc="outside upper center", ncol=2, borderaxespad=0.2, fontsize=7.5)
    gravar(fig, "capitulo05", "leitura_informacao")


def cap05_decomposicao():
    """Chapter 5: H(R) of each module decomposed into host, transient and collector (Eq. read-decomposition)."""
    linhas = [r for r in ler_csv("decomposicao_leitura.csv") if r["modulo"] in NOMES_MODULO]
    if len(linhas) != 7:
        raise SystemExit(f"decomposicao_leitura: unexpected data ({len(linhas)} modules)")
    linhas.sort(key=lambda r: float(r["host_frac"]))
    y = range(len(linhas))
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, estilo.ALTURA_PADRAO), layout="constrained")
    host = [float(r["host"]) for r in linhas]
    trans = [float(r["transitorio"]) for r in linhas]
    col = [float(r["coletor"]) for r in linhas]
    ax.barh(y, host, height=0.55, color=estilo.SERIE[1], label="Operational host", zorder=3)
    ax.barh(y, trans, left=host, height=0.55, color=estilo.SERIE[0], edgecolor="white", linewidth=1,
            label="Transient estimate", zorder=3)
    ax.barh(y, col, left=[h + t for h, t in zip(host, trans)], height=0.55, color=estilo.SERIE[2],
            edgecolor="white", linewidth=1, label="Collector association", zorder=3)
    for i, r in enumerate(linhas):
        ax.text(float(r["h_r"]) + 0.015, i, f"{100 * float(r['host_frac']):.0f}%", va="center", fontsize=7.5,
                color=estilo.TINTA_2)
    ax.set_xlim(0, 1.0)
    ax.set_yticks(list(y), [NOMES_MODULO[r["modulo"]] for r in linhas])
    ax.set_xlabel("$H(R)$ of the read state (bit)")
    ax.grid(axis="y", visible=False)
    fig.legend(loc="outside upper center", ncol=3, borderaxespad=0.2, fontsize=7.5)
    gravar(fig, "capitulo05", "decomposicao_leitura")


def cap07_s2_diferencas():
    """Chapter 7: paired deviance differences of M3 against each comparator, in development and in the confirmatory set."""
    d = {(r["bloco"], r["item"]): r for r in ler_csv("cap07_s2_fechamento.csv")}
    linhas = [
        ("Development part", [("rodada2", "M3_menos_M1", "M3 minus bagging"),
                              ("rodada2", "M3_menos_M0b", "M3 minus book form"),
                              ("rodada2", "M3_menos_M0a", "M3 minus production Sobol")]),
        ("Confirmatory set", [("confirmatoria", "M3_menos_M0b", "M3 minus book form"),
                              ("confirmatoria", "M3_menos_M0a", "M3 minus production Sobol"),
                              ("confirmatoria", "M3_menos_intercepto", "M3 minus intercept only")]),
    ]
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 78 * estilo.MM))
    y, ticks, rot = 0, [], []
    for i, (titulo, itens) in enumerate(linhas):
        ax.text(0.01, y - 0.1, titulo.upper(), ha="left", va="bottom", fontsize=7, color=estilo.SERIE[i],
                transform=ax.get_yaxis_transform())
        y += 0.75
        for bloco, item, nome in itens:
            r = d[(bloco, item)]
            dif, ep = float(r["dif"].replace(",", "")), float(r["ep"])
            _ic(ax, dif, y, dif - 2 * ep, dif + 2 * ep, estilo.SERIE[i], estilo.MARCADOR[i])
            ax.text(1.0, y, f"{r['dif'].replace('-', '\u2212')} \u00b1 {r['ep']}", ha="right", va="center",
                    fontsize=7.5, color=estilo.TINTA_2, transform=ax.get_yaxis_transform())
            ticks.append(y); rot.append(nome)
            y += 1
        y += 0.35
    ax.axvline(0, color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)))
    ax.set_yticks(ticks, rot)
    ax.invert_yaxis()
    ax.set_xlim(-1400, 900)
    ax.set_xlabel("Paired deviance difference, \u22122 ln L (bar: \u00b12 company-level SE);\nnegative favours M3")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    gravar(fig, "capitulo07", "s2_diferencas")


def cap09_impacto():
    """Chapter 9: median and 90th percentile of V*sqrt(E) of the company by band of number of hosts."""
    linhas = [r for r in ler_csv("cap09_impacto.csv") if r["faixa"] in ("1", "2-5", "6-20", "21-100", "101-1,000", ">1,000")]
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 62 * estilo.MM))
    x = list(range(len(linhas)))
    ax.plot(x, [float(r["mediana"]) for r in linhas], marker=estilo.MARCADOR[0], color=estilo.SERIE[0],
            label="Median")
    ax.plot(x, [float(r["p90"]) for r in linhas], marker=estilo.MARCADOR[1], color=estilo.SERIE[1],
            label="90th percentile")
    ax.set_xticks(x, [f"{r['faixa']}\n({r['empresas']})" for r in linhas])
    ax.set_ylim(0, 1)
    ax.axhline(0.95, color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)))
    ax.text(len(linhas) - 1, 0.93, "0.95", ha="right", va="top", fontsize=7.5, color=estilo.TINTA_2)
    ax.set_xlabel("Hosts per company (companies with a KEX state)")
    ax.set_ylabel("Company $V\\sqrt{E}$")
    fig.legend(loc="outside upper center", ncol=2, fontsize=7.5)
    gravar(fig, "capitulo09", "impacto_hosts")


# ---------------------------------------------------------------- figuras novas: mapa E x V, M3, S2

def cap01_mapa_ev():
    """Chapter 1: P_HNDL and operational IEQ over E and V in (0, 1] for a fixed ISIC profile (cap01_mapa_ev.csv).
    It only evaluates the closed formulas of the article; nothing is refitted."""
    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Patch
    perfil = ler_csv("cap01_mapa_ev.csv")[0]
    theta_structural = float(perfil["theta_structural"])
    theta_op = float(perfil["theta_op"])
    H = float(perfil["H"])
    a, b, eps = 1.0, 0.5, 0.05
    E, V = np.meshgrid(np.linspace(0.005, 1, 400), np.linspace(0.005, 1, 400))
    p = H * V**a * E**b / (V**a * E**b + theta_structural)
    Vp, Ep, Hp = np.maximum(V, eps), np.maximum(E, eps), max(H, eps)
    x = Vp**a * Ep**b
    beta, gamma = a * theta_op / (x + theta_op), b * theta_op / (x + theta_op)
    q = Hp * Vp**beta * Ep**gamma
    ieq = 100 * np.minimum(1, 1.15 * q)
    rampa = LinearSegmentedColormap.from_list("rampa", [estilo.FUNDO_RAMPA, estilo.RAMPA_ESCURA])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(estilo.LARGURA_TEXTO, 72 * estilo.MM), sharey=True)
    for ax, z, vmax, niveis, rot, letra in ((ax1, p, 1.0, [0.2, 0.4, 0.6, 0.8], "Probability $P_{HNDL}$", "a"),
                                            (ax2, ieq, 100.0, [20, 40, 60, 80], "Operational IEQ", "b")):
        im = ax.pcolormesh(E, V, z, cmap=rampa, vmin=0, vmax=vmax, shading="auto", rasterized=True)
        cs = ax.contour(E, V, z, levels=niveis, colors=estilo.TINTA_2, linewidths=0.6)
        xr = 0.45 if vmax == 1.0 else 0.55
        pos = []   # label of each level at E = xr, where the curves do not touch the border
        col = z[:, np.argmin(abs(E[0] - xr))]
        for nv in niveis:
            k = np.argmax(col >= nv)
            if col[-1] >= nv and k > 0:
                pos.append((xr, float(V[k, 0])))
        ax.clabel(cs, manual=pos, fmt=(lambda v: f"{v:.1f}") if vmax == 1.0 else (lambda v: f"{v:.0f}"), fontsize=6.5,
                  inline=True, inline_spacing=3, colors=estilo.TINTA_2)
        for v in (0.35, 1.0):
            ax.axhline(v, color="white", linewidth=0.9, linestyle=(0, (3, 2)), zorder=4)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.0)
        ax.set_xlabel("$E$ (external accessibility)")
        ax.grid(False)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(True)
        estilo.rotulo_painel(ax, letra)
        cb = fig.colorbar(im, ax=ax, shrink=0.9, pad=0.02, aspect=22)
        cb.set_label(rot)
        cb.outline.set_linewidth(0.4)
    ax1.set_ylabel("$V$ (cryptographic vulnerability)")
    ax2.text(0.02, 0.365, "$V = 0.35$", ha="left", va="bottom", fontsize=7, color=estilo.TINTA, zorder=5,
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax1.text(0.98, 0.365, "$V = 0.35$", ha="right", va="bottom", fontsize=7, color="white", zorder=5)
    ax1.text(0.98, 0.985, "$V = 1.00$", ha="right", va="top", fontsize=7, color="white", zorder=5)
    cap = ieq >= 100 - 1e-9
    if cap.any():
        ax2.contourf(E, V, cap.astype(float), levels=[0.5, 1.5], colors="none", hatches=["////"])
        ax2.contour(E, V, cap.astype(float), levels=[0.5], colors="white", linewidths=1.0)
        ax2.legend(handles=[Patch(facecolor="none", edgecolor="white", hatch="////", label="IEQ = 100 (cap)")],
                   loc="lower left", fontsize=7, frameon=True, facecolor=estilo.RAMPA_ESCURA, edgecolor="none",
                   labelcolor="white", borderpad=0.4)
    gravar(fig, "capitulo01", "mapa_ev")


ROTULOS_SINAL = {
    "hsts_ativo": "HSTS active", "csp_ativo": "CSP active", "x_content_type_options": "X-Content-Type-Options",
    "cert_self_signed": "Self-signed certificate", "cert_expiracao": "Certificate expiry",
    "headers_vazados": "Leaked headers", "cert_san_count": "Certificate SAN count", "cdn_waf_count": "CDN/WAF count",
    "caa_ausente": "CAA absent", "autenticacao_email": "Email authentication", "dnssec_ausente": "DNSSEC absent",
    "cookie_secure_ausente": "Cookie Secure absent", "cookie_httponly_ausente": "Cookie HttpOnly absent",
    "cookie_samesite_fraco": "Cookie SameSite weak", "portas_administrativas_expostas": "Administrative ports exposed",
    "admin_udp_exposto": "Administrative UDP exposed", "dominio_expiracao": "Domain expiry",
    "dominio_locks_ausentes": "Domain locks absent", "blast_radius_infra_publico": "Public infrastructure blast radius",
    "ocsp_stapling_ausente": "OCSP stapling absent", "tenancy_saas_cname": "SaaS tenancy (CNAME)",
}
# Reading groups with more than one signal: group name (the not-read term applies to the whole group).
ROTULOS_GRUPO = {"headers_vazados": "Headers, cookies, CDN and tenancy (6 signals)",
                 "caa_ausente": "CAA and email authentication (2 signals)"}


def cap05_m3_coeficientes():
    """Chapter 5: the 36 standardized coefficients of the frozen M3, signal values and not-read terms."""
    linhas = ler_csv("cap05_m3_coeficientes.csv")
    paineis = [("valor", lambda r: ROTULOS_SINAL[r["sinal"]], "Signal values"),
               ("nao_lido", lambda r: ROTULOS_GRUPO.get(r["rotulo"], ROTULOS_SINAL[r["rotulo"]]) + " unread",
                "Unread-group terms")]
    if [sum(r["tipo"] == t for r in linhas) for t, _, _ in paineis] != [21, 15]:
        raise SystemExit("cap05_m3_coeficientes: expected 21 values and 15 not-read terms")
    fig, axs = plt.subplots(2, 1, figsize=(estilo.LARGURA_TEXTO, 195 * estilo.MM),
                            height_ratios=[21, 15], sharex=True)
    for ax, (tipo, nome, _), letra in zip(axs, paineis, "ab"):
        rs = sorted((r for r in linhas if r["tipo"] == tipo), key=lambda r: float(r["coeficiente"]))
        v = [float(r["coeficiente"]) for r in rs]
        ax.barh(range(len(v)), v, height=0.65, zorder=3,
                color=[estilo.SERIE[1] if c < 0 else estilo.SERIE[0] for c in v])
        ax.axvline(0, color=estilo.TINTA_2, linewidth=0.8, zorder=4)
        ax.set_yticks(range(len(v)), [nome(r) for r in rs])
        ax.set_ylim(-0.7, len(v) - 0.3)
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="y", length=0)
        ax.tick_params(axis="y", labelsize=7)
        ax.set_xlim(-0.15, 0.09)
        estilo.rotulo_painel(ax, letra)
    axs[1].set_xlabel("Standardised coefficient of frozen M3")
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color=estilo.SERIE[0], label="Positive"), Patch(color=estilo.SERIE[1], label="Negative")],
               loc="outside upper center", ncol=2, fontsize=7.5)
    gravar(fig, "capitulo05", "m3_coeficientes")


def cap07_s2_calibracao():
    """Chapter 7: calibration by deciles in the confirmatory set; observed rate against mean predicted probability."""
    import numpy as np
    linhas = ler_csv("cap07_s2_calibracao.csv")
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_MEIA * 1.25, estilo.LARGURA_MEIA * 1.25))
    lim = 1.05 * max(100 * float(r[k]) for r in linhas for k in ("p_medio", "taxa_observada"))
    ax.plot([0, lim], [0, lim], color=estilo.REFERENCIA, linewidth=0.8, linestyle=(0, (3, 2)), zorder=2,
            label="Perfect calibration")
    for i, (m, nome) in enumerate((("M3", "M3 (frozen)"), ("M0b", "M0b (book form, refitted)"))):
        rs = [r for r in linhas if r["modelo"] == m]
        x = [100 * float(r["p_medio"]) for r in rs]
        y = [100 * float(r["taxa_observada"]) for r in rs]
        ax.plot(x, y, color=estilo.SERIE[i], linewidth=0.7, marker=estilo.MARCADOR[i], markersize=4, zorder=3 + i,
                label=nome)
    ax.set_xlim(0, lim)
    ax.set_ylim(0, lim)
    ax.set_aspect("equal")
    ax.set_xlabel("Mean predicted probability in the decile (%)")
    ax.set_ylabel("Observed rate in the decile (%)")
    ax.legend(loc="upper left", fontsize=7.5)
    gravar(fig, "capitulo07", "s2_calibracao")


def cap07_s2_publicacao():
    """Chapter 7: AUC of the bagging E by time between the first REACH publication and the first collection."""
    rotulos = {"depois_da_coleta": "On or after\nfirst collection", "ate_1_ano_antes": "Up to 1 year\nbefore",
               "1_a_2_anos_antes": "1 to 2 years\nbefore", "2_a_4_anos_antes": "2 to 4 years\nbefore",
               "mais_de_4_anos_antes": "More than 4 years\nbefore"}
    d = {r["grupo"]: r for r in ler_csv("cap07_s2_publicacao.csv")}
    fig, ax = plt.subplots(figsize=(estilo.LARGURA_TEXTO, 66 * estilo.MM))
    for i, g in enumerate(rotulos):
        auc, ep = float(d[g]["auc"]), float(d[g]["auc_ep"])
        ax.errorbar(i, auc, yerr=ep, fmt=estilo.MARCADOR[0], color=estilo.SERIE[0], capsize=3, elinewidth=1.0,
                    markersize=5, zorder=3)
        ax.annotate(f"{auc:.3f}", (i, auc), xytext=(8, 0), textcoords="offset points", ha="left", va="center",
                    fontsize=7.5, color=estilo.TINTA_2)
    ax.set_xticks(range(len(rotulos)), [f"{n}\n(n = {int(d[g]['positivos']):,})" for g, n in rotulos.items()])
    ax.set_xlim(-0.5, len(rotulos) - 0.5)
    ax.set_ylim(0.66, 0.80)
    ax.set_xlabel("First REACH publication relative to first collection (n = positives)")
    ax.set_ylabel("AUC (bar: \u00b11 SE)")
    ax.grid(axis="x", visible=False)
    gravar(fig, "capitulo07", "s2_publicacao")


def cap07_s2_cdn():
    """Chapter 7: split by CDN on the critical host; only the values stored in impacto_cdn.json."""
    d = {r["grupo"]: r for r in ler_csv("cap07_s2_cdn.csv")}
    grupos = [("com_cdn", "CDN read on\ncritical host"), ("sem_cdn", "No CDN"), ("todos", "All")]
    # (a) is measured in the development part; (b), (c) and (d) on the whole base with the CDN signal read on the critical
    # host (impacto_cdn.py: quantiles, deviance and fraction over m, AUC over m & dev). The labels say this.
    rot = [f"{n}\nn = {int(d[g]['dev_empresas']):,}\n{int(d[g]['dev_incidentes']):,} positives"
           for g, n in grupos]
    rot_base = [n for _, n in grupos]
    fig, axs = plt.subplots(2, 2, figsize=(estilo.LARGURA_TEXTO, 130 * estilo.MM))
    (a, b), (c, e) = axs
    xs = range(3)
    for ax, chaves, nomes, yl in ((a, ("auc_emax", "auc_x"), ("Company max $E$", "Company $V\\sqrt{E}$"), "AUC"),
                                  (b, ("emax_dp", "x_dp"), ("Company max $E$", "Company $V\\sqrt{E}$"),
                                   "Standard deviation")):
        for i, (k, nm) in enumerate(zip(chaves, nomes)):
            ax.scatter([x + (i - 0.5) * 0.18 for x in xs], [float(d[g][k]) for g, _ in grupos], s=26,
                       marker=estilo.MARCADOR[i], color=estilo.SERIE[i], linewidths=0, zorder=3, label=nm)
            for x, (g, _) in zip(xs, grupos):
                ax.annotate(f"{float(d[g][k]):.3f}", (x + (i - 0.5) * 0.18, float(d[g][k])),
                            xytext=(0, 6 if i == 0 else -6), textcoords="offset points", ha="center",
                            va="bottom" if i == 0 else "top", fontsize=6.5, color=estilo.TINTA_2)
        ax.set_xticks(list(xs), rot if ax is a else rot_base, fontsize=6.5)
        ax.set_xlim(-0.5, 2.5)
        ax.set_ylabel(yl)
        ax.grid(axis="x", visible=False)
    a.set_ylim(0.60, 0.72)
    a.set_xlabel("Development part", fontsize=7.5)
    b.set_xlabel("Whole base", fontsize=7.5)
    c.set_xlabel("Whole base", fontsize=7.5)
    b.set_ylim(0.05, 0.22)
    # (c) fraction of critical hosts with V = 0.35
    cc = [("com_cdn", "CDN read on\ncritical host"), ("sem_cdn", "No CDN")]
    c.bar(range(2), [100 * float(d[g]["frac_v035_critico"]) for g, _ in cc], width=0.5, color=estilo.SERIE[0], zorder=3)
    for i, (g, _) in enumerate(cc):
        v = 100 * float(d[g]["frac_v035_critico"])
        c.annotate(f"{v:.1f}%", (i, v), xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                   fontsize=7.5, color=estilo.TINTA_2)
    c.set_xticks(range(2), [n for _, n in cc])
    c.set_xlim(-0.6, 1.6)
    c.set_ylim(0, 75)
    c.set_ylabel("Critical hosts\nwith $V = 0.35$ (%)", fontsize=8)
    c.grid(axis="x", visible=False)
    # (d) percentis 10, 50 e 90 guardados (impacto_cdn.py)
    for i, (pref, nm) in enumerate((("emax", "Company max $E$"), ("x", "Company $V\\sqrt{E}$"))):
        for j, (g, _) in enumerate(grupos):
            ys = [float(d[g][f"{pref}_p{q}"]) for q in (10, 50, 90)]
            xp = j + (i - 0.5) * 0.3
            e.plot([xp, xp], [ys[0], ys[2]], color=estilo.SERIE[i], linewidth=1.2, zorder=2)
            e.scatter([xp] * 3, ys, s=[14, 26, 14], marker=estilo.MARCADOR[i], color=estilo.SERIE[i], linewidths=0,
                      zorder=3, label=nm if j == 0 else None)
    e.set_xticks(list(xs), rot_base, fontsize=6.5)
    e.set_xlim(-0.5, 2.5)
    e.set_ylim(0.1, 0.75)
    e.set_ylabel("Value")
    e.set_xlabel("Whole base. Large marker: median;\nbar: 10th to 90th percentile", fontsize=7.5)
    e.grid(axis="x", visible=False)
    fig.legend(*a.get_legend_handles_labels(), loc="outside upper center", ncol=2, fontsize=7.5)
    for ax, l in zip((a, b, c, e), "abcd"):
        estilo.rotulo_painel(ax, l)
    gravar(fig, "capitulo07", "s2_cdn")


FIGURAS = {**FIGURAS, "cap05_leitura": cap05_leitura, "cap05_decomposicao": cap05_decomposicao,"cap02_celulas": cap02_celulas,
           "cap02_horizonte": cap02_horizonte, "cap07_escada": cap07_escada, "cap07_secoes": cap07_secoes,
           "cap07_leitura": cap07_leitura, "cap07_ct": cap07_ct, "cap06_estados": cap06_estados,
           "cap06_secoes": cap06_secoes, "cap06_robustez": cap06_robustez, "cap01_disputa": cap01_disputa,
           "cap01_horizonte": cap01_horizonte, "cap07_s2_diferencas": cap07_s2_diferencas,
           "cap09_impacto": cap09_impacto, "cap01_mapa_ev": cap01_mapa_ev,
           "cap05_m3_coeficientes": cap05_m3_coeficientes, "cap07_s2_calibracao": cap07_s2_calibracao,
           "cap07_s2_publicacao": cap07_s2_publicacao, "cap07_s2_cdn": cap07_s2_cdn,
           "taxonomia_mapa": taxonomia_mapa, "taxonomia_grupos": taxonomia_grupos,
           "taxonomia_absrel": taxonomia_absrel, "taxonomia_modos": taxonomia_modos,
           "taxonomia_f2": taxonomia_f2, "taxonomia_f3": taxonomia_f3}


def main(nomes):
    estilo.aplicar()
    for nome in nomes or FIGURAS:
        if nome not in FIGURAS:
            raise SystemExit(f"unknown figure: {nome} (known: {', '.join(FIGURAS)})")
        FIGURAS[nome]()


if __name__ == "__main__":
    main(sys.argv[1:])
