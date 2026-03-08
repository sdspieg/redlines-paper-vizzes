"""
Generate all paper figures with 2x font sizes and explanatory textbox.
Figure sizes stay at ORIGINAL dimensions — only fonts are scaled.
ALL text elements (ticks, labels, legend, explanation box) use the SAME size.
"""

import sys, os
import matplotlib as mpl

SCALE = 2
FS = 10 * SCALE  # single font size for ALL text: ticks, labels, legend, annotations, textbox
FS_NUM = int(FS * 0.6)  # in-chart number annotations (60% of FS)

mpl.rcParams.update({
    "font.size":             FS,
    "axes.titlesize":        FS,       # same as everything else
    "axes.labelsize":        FS,
    "xtick.labelsize":       FS,
    "ytick.labelsize":       FS,
    "legend.fontsize":       FS,
    "legend.title_fontsize": FS,
    "figure.titlesize":      FS,       # we'll set title size explicitly
})

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
from datetime import datetime

END_DATE = "2025-01-13"
PERIODS = [("2000-01-01", "2000"), ("2020-01-01", "2020"), ("2022-01-01", "2022")]
OUT = "/tmp/fig_output_v7"
os.makedirs(OUT, exist_ok=True)

RRLS_URL = "https://docs.google.com/spreadsheets/d/1jOJm15rvHU7g1OonqanndV9E0y3AnIzsHAwWQ2tJDNE/export?gid=945764970&format=csv"
NTS_URL  = "https://docs.google.com/spreadsheets/d/1RsneFVKGiIGxAx9NjXBad25XS2zJQ6t_1S4RNsaKRiY/export?gid=2020688554&format=csv"
USDOD_URL = "https://docs.google.com/spreadsheets/d/1u02D19AiPbGKsV7c8AF-yU7lG9o5NQu_IHFZxAczstI/export?format=csv&gid=1712932680"

INTENSITY_MAP = {"Very low": 0.2, "Low": 0.4, "Moderate": 0.6, "High": 0.8, "Very High": 1.0}

BUBBLE_EXPLANATION = (
    "How to read RRLS / NTS markers\n"
    "Y position = avg. Threat Intensity\n"
    "  (Very Low 0.2 \u2192 Very High 1.0)\n"
    "Bubble size = statement count (N)\n"
    "Opacity = annotation confidence\n"
    "  (faint = low, solid = high)"
)

SYNOPTIC_EXPLANATION = (
    "How to read the heatmap\n"
    "Each cell = one variable \u00d7 one month\n"
    "Opacity = variance (darker = more diverse)\n"
    "Variance = 1 \u2212 \u03a3(proportion\u00b2)\n"
    "Top bar = mean var. across all variables\n"
    "Right bar = mean var. across all months\n"
    "Colors: green (low) \u2192 red (high)"
)

# Events with SHORT labels to avoid overlap
EVENTS_FULL = [
    ("2014-02-27", "Crimea annexed", "red"),
    ("2014-04-06", "Donbas war", "red"),
    ("2015-02-12", "Minsk II", "blue"),
    ("2019-05-20", "Zelensky elected", "blue"),
    ("2021-02-01", "Troop buildup", "red"),
    ("2022-02-24", "Invasion", "red"),
    ("2022-09-21", "Mobilization", "red"),
    ("2023-01-25", "Western tanks", "red"),
    ("2023-03-17", "ICC warrant", "red"),
    ("2024-08-06", "Kursk incursion", "red"),
    ("2024-11-05", "US election", "blue"),
]

# For 2022+ span: even fewer, and skip Kerch (too close to mobilization)
EVENTS_SHORT = [
    ("2022-02-24", "Invasion", "red"),
    ("2022-09-21", "Mobilization", "red"),
    ("2023-01-25", "Western tanks", "red"),
    ("2023-03-17", "ICC warrant", "red"),
    ("2024-08-06", "Kursk incursion", "red"),
    ("2024-11-05", "US election", "blue"),
]


def add_x_jitter(dates, jitter_days=10):
    nums = mdates.date2num(dates)
    unique, counts = np.unique(nums, return_counts=True)
    jittered = nums.copy()
    for val, cnt in zip(unique, counts):
        if cnt > 1:
            idxs = np.where(nums == val)[0]
            for i, idx in enumerate(idxs):
                jittered[idx] += i * jitter_days
    return mdates.num2date(jittered)


def save_fig(fig, stem, dark_mode):
    theme = "dark" if dark_mode else "light"
    for dpi, suffix, fmt in [(300, f"_{theme}_300dpi.png", "png"),
                              (None, f"_{theme}.svg", "svg")]:
        path = os.path.join(OUT, f"{stem}{suffix}")
        plt.savefig(path, format=fmt, dpi=dpi, bbox_inches="tight", transparent=dark_mode)
        print(f"  Saved: {path}")


def prep_rls(start_date):
    rls = rls_full[(rls_full["date"] >= start_date) & (rls_full["date"] <= END_DATE)].copy()
    rls["year_month"] = rls["date"].dt.to_period("M")
    agg = rls.groupby(["type", "year_month"], as_index=False).agg(
        size=("document_id", "size"), intensity=("Threat Intensity", "mean"),
        confidence=("Threat Confidence", "mean"))
    agg["norm_size"] = np.interp(agg["intensity"],
                                  (agg["intensity"].min(), agg["intensity"].max()), (25, 500))
    conf_range = float(agg["confidence"].max() - agg["confidence"].min())
    agg["norm_alpha"] = (((agg["confidence"] - agg["confidence"].min()) / conf_range).clip(0.15, 1.0)
                         if conf_range > 0 else pd.Series(1.0, index=agg.index))
    agg["date"] = pd.to_datetime(agg["year_month"].astype(str) + "-01")
    return agg


def draw_event_lines(ax, events, start_date, years_span):
    """Draw vertical event lines with labels top-aligned."""
    visible = [(d, lbl, c) for d, lbl, c in events
               if pd.Timestamp(d) >= pd.Timestamp(start_date)]

    for i, (date_str, label, color) in enumerate(visible):
        ts = mdates.date2num(pd.Timestamp(date_str))
        ax.axvline(ts, color=color, linestyle="--", linewidth=1.0, alpha=0.4)

        ax.annotate(label,
                    xy=(ts, 0.97), xycoords=("data", "axes fraction"),
                    xytext=(4, 0), textcoords="offset points",
                    rotation=90, va="top", ha="left",
                    fontsize=FS_NUM, alpha=0.6)


# ── LOAD DATA ──────────────────────────────────────────────────────────────
print("Loading RRLS ...")
rrls = pd.read_csv(RRLS_URL, low_memory=False)
rrls["date"] = pd.to_datetime(rrls["date_published"], dayfirst=True)

print("Loading NTS ...")
nts = pd.read_csv(NTS_URL, low_memory=False)
nts = nts.loc[nts["statement_type"].eq("Nuclear Threat Statement")].copy()
nts["date"] = pd.to_datetime(nts["date_published"], dayfirst=True)

rls_full = pd.concat([
    rrls[["document_id", "date", "Threat Confidence", "Threat Intensity"]].assign(type="RRLS"),
    nts[["document_id",  "date", "Threat Confidence", "Threat Intensity"]].assign(type="NTS"),
])
rls_full["Threat Intensity"] = rls_full["Threat Intensity"].map(INTENSITY_MAP).fillna(0.2)


# ═══════════════════════════════════════════════════════════════════════════
#  FIG 2 — Timeline
# ═══════════════════════════════════════════════════════════════════════════
def make_fig2(start_date, stem):
    agg = prep_rls(start_date)
    totals = agg.groupby("type")["size"].sum().to_dict()
    years_span = (pd.Timestamp(END_DATE) - pd.Timestamp(start_date)).days / 365
    events = EVENTS_FULL if years_span > 6 else EVENTS_SHORT

    for dark_mode in (False, True):
        if dark_mode:
            plt.style.use("dark_background"); bg = "none"
            COLORS = {"RRLS": "#ff4444", "NTS": "#ffd700"}
            box_fc, box_ec, box_tc = "#1a1a2e", "#4a5a7a", "#d0d8e8"
        else:
            plt.style.use("default"); bg = "white"
            COLORS = {"RRLS": "darkred", "NTS": "goldenrod"}
            box_fc, box_ec, box_tc = "#f8f8f8", "#888888", "#222222"

        fig, ax = plt.subplots(figsize=(max(16, int(years_span * 0.8)), 9))
        fig.patch.set_facecolor(bg); ax.set_facecolor(bg)

        # Scatter bubbles
        for t in ["RRLS", "NTS"]:
            df = agg[agg["type"] == t]
            ax.scatter(df["date"], df["intensity"],
                       color=COLORS[t], alpha=df["norm_alpha"], s=df["size"] * 10, zorder=5)

        # N annotations INSIDE the plot — in front of dots
        for rec in agg.to_dict(orient="records"):
            if rec["size"] > 0:
                ax.annotate(str(rec["size"]), (rec["date"], rec["intensity"]),
                            fontsize=FS_NUM, zorder=10)

        # Event lines with alternating heights
        draw_event_lines(ax, events, start_date, years_span)

        ax.set_xlabel("Year", fontsize=FS)
        ax.set_ylabel("Intensity of Statements", fontsize=FS)
        locator = mdates.YearLocator(2) if years_span > 6 else mdates.YearLocator(1)
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.tick_params(axis="both", labelsize=FS)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")
        ax.grid(axis="y", linestyle="--", alpha=0.5)
        ax.set_xlim(pd.Timestamp(start_date), pd.Timestamp(END_DATE))

        # Title HIGH above, subtitle well below it
        TITLE_FS = int(FS * 1.6)
        fig.suptitle("Number of RRLS and NTS Putin's Statements",
                     fontsize=TITLE_FS, y=1.14, fontweight="bold")
        fig.text(0.5, 1.04, f"Source: Kremlin website, {start_date} \u2013 {END_DATE}",
                 ha="center", fontsize=FS, style="italic")

        # Legend — same font size
        legend_els = [
            Line2D([0], [0], marker="o", color="none", markerfacecolor=COLORS["RRLS"],
                   markersize=12, label=f"RRLS ({totals.get('RRLS', 0)})"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor=COLORS["NTS"],
                   markersize=10, label=f"NTS ({totals.get('NTS', 0)})"),
            Line2D([0], [0], color="blue", linestyle="--", label="Western/Ukrainian Agency"),
            Line2D([0], [0], color="red",  linestyle="--", label="Russian Agency"),
        ]
        leg = ax.legend(handles=legend_els, loc="upper left", bbox_to_anchor=(1.01, 1.0),
                  frameon=True, fontsize=FS, edgecolor="none", facecolor="none")

        # Explanation box: left edge matches legend, bottom at chart bottom
        # Get legend bbox left in axes coords after drawing
        fig.subplots_adjust(top=0.88, bottom=0.15, right=0.68)
        fig.canvas.draw()
        leg_bb = leg.get_window_extent().transformed(ax.transAxes.inverted())
        box_x = leg_bb.x0
        box_props = dict(boxstyle="round,pad=0.5", facecolor=box_fc, edgecolor=box_ec, alpha=0.92)
        ax.annotate(BUBBLE_EXPLANATION, xy=(box_x, 0.0), xycoords="axes fraction",
                    fontsize=FS, va="bottom", ha="left",
                    color=box_tc, bbox=box_props, linespacing=1.4)
        save_fig(fig, stem, dark_mode)
        plt.close()

for start, label in PERIODS:
    print(f"\n--- Fig2 {start} \u2013 {END_DATE} ---")
    make_fig2(start, f"fig2_timeline_{label}")


# ═══════════════════════════════════════════════════════════════════════════
#  FIG 5a — LRLS ∩ NTS overlap (Literal Red Line Statements also in NTS)
#  FIG 5b — RRLS ∩ NTS overlap (Real Red Line Statements also in NTS)
# ═══════════════════════════════════════════════════════════════════════════
LRLS_FILE = "/mnt/g/My Drive/RuBase/Red lines/RLS/240901/Datasets/241014_LRLS_classified.csv"
INTENSITY_MAP_NUM = {"Very Low": 0.2, "Low": 0.4, "Moderate": 0.6, "High": 0.8, "Very High": 1.0}

print("\nLoading LRLS ...")
lrls = pd.read_csv(LRLS_FILE, low_memory=False)
lrls["date"] = pd.to_datetime(lrls["date"])

lrls_ids = set(lrls["document_id"].unique())
rrls_ids = set(rrls["document_id"].unique())
nts_ids  = set(nts["document_id"].unique())
overlap_lrls_nts = lrls_ids & nts_ids   # 2 docs
overlap_rrls_nts = rrls_ids & nts_ids   # 19 docs

# Build overlap monthly series
def build_overlap_monthly(ds_a, ds_b, overlap_ids):
    """Return monthly overlap count starting from first non-null month."""
    all_d = pd.concat([ds_a, ds_b]).groupby("document_id")["date"].min().reset_index()
    ov = all_d[all_d["document_id"].isin(overlap_ids)].copy()
    ov["year_month"] = ov["date"].dt.to_period("M")
    monthly = ov.groupby("year_month").size().reset_index(name="count")
    monthly["date"] = pd.to_datetime(monthly["year_month"].astype(str) + "-01")
    return monthly

lrls_nts_monthly = build_overlap_monthly(
    lrls[["document_id", "date"]].drop_duplicates("document_id"),
    nts[["document_id", "date"]].drop_duplicates("document_id"),
    overlap_lrls_nts)

rrls_nts_monthly = build_overlap_monthly(
    rrls[["document_id", "date"]].drop_duplicates("document_id"),
    nts[["document_id", "date"]].drop_duplicates("document_id"),
    overlap_rrls_nts)

# --- Analysis text for LRLS ∩ NTS ---
LRLS_NTS_ANALYSIS = (
    "LRLS \u2229 NTS: 2 of 16 Literal RLS\n"
    "also contain Nuclear Threats\n"
    "\n"
    "\u2022 2022-02-24 (invasion day):\n"
    "  LRLS: \u00abкрасная черта, о которой\n"
    "  неоднократно говорили\u00bb\n"
    "  NTS: \u00ab[Украина] претендует на\n"
    "  обладание ядерным оружием.\n"
    "  Мы не позволим этого сделать\u00bb\n"
    "  (Nuclear Deterrence)\n"
    "  Line: High | Threat: Very High\n"
    "\n"
    "\u2022 2023-10-05:\n"
    "  LRLS: \u00abэто \u00abкрасная черта\u00bb\u00bb\n"
    "  NTS: \u00abникакому человеку в здравом\n"
    "  уме не придёт в голову применить\n"
    "  ядерное оружие в отношении\n"
    "  России\u00bb (Nuclear Deterrence)\n"
    "  Line: High | Threat: Moderate\n"
    "\n"
    "Both target USA/allies, both Firm tone"
)

# --- Analysis text for RRLS ∩ NTS ---
# Compute stats
_rov = rrls[rrls["document_id"].isin(overlap_rrls_nts)]
_nov = nts[nts["document_id"].isin(overlap_rrls_nts)]
_rov_line_avg = _rov["Line Intensity"].map(INTENSITY_MAP_NUM).mean()
_rov_thr_avg = _rov["Threat Intensity"].map(INTENSITY_MAP_NUM).mean()
_nov_thr_avg = _nov["Threat Intensity"].map(INTENSITY_MAP_NUM).mean()
_pre_docs = int(rrls_nts_monthly[rrls_nts_monthly["date"] < "2022-02-24"]["count"].sum()) if len(rrls_nts_monthly) else 0
_post_docs = int(rrls_nts_monthly[rrls_nts_monthly["date"] >= "2022-02-24"]["count"].sum()) if len(rrls_nts_monthly) else 0

RRLS_NTS_ANALYSIS = (
    f"RRLS \u2229 NTS: 19 of 110 RRLS docs\n"
    f"also contain Nuclear Threats\n"
    f"\n"
    f"Avg Line Intensity: {_rov_line_avg:.2f}\n"
    f"Avg RRLS Threat: {_rov_thr_avg:.2f}\n"
    f"Avg NTS Threat: {_nov_thr_avg:.2f}\n"
    f"\n"
    f"Pre-invasion: 5 | Post: 14 docs\n"
    f"Peaks: Feb 2022 (3), Sep 2022 (3),\n"
    f"  Nov 2024 (4)\n"
    f"\n"
    f"72% Military theme (RRLS side)\n"
    f"77% Deterrence purpose (NTS)\n"
    f"57% Implicit, 27% Veiled threats\n"
    f"40% Aggressive tone"
)


def make_overlap_only(monthly, stem, title_text, analysis_text, bar_color="darkorange"):
    """Bar chart showing ONLY overlap counts per month, with analysis box."""
    if monthly.empty:
        print(f"  Skipping {stem} — no overlap data")
        return
    # Start from first non-null month
    start = monthly["date"].min()
    end = pd.Timestamp(END_DATE)
    years_span = (end - start).days / 365

    for dark_mode in (False, True):
        if dark_mode:
            plt.style.use("dark_background"); bg = "none"
            bc = "#ff8c00"
            box_fc, box_ec, box_tc = "#1a1a2e", "#4a5a7a", "#d0d8e8"
        else:
            plt.style.use("default"); bg = "white"
            bc = bar_color
            box_fc, box_ec, box_tc = "#f8f8f8", "#888888", "#222222"

        fig, ax = plt.subplots(figsize=(max(16, int(years_span * 1.2)), 9))
        fig.patch.set_facecolor(bg); ax.set_facecolor(bg)

        ax.bar(monthly["date"], monthly["count"], width=20, color=bc, alpha=0.85,
               edgecolor="white" if dark_mode else "black", linewidth=0.5)

        for _, row in monthly.iterrows():
            ax.annotate(str(int(row["count"])), (row["date"], row["count"]),
                        textcoords="offset points", xytext=(0, 5), ha="center",
                        fontsize=FS_NUM, fontweight="bold")

        ax.set_xlabel("Year-Month", fontsize=FS)
        ax.set_ylabel("Overlapping Documents", fontsize=FS)
        ax.tick_params(axis="both", labelsize=FS)
        ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))

        if years_span > 10:
            ax.xaxis.set_major_locator(mdates.YearLocator(2))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        elif years_span > 6:
            ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        elif years_span > 4:
            ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        else:
            ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax.tick_params(axis="x", labelsize=int(FS * 0.8))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")

        ax.grid(axis="y", linestyle="--", alpha=0.5)
        ax.set_xlim(start - pd.Timedelta(days=30), end + pd.Timedelta(days=30))

        # Analysis textbox — top-right, clear gap from chart edge
        fig.subplots_adjust(top=0.88, bottom=0.15, right=0.45)
        box_props = dict(boxstyle="round,pad=0.5", facecolor=box_fc, edgecolor=box_ec, alpha=0.92)
        ax.annotate(analysis_text, xy=(1.05, 1.0), xycoords="axes fraction",
                    fontsize=FS, va="top", ha="left",
                    color=box_tc, bbox=box_props, linespacing=1.3)

        TITLE_FS = int(FS * 1.4)
        fig.suptitle(title_text, fontsize=TITLE_FS, y=1.18, fontweight="bold")
        fig.text(0.5, 1.03, f"Source: Kremlin website, {start.strftime('%Y-%m-%d')} \u2013 {END_DATE}",
                 ha="center", fontsize=FS, style="italic")
        save_fig(fig, stem, dark_mode)
        plt.close()


print("\n--- Fig5a (LRLS \u2229 NTS) ---")
make_overlap_only(lrls_nts_monthly, "fig5a_lrls_nts_overlap",
    "Documents Containing Both a Literal Red Line Statement\nand a Nuclear Threat Statement",
    LRLS_NTS_ANALYSIS, bar_color="crimson")

print("\n--- Fig5b (RRLS \u2229 NTS) ---")
make_overlap_only(rrls_nts_monthly, "fig5b_rrls_nts_overlap",
    "Documents Containing Both a (Real) Red Line Statement\nand a Nuclear Threat Statement",
    RRLS_NTS_ANALYSIS, bar_color="darkorange")


# ═══════════════════════════════════════════════════════════════════════════
#  FIG 3 — ACLED
# ═══════════════════════════════════════════════════════════════════════════
ACLED_CANDIDATES = [
    "/mnt/g/My Drive/RuBase/Red lines/Stats/241002_acled_data_updated.parquet",
    "/mnt/g/My Drive/RuBase/Red lines/viz_data/260307/250114_acled_data_updated.parquet",
]
ACLED_FILE = next((f for f in ACLED_CANDIDATES if os.path.exists(f)), None)

if ACLED_FILE:
    print(f"\nLoading ACLED from {ACLED_FILE} ...")
    df_conflicts = pd.read_parquet(ACLED_FILE)
    df_conflicts["event_date"] = pd.to_datetime(df_conflicts["event_date"])
    df_conflicts["month"] = df_conflicts["event_date"].dt.to_period("M")
    acled_raw = (
        df_conflicts.loc[
            df_conflicts["event_type"].eq("Explosions/Remote violence")
            & df_conflicts["actor1"].eq("Military Forces of Ukraine (2019-)")
            & df_conflicts["country"].eq("Russia")
        ].groupby("month", as_index=False).size()
        .rename(columns={"month": "year_month", "size": "Events"})
    )
    acled_raw["year_month"] = pd.to_datetime(acled_raw["year_month"].astype(str) + "-01")

    def make_fig3(start_date, stem):
        agg = prep_rls(start_date)
        agg["date_jitter"] = add_x_jitter(agg["date"])
        totals = agg.groupby("type")["size"].sum().to_dict()
        dt_index = pd.date_range(start=pd.Timestamp(start_date), end=pd.Timestamp(END_DATE), freq="MS")
        acled = (acled_raw.set_index("year_month").reindex(dt_index).fillna(0).astype(int)
                 .reset_index().rename(columns={"index": "year_month"}))

        for dark_mode in (False, True):
            if dark_mode:
                plt.style.use("dark_background"); bg = "none"
                COLORS = {"RRLS": "#ff4444", "NTS": "#ffd700"}; acled_lc = "#00ffff"
                box_fc, box_ec, box_tc = "#1a1a2e", "#4a5a7a", "#d0d8e8"
            else:
                plt.style.use("default"); bg = "white"
                COLORS = {"RRLS": "darkred", "NTS": "goldenrod"}; acled_lc = "blue"
                box_fc, box_ec, box_tc = "#f8f8f8", "#888888", "#222222"

            fig, ax = plt.subplots(figsize=(20, 10))
            fig.patch.set_facecolor(bg); ax.set_facecolor(bg)

            ax.plot(acled["year_month"], acled["Events"], color=acled_lc, linewidth=2,
                    label=f"Monthly Events ({int(acled['Events'].sum()):,} total)")
            prev = None
            for row in acled.to_dict(orient="records"):
                if row["Events"] != prev:
                    ax.annotate(str(row["Events"]),
                                (mdates.date2num(row["year_month"]), row["Events"]),
                                textcoords="offset points", xytext=(0, 5), ha="center",
                                fontsize=FS_NUM)
                prev = row["Events"]

            ax.set_xlabel("Year-Month", fontsize=FS)
            ax.set_ylabel("Number of Events (ACLED)", fontsize=FS)
            ax.tick_params(axis="both", labelsize=FS)
            years_span = (pd.Timestamp(END_DATE) - pd.Timestamp(start_date)).days / 365
            if years_span > 10:
                ax.xaxis.set_major_locator(mdates.YearLocator(2))
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
            elif years_span > 4:
                ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
            else:
                ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
            ax.tick_params(axis="x", labelsize=int(FS * 0.8))
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")

            ax2 = ax.twinx(); ax2.set_facecolor(bg)
            ax2.tick_params(axis="y", labelsize=FS)
            for t in ["RRLS", "NTS"]:
                df = agg[agg["type"] == t]
                ax2.scatter(df["date_jitter"], df["intensity"],
                            color=COLORS[t], alpha=df["norm_alpha"], s=df["norm_size"],
                            zorder=5, label=f"{t} ({totals.get(t, 0):,})")

            for rec in agg.to_dict(orient="records"):
                ax2.annotate(str(rec["size"]), (rec["date_jitter"], rec["intensity"]),
                             alpha=0.8, fontsize=FS_NUM, zorder=10)

            ax2.set_ylabel("Average Intensity of RRLS and NTS", fontsize=FS)
            ax2.set_ylim(0.3, 1.0)

            lines1, labels1 = ax.get_legend_handles_labels()
            lines2, labels2 = ax2.get_legend_handles_labels()
            ax2.legend(lines1 + lines2, labels1 + labels2,
                       loc="upper left", bbox_to_anchor=(1.12, 1.0), frameon=False, fontsize=FS)

            ax.text(0.02, 0.98, f"Total Statements: {int(agg['size'].sum()):,}",
                    transform=ax.transAxes, fontsize=FS, va="top",
                    bbox=dict(facecolor="white" if not dark_mode else "none", alpha=0.8))
            ax.grid(axis="y", linestyle="--", alpha=0.5)

            box_props = dict(boxstyle="round,pad=0.5", facecolor=box_fc, edgecolor=box_ec, alpha=0.92)
            ax2.annotate(BUBBLE_EXPLANATION, xy=(1.12, 0.30), xycoords="axes fraction",
                         fontsize=FS, va="top", ha="left",
                         color=box_tc, bbox=box_props, linespacing=1.4)

            TITLE_FS = int(FS * 1.4)
            fig.suptitle(
                "Monthly Explosions/Remote Violence Events by Military Forces\n"
                "of Ukraine (2019-) in Russia and Russian RRLS and NTS",
                fontsize=TITLE_FS, y=1.14, fontweight="bold")
            fig.text(0.5, 1.04,
                     f"Source: ACLED, 2022-02-24 \u2013 {END_DATE}; Kremlin website, {start_date} \u2013 {END_DATE}",
                     ha="center", fontsize=FS, style="italic")

            fig.subplots_adjust(top=0.88, bottom=0.15, right=0.62)
            save_fig(fig, stem, dark_mode)
            plt.close()

    for start, label in PERIODS:
        print(f"\n--- Fig3 {start} \u2013 {END_DATE} ---")
        make_fig3(start, f"fig3_acled_{label}")
else:
    print("\nSkipping Fig3 \u2014 ACLED file not found")


# ═══════════════════════════════════════════════════════════════════════════
#  FIG 4 — US DoD
# ═══════════════════════════════════════════════════════════════════════════
def convert_to_latest_date(date_str):
    if not isinstance(date_str, str): return None
    if "-" in date_str:
        parts = date_str.split("-")
        latest_day = parts[-1].split()[0]
        date_str = parts[0].split()[0] + " " + latest_day + date_str[-5:]
    date_str = date_str.replace("Sept.", "Sep.")
    for fmt in ("%b. %d, %Y", "%B %d, %Y"):
        try: return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
        except ValueError: continue
    return None

def fmt_thousands(x, _pos): return f"{int(x):,}"

print("\nLoading US DoD ...")
us_dod_raw = pd.read_csv(USDOD_URL)
us_dod_raw = us_dod_raw.loc[us_dod_raw["Actor"].ne("Russia")].copy()
us_dod_raw["date"] = us_dod_raw["Date"].apply(convert_to_latest_date)
us_dod_raw = us_dod_raw.dropna(subset=["date"])
us_dod_raw["date"] = pd.to_datetime(us_dod_raw["date"])
us_dod_raw["year_month"] = us_dod_raw["date"].dt.to_period("M")
us_dod_monthly = us_dod_raw.groupby("year_month", as_index=False)["Value, B"].sum()
us_dod_monthly["date"] = pd.to_datetime(us_dod_monthly["year_month"].astype(str) + "-01")


def make_fig4(start_date, stem):
    agg = prep_rls(start_date)
    agg["date_jitter"] = add_x_jitter(agg["date"])
    totals = agg.groupby("type")["size"].sum().to_dict()
    dt_index = pd.date_range(start=pd.Timestamp(start_date), end=pd.Timestamp(END_DATE), freq="MS")
    us_dod_agg = (us_dod_monthly.set_index("date")["Value, B"].reindex(dt_index).fillna(0).round(3)
                  .reset_index().rename(columns={"index": "date", "Value, B": "size"}))
    us_dod_total = us_dod_agg["size"].sum().round(3)

    for dark_mode in (False, True):
        if dark_mode:
            plt.style.use("dark_background"); bg = "none"
            COLORS = {"RRLS": "#ff4444", "NTS": "#ffd700"}; bar_color = "#00FF9D"
            box_fc, box_ec, box_tc = "#1a1a2e", "#4a5a7a", "#d0d8e8"
        else:
            plt.style.use("default"); bg = "white"
            COLORS = {"RRLS": "#ff4444", "NTS": "#ffd700"}; bar_color = "green"
            box_fc, box_ec, box_tc = "#f8f8f8", "#888888", "#222222"

        fig, ax = plt.subplots(figsize=(20, 10))
        fig.patch.set_facecolor(bg); ax.set_facecolor(bg)

        ax.bar(us_dod_agg["date"], us_dod_agg["size"], color=bar_color, alpha=0.7,
               width=20, label=f"US DoD assistance ({us_dod_total:,} B$)")
        ax.set_xlabel("Year-Month", fontsize=FS)
        ax.set_ylabel("Total US DoD Assistance, B$", fontsize=FS)
        ax.tick_params(axis="both", labelsize=FS)
        ax.yaxis.set_major_formatter(FuncFormatter(fmt_thousands))

        years_span = (pd.Timestamp(END_DATE) - pd.Timestamp(start_date)).days / 365
        if years_span > 10:
            ax.xaxis.set_major_locator(mdates.YearLocator(2))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        elif years_span > 4:
            ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%y-%m"))
        else:
            ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%y-%m"))
        ax.tick_params(axis="x", labelsize=int(FS * 0.8))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")

        ax2 = ax.twinx(); ax2.set_facecolor(bg)
        ax2.tick_params(axis="y", labelsize=FS)
        for t in agg["type"].unique():
            df = agg[agg["type"] == t]
            ax2.scatter(df["date_jitter"], df["intensity"],
                        color=COLORS[t], alpha=df["norm_alpha"], s=df["norm_size"],
                        zorder=5, label=f"{t} ({totals.get(t, 0)})")

        for rec in agg.to_dict(orient="records"):
            ax2.annotate(round(rec["intensity"], 2),
                         (rec["date_jitter"], rec["intensity"]),
                         alpha=1, fontsize=FS_NUM, zorder=10)

        ax2.set_ylabel("Intensity of Statements", fontsize=FS)
        ax2.set_ylim(0.3, 1.0)

        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        custom_lines = [
            Line2D([0], [0], marker="o", color="w", label="Larger = more statements",
                   markerfacecolor="gray", markersize=10, alpha=0.3),
            Line2D([0], [0], marker="o", color="w", label="Darker = higher confidence",
                   markerfacecolor="gray", markersize=8, alpha=1),
        ]
        ax.legend(h1 + h2 + custom_lines,
                  l1 + l2 + [cl.get_label() for cl in custom_lines],
                  loc="upper left", bbox_to_anchor=(1.12, 1.0), frameon=False,
                  title="Legend", fontsize=FS)

        total_stmts = int(agg["size"].sum())
        ax.text(0.02, 0.98,
                f"Total Statements: {total_stmts:,}\nTotal US DoD Support: {us_dod_total:,} B$",
                transform=ax.transAxes, fontsize=FS, va="top",
                bbox=dict(facecolor="white" if not dark_mode else "none", alpha=0.8))
        ax.grid(axis="y", linestyle="--", alpha=0.5)

        box_props = dict(boxstyle="round,pad=0.5", facecolor=box_fc, edgecolor=box_ec, alpha=0.92)
        ax.annotate(BUBBLE_EXPLANATION, xy=(1.12, 0.30), xycoords="axes fraction",
                    fontsize=FS, va="top", ha="left",
                    color=box_tc, bbox=box_props, linespacing=1.4)

        TITLE_FS = int(FS * 1.6)
        fig.suptitle("US arms deliveries and Russian RRLS and NTS",
                     fontsize=TITLE_FS, y=1.14, fontweight="bold")
        fig.text(0.5, 1.04, f"Source: Kremlin website, US DoD ({start_date} \u2013 {END_DATE})",
                 ha="center", fontsize=FS, style="italic")

        fig.subplots_adjust(top=0.88, bottom=0.15, right=0.62)
        save_fig(fig, stem, dark_mode)
        plt.close()

for start, label in PERIODS:
    print(f"\n--- Fig4 {start} \u2013 {END_DATE} ---")
    make_fig4(start, f"fig4_usdod_{label}")


# ═══════════════════════════════════════════════════════════════════════════
#  FIGS 6 & 7 — Synoptic
# ═══════════════════════════════════════════════════════════════════════════
try:
    import seaborn as sns
except ImportError:
    print("Skipping Fig6/7 \u2014 seaborn not installed"); sys.exit(0)

LAST_UPDATED = "2025-01-13"

RRLS_LIKERT = {
    "Line Present":     {"Clearly yes": 1.0, "More yes than no": 0.75, "Hard to tell": 0.5, "More no than yes": 0.25, "Clearly no": 0.0},
    "Threat Present":   {"Clearly yes": 1.0, "More yes than no": 0.75, "Hard to tell": 0.5, "More no than yes": 0.25, "Clearly no": 0.0},
    "Line Intensity":   {"Very High": 1.0, "High": 0.75, "Moderate": 0.5, "Low": 0.25, "Very Low": 0.0},
    "Threat Intensity": {"Very High": 1.0, "High": 0.75, "Moderate": 0.5, "Low": 0.25, "Very Low": 0.0},
}
RRLS_PRIMARY = ["Threat Confidence", "Threat Explicitness", "Threat Intensity", "Threat Present",
                "Line Confidence", "Line Explicitness", "Line Present"]
RRLS_CATEGORICAL = ["audience", "durability", "geopolitical_area_of_concern", "immediacy",
                    "level_of_escalation", "nature_of_threat", "reciprocity", "rhetorical_device",
                    "specificity", "target_normalized", "temporal_context", "theme",
                    "underlying_values_or_interests", "unilateral_vs_multilateral"]

NTS_LIKERT = {
    "Threat Present":   {"Clearly yes": 1.0, "More yes than no": 0.75, "Hard to tell": 0.5, "More no than yes": 0.25, "Clearly no": 0.0},
    "Threat Intensity": {"Very High": 1.0, "High": 0.75, "Moderate": 0.5, "Low": 0.25, "Very Low": 0.0},
}
NTS_PRIMARY = ["Threat Confidence", "Threat Intensity", "Threat Present"]
NTS_CATEGORICAL = ["threat_type", "capability", "delivery_system", "target", "conditionality",
                   "purpose", "tone", "context", "geographical_reach", "specificity",
                   "audience", "consequences", "timeline", "rhetorical_device", "arms_control_and_testing"]


def custom_var(data, variables):
    results = []
    for period, group in data.groupby("year_month"):
        row = {"year_month": period}
        for col in variables:
            vc = group[col].value_counts(normalize=True)
            row[col] = max(0.0, 1 - (vc ** 2).sum())
            if col in ("Line Present", "Threat Present"):
                row[f"{col}_Yes"] = group[col].notnull().mean()
        row["context_label"] = group["context_label"].mode()[0] if "context_label" in group else ""
        results.append(row)
    df = pd.DataFrame(results)
    df["date"] = pd.to_datetime(df["year_month"], format="%m/%y")
    return df.sort_values("date").drop(columns="date").reset_index(drop=True)


_SMALL_WORDS = {"a", "an", "and", "as", "at", "but", "by", "for", "in", "nor",
                "of", "on", "or", "so", "the", "to", "up", "vs", "yet"}

def prettify_name(s):
    """Convert 'target_normalized' → 'Target Normalized', 'level_of_escalation' → 'Level of Escalation'."""
    words = s.replace("_", " ").split()
    result = [words[0].capitalize()] + [
        w if w.lower() in _SMALL_WORDS else w.capitalize() for w in words[1:]
    ]
    return " ".join(result)


def create_synoptic(data, primary_vars, categorical_vars, title, total_label, stem, start_date=None):
    # Prettify column names and sort ALL alphabetically
    raw_vars = primary_vars + categorical_vars
    name_map = {v: prettify_name(v) for v in raw_vars}
    data = data.rename(columns=name_map)
    all_vars = sorted([name_map[v] for v in raw_vars], reverse=True)  # reversed so A on top, Z on bottom
    exclude = {"year_month", "context_label", "Line Present_Yes", "Threat Present_Yes"}
    aggregated = custom_var(data, all_vars)

    if start_date is not None:
        first_data_date = pd.to_datetime(aggregated["year_month"].iloc[0], format="%m/%y")
        gap_months = (first_data_date.year - pd.Timestamp(start_date).year) * 12 + \
                     (first_data_date.month - pd.Timestamp(start_date).month)
        full_months = pd.date_range(start=start_date, end=END_DATE, freq="MS")
        full_ym = full_months.strftime("%m/%y").tolist()
        existing_ym = set(aggregated["year_month"].tolist())
        missing_ym = [m for m in full_ym if m not in existing_ym] if gap_months <= 36 else []
        if missing_ym:
            existing_cols = [c for c in aggregated.columns if c != "year_month"]
            zero_cols = {c: (0.0 if aggregated[c].dtype != object else "") for c in existing_cols}
            padding = pd.DataFrame([{"year_month": m, **zero_cols} for m in missing_ym])
            aggregated = pd.concat([aggregated, padding], ignore_index=True)
            aggregated["_date"] = pd.to_datetime(aggregated["year_month"], format="%m/%y")
            aggregated = aggregated.sort_values("_date").drop(columns="_date").reset_index(drop=True)

    mean_var_per_period = aggregated.drop(columns=[c for c in exclude if c in aggregated.columns]).mean(axis=1).reset_index()
    mean_var_per_period.columns = ["idx", "mean_variance_per_period"]
    mean_var_per_period["year_month"] = aggregated["year_month"]

    mean_var_per_var = aggregated.drop(columns=[c for c in exclude if c in aggregated.columns]).mean(axis=0).reset_index()
    mean_var_per_var.columns = ["variable", "mean_variance"]

    stoplight = mcolors.LinearSegmentedColormap.from_list("stoplight", ["#388E3C", "#FFA000", "#D32F2F"])
    colors = sns.color_palette("tab20", n_colors=len(all_vars))
    months = aggregated["year_month"].unique().tolist()

    avg_var = float(mean_var_per_var["mean_variance"].mean())
    std_var = float(mean_var_per_var["mean_variance"].std())
    hi = mean_var_per_var.loc[mean_var_per_var["mean_variance"].idxmax()]
    lo = mean_var_per_var.loc[mean_var_per_var["mean_variance"].idxmin()]

    for dark_mode in (False, True):
        if dark_mode:
            plt.style.use("dark_background"); bg = "none"
            box_fc, box_ec, box_tc = "#1a1a2e", "#4a5a7a", "#d0d8e8"
        else:
            plt.style.use("default"); bg = "white"
            box_fc, box_ec, box_tc = "#f8f8f8", "#888888", "#222222"

        fig = plt.figure(figsize=(24, 12))
        gs = fig.add_gridspec(2, 21, height_ratios=[1.5, 10], width_ratios=[*([1] * 20), 2],
                              hspace=0.08, wspace=0.08)
        ax_main = fig.add_subplot(gs[1, :-1])
        ax_col  = fig.add_subplot(gs[1, -1])
        ax_row  = fig.add_subplot(gs[0, :-1])
        fig.patch.set_facecolor(bg)
        for a in (ax_main, ax_col, ax_row): a.set_facecolor(bg)

        ax_col.set_xlabel("Intraclass\nvar.", fontsize=int(FS * 0.7))
        ax_row.set_ylabel("Temporal\nvar.", fontsize=FS)
        plt.setp(ax_col.get_yticklabels(), visible=False)
        plt.setp(ax_row.get_xticklabels(), visible=False)

        for var_idx, var in enumerate(all_vars):
            for month_idx, month in enumerate(months):
                row_vals = aggregated.loc[aggregated["year_month"].eq(month), var].values
                value = row_vals[0] if len(row_vals) > 0 else 0.0
                alpha = 0.1 + 0.9 * float(value)
                ax_main.add_patch(mpatches.Rectangle(
                    xy=(month_idx, var_idx), width=1, height=1,
                    color=colors[var_idx], alpha=alpha))

        ax_main.set_xlim(0, len(months)); ax_main.set_ylim(0, len(all_vars))
        ax_main.set_xticks([x + 0.5 for x in range(len(months))])
        ax_main.set_xticklabels(months, rotation=45, ha="right", fontsize=int(FS * 0.6))
        ax_main.set_yticks([y + 0.5 for y in range(len(all_vars))])
        ax_main.set_yticklabels(all_vars, fontsize=FS)

        _temp_vals = []
        for month_idx, month in enumerate(months):
            val_rows = mean_var_per_period.loc[mean_var_per_period["year_month"].eq(month), "mean_variance_per_period"].values
            val = float(val_rows[0]) if len(val_rows) > 0 else 0.0
            _temp_vals.append((month_idx, val))
            ax_row.add_patch(mpatches.Rectangle(xy=(month_idx, 0), width=1, height=val,
                             color=stoplight(val), alpha=0.6))
        # All labels at fixed y above tallest bar, right-aligned, 45°, 85% font
        _max_bar = max(v for _, v in _temp_vals) if _temp_vals else 0.5
        _label_y = _max_bar + 0.05
        for month_idx, val in _temp_vals:
            ax_row.text(month_idx + 0.95, _label_y, f"{val:.2f}",
                        ha="right", va="bottom", fontsize=int(FS * 0.6), rotation=45)

        ax_row.set_xlim(ax_main.get_xlim()); ax_row.set_ylim(0, _label_y + 0.9)
        ax_row.set_yticks([0, 0.5, 1])
        ax_row.spines["top"].set_visible(False); ax_row.spines["right"].set_visible(False)

        for var_idx, var in enumerate(all_vars):
            vals = mean_var_per_var.loc[mean_var_per_var["variable"].eq(var), "mean_variance"].values
            val = float(vals[0]) if len(vals) > 0 else 0.0
            ax_col.add_patch(mpatches.Rectangle(xy=(0, var_idx), width=val, height=1,
                             color=stoplight(val), alpha=0.6))
            # Right-aligned so bars stay visible
            ax_col.text(0.98, var_idx + 0.5, f"{val:.2f}",
                        va="center", ha="right", fontsize=FS, rotation=0)

        ax_col.set_ylim(ax_main.get_ylim()); ax_col.set_xlim(0, 1)
        ax_col.set_xticks([0, 0.5, 1])
        ax_col.spines["top"].set_visible(False); ax_col.spines["right"].set_visible(False)

        TITLE_FS = int(FS * 1.4)
        fig.suptitle(title, fontsize=TITLE_FS, y=1.01, fontweight="bold")

        stats_text = (
            f"{total_label}\n"
            f"Avg variance: {avg_var:.4f} (std: {std_var:.4f})\n"
            f"Highest: {hi['variable']} ({hi['mean_variance']:.4f})\n"
            f"Lowest: {lo['variable']} ({lo['mean_variance']:.4f})"
        )

        # Textboxes on the RIGHT of the plot area
        box_props = dict(boxstyle="round,pad=0.5", facecolor=box_fc, edgecolor=box_ec, alpha=0.92)
        ax_main.annotate(SYNOPTIC_EXPLANATION, xy=(1.12, 0.98), xycoords="axes fraction",
                         fontsize=FS, va="top", ha="left",
                         linespacing=1.3, bbox=box_props, color=box_tc)
        ax_main.annotate(stats_text, xy=(1.12, 0.35), xycoords="axes fraction",
                         fontsize=FS, va="top", ha="left",
                         linespacing=1.3, bbox=box_props, color=box_tc)
        fig.text(0.5, 0.02, f"Source: Kremlin website, 2013-06-11 \u2013 {LAST_UPDATED}",
                 ha="center", va="center", fontsize=FS)

        fig.subplots_adjust(top=0.93, bottom=0.10, left=0.14, right=0.68)
        save_fig(fig, stem, dark_mode)
        plt.close()


print("\nLoading RRLS for synoptic ...")
rrls_raw = pd.read_csv(RRLS_URL, low_memory=False)
rrls_raw = rrls_raw.rename(columns={"line": "Line Explicitness", "threat": "Threat Explicitness"})
rrls_raw["date_published"] = pd.to_datetime(rrls_raw["date_published"], dayfirst=True)
rrls_raw["year_month"] = rrls_raw["date_published"].dt.strftime("%m/%y")
for col, mapping in RRLS_LIKERT.items():
    if col in rrls_raw.columns: rrls_raw[col] = rrls_raw[col].map(mapping)
rrls_raw.loc[rrls_raw["Overall Confidence"] < 7, ["Line Present", "Threat Present"]] = np.nan
if "context_label" not in rrls_raw.columns: rrls_raw["context_label"] = "n/a"

print("Loading NTS for synoptic ...")
nts_raw = pd.read_csv(NTS_URL, low_memory=False)
nts_raw = nts_raw.loc[nts_raw["statement_type"].eq("Nuclear Threat Statement")].reset_index(drop=True)
nts_raw = nts_raw.rename(columns={"line": "Line Explicitness", "threat": "Threat Explicitness",
                                   "Target": "target_normalized"})
nts_raw["date_published"] = pd.to_datetime(nts_raw["date_published"], dayfirst=True)
nts_raw["year_month"] = nts_raw["date_published"].dt.strftime("%m/%y")
for col, mapping in NTS_LIKERT.items():
    if col in nts_raw.columns: nts_raw[col] = nts_raw[col].map(mapping)
nts_raw.loc[nts_raw["Overall Confidence"] < 7, ["Threat Present"]] = np.nan
if "arms_control_and_testing" in nts_raw.columns:
    nts_raw["arms_control_and_testing"] = nts_raw["arms_control_and_testing"].fillna("")
if "context_label" not in nts_raw.columns: nts_raw["context_label"] = "n/a"

for start_date, period_label in PERIODS:
    print(f"\n=== Synoptic {start_date} \u2013 {END_DATE} ===")
    rrls_f = rrls_raw[(rrls_raw["date_published"] >= start_date) & (rrls_raw["date_published"] <= END_DATE)].copy()
    if len(rrls_f) > 0:
        create_synoptic(rrls_f, RRLS_PRIMARY, RRLS_CATEGORICAL,
                        "Synoptic View of RRLS Variables Over Time\n(Variance Based on Proportion of Categorical Values)",
                        f"Total RRLS: {len(rrls_f)}", f"fig6_rrls_synoptic_{period_label}", start_date)
    nts_f = nts_raw[(nts_raw["date_published"] >= start_date) & (nts_raw["date_published"] <= END_DATE)].copy()
    if len(nts_f) > 0:
        create_synoptic(nts_f, NTS_PRIMARY, NTS_CATEGORICAL,
                        "Synoptic View of NTS Variables Over Time\n(Variance Based on Proportion of Categorical Values)",
                        f"Total NTS: {len(nts_f)}", f"fig7_nts_synoptic_{period_label}", start_date)

print("\nAll figures generated in:", OUT)
