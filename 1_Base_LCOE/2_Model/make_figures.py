"""Write the paper figures from the model outputs (reads outputs only; it never runs the model).

    python 2_Model/make_figures.py              # fig1a, fig1b, fig2a, fig2b, fig3a, fig3b, fig4a, fig4b as PNG (for LaTeX)
    python 2_Model/make_figures.py fig3a        # only these
    python 2_Model/make_figures.py --pdf        # also a vector PDF of each (for the journal submission)

Inputs: 3_Data_Outputs/lcoe_results.csv (run.py), 3_Data_Outputs/price_breakdown.csv and 3_Data_Outputs/financing_share_summary.csv
(lcoe_gap_breakdown.py), 3_Data_Outputs/beats_gas_share.csv and cheapest_by_country.csv (competitiveness.py). Output: 3_Data_Outputs/figures/.

Nature figure rules followed (nature.com/nature/for-authors/final-submission; Guide to preparing final artwork):
183 mm wide (double column); Arial/Helvetica; text 5-7 pt; panel labels 8 pt bold upright a, b; line
weights 0.25-1 pt; one file per panel, each with its letter; editable vector PDF for submission (--pdf).
SSP colours are the Okabe-Ito colour-blind-safe set. All text black; no grid lines.
Needs: pandas, matplotlib, geopandas==0.14.* (bundled Natural Earth outlines), plotly (interactive only).
"""
import sys, json, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "3_Data_Outputs" / "lcoe_results.csv"
BREAKDOWN = ROOT / "3_Data_Outputs" / "price_breakdown.csv"
FIN_SHARE = ROOT / "3_Data_Outputs" / "financing_share_summary.csv"
BEATS_GAS = ROOT / "3_Data_Outputs" / "beats_gas_share.csv"
CHEAPEST = ROOT / "3_Data_Outputs" / "cheapest_by_country.csv"
OUT = ROOT / "3_Data_Outputs" / "figures"
PDF = "--pdf" in sys.argv

# ---------------------------------------------------------------- shared style (Nature)
MM = 1 / 25.4
WIDTH = 183 * MM                       # double-column width, inches
T_MAX, T_SMALL, T_LABEL = 7, 6, 8      # pt: largest text, tick/annotation text, panel letters
LW = 1.0                               # data lines (pt); Nature: 0.25-1 pt
SSPS = ["SSP1", "SSP2", "SSP3", "SSP4", "SSP5"]
SSP_COL = {"SSP1": "#009E73", "SSP2": "#0072B2", "SSP3": "#D55E00", "SSP4": "#CC79A7", "SSP5": "#E69F00"}  # Okabe-Ito
SSP_NAME = {"SSP1": "SSP1 sustainability", "SSP2": "SSP2 middle of the road", "SSP3": "SSP3 regional rivalry",
            "SSP4": "SSP4 inequality", "SSP5": "SSP5 fossil-fuelled development"}
INK = "#000000"                        # all text and axes black
BLUES = ["#e8f1fb", "#9cc4f0", "#257de0", "#0f3f7a"]   # map: one hue, light to dark
SUN = "#f4b183"                        # capacity factor bars
SOLAR, WIND, GAS = "#E69F00", "#56B4E9", "#7f7f7f"   # Fig. 3b (Okabe-Ito orange, sky blue; grey)
DOWN, UP, END = "#0072B2", "#D55E00", "#595959"        # Fig. 3a waterfall
LATAM = "Latin America and the Caribbean"
BREAKDOWN_KIND = "step by step"        # or "average of all orders": the two columns in price_breakdown.csv


def short(r):
    return r.replace(LATAM, "Latin America")


def mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
                         "font.size": T_MAX, "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK,
                         "ytick.color": INK, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
                         "axes.labelsize": T_MAX, "xtick.labelsize": T_SMALL, "ytick.labelsize": T_SMALL,
                         "legend.fontsize": T_SMALL, "pdf.fonttype": 42, "ps.fonttype": 42})
    return plt


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=600)                      # PNG for LaTeX, at print size
    print("wrote", OUT / f"{name}.png")
    if PDF:
        fig.savefig(OUT / f"{name}.pdf")                           # editable vector, fonts embedded (Type 42)
        print("wrote", OUT / f"{name}.pdf")


def letter(sf, s, x=0.0, y=1.0):
    """Nature panel label: 8 pt bold upright, top-left of the panel."""
    sf.text(x, y, s, fontsize=T_LABEL, fontweight="bold", color=INK, va="top", ha="left", transform=sf.transSubfigure)


def tidy(ax, left=True):
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    if not left: ax.spines["left"].set_visible(False)
    ax.tick_params(length=2.5, labelsize=T_SMALL)


def ssp_legend(sf, plt, y, x_mid=None, x_left=None):
    """One row of SSP swatches and names at height y (subfigure coordinates), centred or from x_left."""
    sf.figure.canvas.draw()
    widths = []
    for k in SSPS:
        tx = sf.text(0, 0, SSP_NAME[k], fontsize=T_SMALL)
        widths.append(tx.get_window_extent().width / sf.bbox.width); tx.remove()
    total = sum(0.032 + w for w in widths) + 0.03 * (len(widths) - 1)
    x = x_left if x_left is not None else x_mid - total / 2
    for k, w in zip(SSPS, widths):
        sf.add_artist(plt.Line2D([x, x + 0.025], [y, y], color=SSP_COL[k], lw=LW, transform=sf.transSubfigure))
        sf.text(x + 0.032, y, SSP_NAME[k], fontsize=T_SMALL, color=INK, va="center", transform=sf.transSubfigure)
        x += 0.032 + w + 0.03


def single(name, panel, lab, height, width=WIDTH):
    """One panel as its own file (1a, 1b, 2a, 2b, 3a, 3b), Nature style, with its letter."""
    plt = mpl()
    fig = plt.figure(figsize=(width, height))
    sf = fig.subfigures(1, 1)
    panel(sf, plt); letter(sf, lab)
    save(fig, name); plt.close(fig)


# ---------------------------------------------------------------- data
def load():
    """Real WACC: Solar PV rows stand in for all Mature technologies (same WACC); Strong policy; CENTRAL case."""
    d = pd.read_csv(RESULTS)
    d["Region"] = d.Region.replace({"Latin America and the Caribbea": LATAM})
    s = d[(d.Technology == "Solar PV") & (d.Policy == "Strong")].copy()
    s["wacc"] = s.r * 100
    return s


def load_lcoe():
    """All technologies, Strong policy, CENTRAL WACC."""
    d = pd.read_csv(RESULTS)
    d["Region"] = d.Region.replace({"Latin America and the Caribbea": LATAM})
    return d[d.Policy == "Strong"].copy()


# ---------------------------------------------------------------- Fig. 1 (Results 2.1)
def _world():
    import geopandas as gpd
    w = gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
    w = w[w.name != "Antarctica"].copy()
    fix = {"France": "FRA", "Norway": "NOR", "N. Cyprus": "CYP"}   # low-res file uses -99 for these
    w["iso"] = [fix.get(n, i) for n, i in zip(w.name, w.iso_a3)]
    return w


def _map(sf, plt, values, label, vmax, extend="neither"):
    """One-hue world map of `values` (columns Code, v) drawn into subfigure sf."""
    from matplotlib.colors import LinearSegmentedColormap, Normalize
    cmap = LinearSegmentedColormap.from_list("blu", BLUES); norm = Normalize(0, vmax)
    ax = sf.add_axes([0.0, 0.2, 1.0, 0.80])
    m = _world().merge(values, left_on="iso", right_on="Code", how="left").to_crs("ESRI:54030")
    m[m.v.isna()].plot(ax=ax, color="#d9d9d9", edgecolor="white", linewidth=0.25)
    m[m.v.notna()].plot(ax=ax, column="v", cmap=cmap, norm=norm, edgecolor="white", linewidth=0.25)
    ax.axis("off")
    cb = sf.colorbar(plt.cm.ScalarMappable(cmap=cmap, norm=norm), cax=sf.add_axes([0.22, 0.15, 0.56, 0.03]),
                     orientation="horizontal", extend=extend)
    cb.set_label(label, fontsize=T_SMALL, color=INK, labelpad=2)
    cb.outline.set_visible(False); cb.ax.tick_params(labelsize=5.5, length=2, width=0.6, pad=1.5)


def panel_1a(sf, plt, year=2026, vmax=14.0):
    """World map of today's real WACC (identical in all SSPs in 2026). Colour scale stops at 14%."""
    s = load()
    t = s[(s.Year == year) & (s.SSP == "SSP2")][["Code", "wacc"]].round(2)
    _map(sf, plt, t.rename(columns={"wacc": "v"}), f"Real WACC in {year} (%)", vmax, extend="max")


DROP_1B = ["Oceania"]   # six panels, 3 + 3 (Fig. 1b only)


def panel_1b(sf, plt):
    """One small panel per region (highest 2026 WACC first), five SSP lines each, shared 0-12% axis."""
    s = load()
    g = s.groupby(["Region", "SSP", "Year"]).wacc.median().reset_index()
    ncty = s.groupby("Region").Country.nunique()
    first = g[(g.Year == 2026) & (g.SSP == "SSP2")].set_index("Region").wacc
    order = [r for r in first.sort_values(ascending=False).index if r not in DROP_1B]
    axs = sf.subplots(2, 3, gridspec_kw=dict(left=0.12, right=0.98, bottom=0.12, top=0.80, wspace=0.18, hspace=0.75)).ravel()
    for i, r in enumerate(order):
        ax = axs[i]
        for k in SSPS:
            h = g[(g.Region == r) & (g.SSP == k)].sort_values("Year")
            ax.plot(h.Year, h.wacc, color=SSP_COL[k], lw=0.8, solid_capstyle="round")
        ax.set_title(short(r), fontsize=T_SMALL, fontweight="bold", color=INK, loc="left", pad=9)
        ax.annotate(f"{ncty[r]} countries", (0, 1), xycoords="axes fraction", xytext=(0, 1.5), textcoords="offset points", fontsize=5, color=INK, va="bottom")
        ax.set_xlim(2026, 2100); ax.set_ylim(0, 12)
        ax.set_xticks([2026, 2100])
        lab = ax.get_xticklabels(); lab[0].set_ha("left"); lab[-1].set_ha("right")
        ax.set_yticks(range(0, 13, 4)); tidy(ax); ax.tick_params(labelsize=5.5, length=2, pad=1.5)
        if i % 3: ax.tick_params(labelleft=False)
        else: ax.set_ylabel("Real WACC (%)", fontsize=T_SMALL, labelpad=2)
    # short legend (names of the SSPs are in the caption)
    x = 0.12
    for k in SSPS:
        sf.add_artist(plt.Line2D([x, x + 0.05], [0.955, 0.955], color=SSP_COL[k], lw=LW, transform=sf.transSubfigure))
        sf.text(x + 0.06, 0.955, k, fontsize=T_SMALL, color=INK, va="center", transform=sf.transSubfigure)
        x += 0.175
    sf.text(0.55, 0.01, "Year", fontsize=T_SMALL, color=INK, ha="center", va="bottom", transform=sf.transSubfigure)


def fig1a(): single("fig1a", panel_1a, "a", 54 * MM, width=89 * MM)    # sits beside 1b: one row, 183 mm
def fig1b(): single("fig1b", panel_1b, "b", 54 * MM, width=94 * MM)


# ---------------------------------------------------------------- Fig. 2 (Results 2.2)
TECH = ["Solar PV", "Onshore wind", "Offshore wind", "Hydropower", "Gas CCGT"]
TECH_NAME = {"Solar PV": "Solar PV", "Onshore wind": "Onshore wind", "Offshore wind": "Offshore wind",
             "Hydropower": "Hydropower", "Gas CCGT": "Gas (CCGT)"}


def panel_2a(sf, plt):
    """Median LCOE per technology 2026-2100, one line per SSP; five panels in one row; legend at the bottom."""
    d = load_lcoe()
    g = d.groupby(["Technology", "SSP", "Year"]).lcoe_total.median().reset_index()
    n = d.groupby("Technology").Country.nunique()
    axs = sf.subplots(1, 5, gridspec_kw=dict(left=0.06, right=0.99, bottom=0.30, top=0.80, wspace=0.12))
    for i, (t, ax) in enumerate(zip(TECH, axs)):
        for k in SSPS:
            h = g[(g.Technology == t) & (g.SSP == k)].sort_values("Year")
            ax.plot(h.Year, h.lcoe_total, color=SSP_COL[k], lw=0.8, solid_capstyle="round")
        ax.set_title(TECH_NAME[t], fontsize=T_SMALL, fontweight="bold", color=INK, loc="left", pad=9)
        ax.annotate(f"{n[t]} countries", (0, 1), xycoords="axes fraction", xytext=(0, 1.5), textcoords="offset points", fontsize=5, color=INK, va="bottom")
        ax.set_xlim(2026, 2100); ax.set_ylim(0, 180)
        ax.set_xticks([2026, 2050, 2075, 2100])
        lab = ax.get_xticklabels(); lab[0].set_ha("left"); lab[-1].set_ha("right")
        ax.set_yticks(range(0, 181, 60)); tidy(ax); ax.tick_params(labelsize=5.5, length=2, pad=1.5)
        if i == 0: ax.set_ylabel("LCOE (USD/MWh)", fontsize=T_SMALL, labelpad=2)
        else: ax.tick_params(labelleft=False)
    sf.text(0.525, 0.16, "Year", fontsize=T_SMALL, color=INK, ha="center", transform=sf.transSubfigure)
    ssp_legend(sf, plt, 0.05, x_mid=0.525)


def panel_2b(sf, plt):
    """Solar PV LCOE by region, 2026 -> 2050 (SSP2, median of countries), values, % fall, and a sunshine column."""
    d = load_lcoe()
    s = d[(d.Technology == "Solar PV") & (d.SSP == "SSP2")]
    g = s[s.Year.isin([2026, 2050])].pivot_table(index="Region", columns="Year", values="lcoe_total", aggfunc="median")
    cf = s[s.Year == 2026].groupby("Region").CF.median() * 100
    g = g.sort_values(2026)                      # dearest at the top
    C = SSP_COL["SSP2"]
    ax = sf.add_axes([0.15, 0.20, 0.62, 0.66])
    for i, (r, row) in enumerate(g.iterrows()):
        a, b = row[2026], row[2050]
        ax.plot([b, a], [i, i], color="#8fbfe0", lw=LW, zorder=1)
        ax.scatter(a, i, s=16, facecolor="white", edgecolor=C, lw=0.8, zorder=2)
        ax.scatter(b, i, s=16, color=C, lw=0, zorder=2)
        ax.text(a + 1.6, i, f"{a:.0f}", va="center", ha="left", fontsize=T_SMALL, color=INK)
        ax.text(b - 1.6, i, f"{b:.0f}", va="center", ha="right", fontsize=T_SMALL, color=INK, fontweight="bold")
        ax.text((a + b) / 2, i + 0.12, f"−{(1 - b / a) * 100:.0f}%", va="bottom", ha="center", fontsize=T_SMALL, color=INK)
    ax.set_yticks(range(len(g))); ax.set_yticklabels([short(r) for r in g.index], fontsize=T_SMALL)
    for lab, r in zip(ax.get_yticklabels(), g.index):
        if r == "Africa": lab.set_fontweight("bold")
    ax.set_ylim(-0.6, len(g) - 0.4); ax.set_xlim(0, 80); ax.set_xticks(range(0, 81, 20))
    ax.set_xlabel("Solar PV LCOE, SSP2 (USD/MWh), median of countries", fontsize=T_SMALL, labelpad=2); tidy(ax)
    ax.tick_params(labelsize=5.5, length=2, pad=1.5)
    ax.scatter([], [], s=16, facecolor="white", edgecolor=C, lw=0.8, label="2026")
    ax.scatter([], [], s=16, color=C, lw=0, label="2050")
    ax.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(-0.01, 1.0), handletextpad=0.3, columnspacing=1.5)
    bx = sf.add_axes([0.81, 0.20, 0.16, 0.66], sharey=ax)
    bx.barh(range(len(g)), cf.loc[g.index].values, height=0.45, color=SUN, lw=0)
    for i, v in enumerate(cf.loc[g.index].values):
        bx.text(v + 0.6, i, f"{v:.0f}%", va="center", fontsize=T_SMALL, color=INK)
    bx.set_xlim(0, 30); bx.set_xticks([0, 10, 20, 30])
    bx.set_xlabel("Solar capacity factor (%)", fontsize=T_SMALL, labelpad=2)
    bx.set_title("Sunshine", fontsize=T_SMALL, fontweight="bold", color=INK, loc="left", pad=4)
    tidy(bx, left=False); bx.tick_params(labelleft=False, left=False, labelsize=5.5, length=2, pad=1.5)


def fig2a(): single("fig2a", panel_2a, "a", 55 * MM)                     # full width, five panels in one row
def fig2b(): single("fig2b", panel_2b, "b", 58 * MM)


# ---------------------------------------------------------------- Fig. 3 (Results 2.3)
def panel_3a(sf, plt, country="Nigeria", ref="Germany"):
    """Waterfall: start at the country's solar LCOE, swap in the reference country's inputs one at a time
    (cost of capital, sunshine, building cost, running cost), end at the reference country's LCOE.
    Numbers from 3_Data_Outputs/price_breakdown.csv (lcoe_gap_breakdown.py)."""
    t = pd.read_csv(BREAKDOWN)
    t = t[(t.Country == country) & (t.Reference == ref)].iloc[0]
    steps = [("borrowing", "Cost of\ncapital"), ("sunshine", "Sunshine"),
             ("building cost", "Building\ncost"), ("running cost", "Running\ncost")]   # input values: in the caption
    ax = sf.add_axes([0.16, 0.18, 0.80, 0.64])
    level, x = t["LCOE country"], 0
    ax.bar(x, level, width=0.6, color=END, lw=0)
    ax.text(x, level + 1, f"{level:.1f}", ha="center", va="bottom", fontsize=T_SMALL, color=INK)
    labels = [country]
    for key, name in steps:
        delta = -t[f"{key} ({BREAKDOWN_KIND})"]          # price change when the reference input is swapped in
        new = level + delta; x += 1
        ax.plot([x - 1 + 0.3, x - 0.3], [level, level], color=INK, lw=0.5)
        ax.bar(x, abs(delta), bottom=min(level, new), width=0.6, color=UP if delta > 0 else DOWN, lw=0)
        ax.text(x, max(level, new) + 1, f"{delta:+.1f}".replace("-", "−"), ha="center", va="bottom",
                fontsize=T_SMALL, color=INK, fontweight="bold")
        labels.append(name); level = new
    x += 1
    ax.plot([x - 1 + 0.3, x - 0.3], [level, level], color=INK, lw=0.5)
    ax.bar(x, t["LCOE reference"], width=0.6, color=END, lw=0)
    ax.text(x, t["LCOE reference"] + 1, f"{t['LCOE reference']:.1f}", ha="center", va="bottom", fontsize=T_SMALL, color=INK)
    labels.append(ref)
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels, fontsize=T_SMALL)
    ax.set_xlim(-0.6, len(labels) - 0.4); ax.set_ylim(0, 65); ax.set_yticks(range(0, 61, 20))
    ax.set_ylabel("Solar PV LCOE (USD/MWh)"); tidy(ax); ax.tick_params(axis="x", length=0)
    sf.text(0.16, 0.95, f"{country} → {ref}: swap one input at a time", fontsize=T_MAX, fontweight="bold",
            color=INK, va="top", transform=sf.transSubfigure)
    sf.text(0.16, 0.885, "Solar PV built 2030, SSP2, strong policy", fontsize=T_SMALL, color=INK, va="top",
            transform=sf.transSubfigure)


def panel_3b(sf, plt, year=2030, ssp="SSP2"):
    """Financing share of the LCOE (Egli et al. 2018 definition) by region: solar PV, onshore wind and gas, from lcoe_gap_breakdown.py."""
    f = pd.read_csv(FIN_SHARE)
    f = f[(f.SSP == ssp) & (f.Policy == "Strong") & (f.Year == year) & (f.Region != "All countries")]
    p = f.pivot_table(index="Region", columns="Technology", values="financing_share_pct")
    p = p.sort_values("Solar PV")                               # highest share at the top
    ax = sf.add_axes([0.30, 0.15, 0.62, 0.69])
    y = np.arange(len(p)); h = 0.26
    bars = [("Solar PV", "Solar PV", SOLAR, h), ("Onshore wind", "Onshore wind", WIND, 0), ("Gas CCGT", "Gas (CCGT)", GAS, -h)]
    for col, name, colour, off in bars:
        ax.barh(y + off, p[col], height=h, color=colour, lw=0, label=name)
        for i, v in enumerate(p[col]):
            ax.text(v + 0.8, i + off, f"{v:.0f}%", va="center", fontsize=5.5, color=INK)
    ax.set_yticks(y); ax.set_yticklabels([short(r) for r in p.index], fontsize=T_MAX)
    ax.set_xlim(0, 70); ax.set_xticks(range(0, 71, 20)); ax.set_ylim(-0.6, len(p) - 0.4)
    ax.set_xlabel("Financing share of LCOE (%), median of countries"); tidy(ax)
    ax.legend(frameon=False, ncol=3, loc="lower left", bbox_to_anchor=(-0.02, 1.0), handlelength=1.2,
              handletextpad=0.4, columnspacing=1.2)
    sf.text(0.30, 0.95, f"Share of the price that pays for capital, built {year}", fontsize=T_MAX, fontweight="bold",
            color=INK, va="top", transform=sf.transSubfigure)


def fig3a(): single("fig3a", panel_3a, "a", 66 * MM, width=WIDTH / 2)    # 3a and 3b side by side
def fig3b(): single("fig3b", panel_3b, "b", 66 * MM, width=WIDTH / 2)


# ---------------------------------------------------------------- Fig. 4 (Results 2.5)
RENEWABLES = [("Solar PV", "Solar PV", SOLAR), ("Onshore wind", "Onshore wind", WIND),
              ("Hydropower", "Hydropower", "#009E73"), ("Offshore wind", "Offshore wind", "#0072B2")]


def panel_4(sf, plt, ssp="SSP2"):
    """Share of countries where each renewable is cheaper than gas; line = CENTRAL WACC, band = LOW to HIGH."""
    b = pd.read_csv(BEATS_GAS)
    b = b[(b.SSP == ssp) & (b.Policy == "Strong")]
    ax = sf.add_axes([0.13, 0.17, 0.66, 0.78])
    for tech, name, colour in RENEWABLES:
        t = b[b.Technology == tech].pivot_table(index="Year", columns="WACC case", values="share_pct")
        ax.fill_between(t.index, t["HIGH"], t["LOW"], color=colour, alpha=0.25, lw=0)
        ax.plot(t.index, t["CENTRAL"], color=colour, lw=LW)
        nudge = {"Solar PV": 4, "Onshore wind": -4}.get(tech, 0)   # the two lines end together at ~100%
        ax.text(2102, t["CENTRAL"].iloc[-1] + nudge, name, fontsize=T_SMALL, color=INK, va="center", clip_on=False)
    ax.set_xlim(2026, 2100); ax.set_xticks([2026, 2050, 2075, 2100])
    ax.set_ylim(0, 100); ax.set_yticks(range(0, 101, 25))
    ax.set_ylabel("Cheaper than gas (% of countries)", fontsize=T_SMALL, labelpad=2)
    ax.set_xlabel("Year built", fontsize=T_SMALL, labelpad=2); tidy(ax)
    ax.text(0.98, 0.04, "Lines: central interest rates\nShading: low to high interest rates", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=5.5, color=INK)


TECH_COL = {"Solar PV": SOLAR, "Onshore wind": WIND, "Hydropower": "#009E73", "Offshore wind": "#0072B2",
            "Gas CCGT": GAS}
TECH_LABEL = {"Gas CCGT": "Gas (CCGT)"}


def _tint(hex_colour, f=0.55):
    """The colour mixed with white (f = share of white), for the 2026 fill under the 2035 dashes."""
    rgb = [int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (255 - c) * f):02x}" for c in rgb)


def panel_4b(sf, plt, first=2026, then=2035, ssp="SSP2"):
    """World map: fill = cheapest technology in `first`, dashes = cheapest in `then` (CENTRAL, Strong, SSP2)."""
    import matplotlib.patches as mpatches
    c = pd.read_csv(CHEAPEST)
    c = c[(c["WACC case"] == "CENTRAL") & (c.Policy == "Strong") & (c.SSP == ssp)]
    a = c[c.Year == first][["Code", "Technology"]].rename(columns={"Technology": "t0"})
    b = c[c.Year == then][["Code", "Technology"]].rename(columns={"Technology": "t1"})
    m = _world().merge(a.merge(b, on="Code"), left_on="iso", right_on="Code", how="left").to_crs("ESRI:54030")
    ax = sf.add_axes([0.0, 0.17, 1.0, 0.83])   # same layout as the Fig. 1a map: no title, key underneath
    m[m.t0.isna()].plot(ax=ax, color="white", edgecolor="#9e9e9e", linewidth=0.2)   # no data: outline only
    plt.rcParams["hatch.linewidth"] = 0.5
    for tech, colour in TECH_COL.items():
        part = m[m.t0 == tech]
        if len(part): part.plot(ax=ax, color=_tint(colour), edgecolor="white", linewidth=0.2)
    for tech, colour in TECH_COL.items():
        part = m[m.t1 == tech]
        if len(part): part.plot(ax=ax, facecolor="none", edgecolor=colour, hatch="//////", linewidth=0)
    m.boundary.plot(ax=ax, color="white", linewidth=0.5)   # white borders on top cut the dashes at every border
    m[m.t0.isna()].boundary.plot(ax=ax, color="#9e9e9e", linewidth=0.2)   # keep no-data countries visible
    ax.axis("off")
    shown = [t for t in TECH_COL if t in set(m.t0.dropna()) | set(m.t1.dropna())]
    fills = [mpatches.Patch(facecolor=_tint(TECH_COL[t]), edgecolor="none", label=TECH_LABEL.get(t, t)) for t in shown]
    leg = sf.legend(handles=fills, loc="lower center", bbox_to_anchor=(0.5, 0.075), ncol=len(fills), frameon=False,
                    handlelength=1.0, handletextpad=0.4, columnspacing=1.0, fontsize=T_SMALL)
    sf.text(0.5, 0.045, f"Fill: cheapest in {first}.   Dashes: cheapest in {then}, in that technology's colour.",
            ha="center", va="center", fontsize=5.5, color=INK, transform=sf.transSubfigure)


def fig4a(): single("fig4a", panel_4, "a", 62 * MM, width=WIDTH / 2)    # 4a and 4b side by side
def fig4b(): single("fig4b", panel_4b, "b", 62 * MM, width=WIDTH / 2)


# ---------------------------------------------------------------- extras (not in the paper; run only when named)
REGION_COL = {"Africa": "#D55E00", "Oceania": "#CC79A7", LATAM: "#0072B2", "Asia": "#009E73",
              "Eastern Europe": "#E69F00", "Western Europe": "#56B4E9", "North America": "#000000"}


def fig1b_region(ssp="SSP2"):
    """Extra: median real WACC per region (SSP2), one line per region."""
    plt = mpl(); s = load()
    g = s[s.SSP == ssp].groupby(["Region", "Year"]).wacc.median().reset_index()
    fig = plt.figure(figsize=(WIDTH, 3.2)); ax = fig.add_axes([0.08, 0.14, 0.62, 0.8])
    for r, h in g.groupby("Region"):
        ax.plot(h.Year, h.wacc, color=REGION_COL[r], lw=LW, label=short(r))
    ax.set_xlim(2026, 2100); ax.set_ylim(0, 12); ax.set_ylabel("Real WACC (%)"); ax.set_xlabel("Year"); tidy(ax)
    ax.legend(frameon=False, loc="center left", bbox_to_anchor=(1.02, 0.5))
    save(fig, "extra_wacc_by_region"); plt.close(fig)


def fig1c_gap(year=2100, vmax=5.0):
    """Extra: real WACC in SSP3 minus SSP5 in 2100."""
    plt = mpl(); s = load()
    t = s[(s.Year == year) & s.SSP.isin(["SSP5", "SSP3"])].pivot_table(index="Code", columns="SSP", values="wacc")
    t["v"] = (t.SSP3 - t.SSP5).clip(lower=0)
    fig = plt.figure(figsize=(WIDTH, 3.6)); sf = fig.subfigures(1, 1)
    _map(sf, plt, t.reset_index()[["Code", "v"]], f"Real WACC in SSP3 minus SSP5, {year} (percentage points)", vmax)
    save(fig, "extra_gap_map"); plt.close(fig)


def interactive():
    """Extra: HTML explorer of real WACC (not used in the paper)."""
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    s = load()
    reg = s.groupby(["Region", "SSP", "Year"]).wacc.median().round(2).reset_index()
    order = s[s.Year == 2026].groupby("Region").wacc.median().sort_values(ascending=False).index.tolist()
    fig = make_subplots(rows=2, cols=4, shared_xaxes=True, shared_yaxes=True, subplot_titles=[short(r) for r in order],
                        horizontal_spacing=0.04, vertical_spacing=0.12)
    for i, r in enumerate(order):
        for ssp in SSPS:
            h = reg[(reg.Region == r) & (reg.SSP == ssp)].sort_values("Year")
            fig.add_trace(go.Scatter(x=h.Year, y=h.wacc, mode="lines+markers", name=SSP_NAME[ssp], legendgroup=ssp,
                                     showlegend=(i == 0), line=dict(color=SSP_COL[ssp], width=2), marker=dict(size=5),
                                     hovertemplate=f"{r}<br>{ssp}<br>%{{x}}: %{{y:.2f}}%<extra></extra>"),
                          row=i // 4 + 1, col=i % 4 + 1)
    fig.update_yaxes(range=[0, 12.5], showgrid=False, zeroline=False)
    fig.update_xaxes(tickvals=[2030, 2050, 2075, 2100], showgrid=False)
    fig.update_layout(template="simple_white", height=560, width=1100, font=dict(family="Arial", size=12),
                      yaxis_title="Real WACC (%)", legend=dict(orientation="h", y=-0.08), margin=dict(t=60))
    lines = fig.to_html(full_html=False, include_plotlyjs="cdn", div_id="lines")
    years = sorted(s.Year.unique().tolist())
    cd = {f"{ssp}|{y}": s[(s.SSP == ssp) & (s.Year == y)].set_index("Code").wacc.round(2).to_dict() for ssp in SSPS for y in years}
    codes = sorted(s.Code.unique().tolist()); names = s.drop_duplicates("Code").set_index("Code").Country.to_dict()
    mp = go.Figure(go.Choropleth(locations=codes, z=[cd["SSP2|2100"].get(c) for c in codes], text=[names[c] for c in codes],
                                 zmin=0, zmax=16, colorscale=[[0, BLUES[0]], [0.33, BLUES[1]], [0.66, BLUES[2]], [1, BLUES[3]]],
                                 marker_line_color="white", marker_line_width=0.3, colorbar=dict(title="Real WACC (%)"),
                                 hovertemplate="%{text}<br>%{z:.1f}%<extra></extra>"))
    mp.update_geos(showframe=False, showcoastlines=False, projection_type="robinson", showcountries=False,
                   showland=True, landcolor="#d9d9d9")
    mp.update_layout(template="simple_white", height=520, width=1100, margin=dict(t=20, b=0, l=0, r=0))
    mapdiv = mp.to_html(full_html=False, include_plotlyjs=False, div_id="map")
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>Real WACC explorer</title>
<style>body{{font-family:Arial,Helvetica,sans-serif;margin:24px;color:#000}}label{{margin-right:18px}}</style></head><body>
<h2>Real WACC explorer</h2>{lines}<h2>Map</h2>
<label>SSP <select id="ssp">{"".join(f'<option>{x}</option>' for x in SSPS)}</select></label>
<label>Year <select id="yr">{"".join(f'<option{" selected" if y == 2100 else ""}>{y}</option>' for y in years)}</select></label>
{mapdiv}<script>const D={json.dumps(cd)};const C={json.dumps(codes)};
function upd(){{const k=document.getElementById('ssp').value+'|'+document.getElementById('yr').value;
Plotly.restyle('map',{{z:[C.map(c=>D[k][c]??null)]}});}}
document.getElementById('ssp').onchange=upd;document.getElementById('yr').onchange=upd;
document.getElementById('ssp').value='SSP2';</script></body></html>"""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "interactive_wacc_explorer.html").write_text(html, encoding="utf-8")
    print("wrote", OUT / "interactive_wacc_explorer.html")


FIGURES = {"fig1a": fig1a, "fig1b": fig1b, "fig2a": fig2a, "fig2b": fig2b, "fig3a": fig3a, "fig3b": fig3b, "fig4a": fig4a, "fig4b": fig4b,
           "extra_wacc_by_region": fig1b_region, "extra_gap_map": fig1c_gap, "interactive": interactive}
DEFAULT = ["fig1a", "fig1b", "fig2a", "fig2b", "fig3a", "fig3b", "fig4a", "fig4b"]   # the figures LaTeX includes; extras run only when named

if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if not a.startswith("--")] or DEFAULT
    for name in want:
        FIGURES[name]()
