"""Single style of the data figures of the IEQ book.

Every data figure goes through here (livro/scripts/gerar_figuras.py). No color, font or size chosen inside
a figure: if something is missing, add it here, so that it applies to all.

- Identity: that of the new GWK site, the same as livro/identidade.sty. Inter font (that of the book text), embedded
  as OpenType; no LaTeX in the figures.
- Sizes: the text width of main.tex (scrbook, A4, 150 mm) and proportional half width.
- Color by function: one series uses color 1; different series use the colors in the fixed order, never recycled. Palette
  validated (skill dataviz, validate_palette.js --mode light, 2026-11-06): wine #8C2A36 (that of the site), steel blue #2F6F9F
  and ochre #B07A12 pass on lightness band, chroma, color-blindness separation, normal-vision floor and contrast
  of 3:1 with white. Each series also has its own marker, for grayscale printing.
- Text in neutral ink, never in the series color. Discrete grid and axes. No title inside the chart: the title is the
  LaTeX caption.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

MM = 1 / 25.4
LARGURA_TEXTO = 150 * MM
LARGURA_MEIA = LARGURA_TEXTO * (78 / 160)
ALTURA_PADRAO = 58 * MM

SERIE = ["#8c2a36", "#2f6f9f", "#b07a12"]
MARCADOR = ["o", "s", "^"]
TINTA = "#141416"
TINTA_2 = "#5c5b5f"
GRADE = "#ebe6e4"
REFERENCIA = "#8f8a89"
# Sequential ramp (magnitude): a single hue, from almost white to dark wine.
FUNDO_RAMPA = "#f6eeed"
RAMPA_ESCURA = "#3a0d15"


INTER = ["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
         "/usr/share/fonts/opentype/inter/Inter-Italic.otf"]


def aplicar():
    from matplotlib import font_manager
    for f in INTER:
        font_manager.fontManager.addfont(f)
    plt.rcParams.update({
        "text.usetex": False,
        "font.family": "Inter",
        "mathtext.fontset": "custom",
        "mathtext.rm": "Inter",
        "mathtext.it": "Inter:italic",
        "mathtext.bf": "Inter:medium",
        "axes.formatter.use_mathtext": False,
        "font.size": 9,
        "axes.labelsize": 9,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 8,
        "text.color": TINTA,
        "axes.labelcolor": TINTA,
        "axes.edgecolor": TINTA_2,
        "xtick.color": TINTA_2,
        "ytick.color": TINTA_2,
        "axes.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRADE,
        "grid.linewidth": 0.6,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.size": 3,
        "ytick.major.size": 3,
        "lines.linewidth": 1.4,
        "lines.markersize": 4.5,
        "legend.frameon": False,
        "legend.handlelength": 1.8,
        "figure.constrained_layout.use": True,
        "savefig.dpi": 300,
        "pdf.fonttype": 42,
    })


def rotulo_painel(ax, letra):
    """Panel letter, (a), (b)..., in the upper left corner, outside the data area."""
    ax.annotate(f"({letra})", xy=(0, 1), xycoords="axes fraction", xytext=(-22, 8),
                textcoords="offset points", ha="left", va="bottom", fontsize=9, color=TINTA)
