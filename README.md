# Red Lines Paper Visualizations

Publication-quality figures for the paper on **Russian Red Line Statements (RRLS)** and **Nuclear Threat Statements (NTS)** by Putin, covering 2000–2025.

## Data Sources

| Source | Description | Access |
|--------|-------------|--------|
| **RRLS** | 329 Real Red Line Statements (LLM-coded from Kremlin transcripts) | [Google Sheet](https://docs.google.com/spreadsheets/d/1jOJm15rvHU7g1OonqanndV9E0y3AnIzsHAwWQ2tJDNE/) |
| **NTS** | 58 Nuclear Threat Statements (LLM-coded from Kremlin transcripts) | [Google Sheet](https://docs.google.com/spreadsheets/d/1RsneFVKGiIGxAx9NjXBad25XS2zJQ6t_1S4RNsaKRiY/) |
| **LRLS** | 16 Literal Red Line Statements (Putin uses «красная линия/черта») | Local CSV (`241014_LRLS_classified.csv`) |
| **ACLED** | Armed Conflict Location & Event Data (explosions/remote violence by Ukrainian forces in Russia) | [ACLED](https://acleddata.com/) |
| **US DoD** | US Department of Defense security assistance to Ukraine | [Google Sheet](https://docs.google.com/spreadsheets/d/1u02D19AiPbGKsV7c8AF-yU7lG9o5NQu_IHFZxAczstI/) |

## Figures

### Fig 2 — RRLS & NTS Timeline (Bubble Chart)

**Files:** `fig2_timeline_{2000,2020,2022}_{light,dark}_{300dpi.png,.svg}`

Scatter plot of RRLS and NTS statements over time. Each bubble represents one month's statements for a given type (RRLS or NTS):

- **X-axis**: Date (month)
- **Y-axis**: Average Threat Intensity (0.2 = Very Low → 1.0 = Very High)
- **Bubble size**: Number of statements that month
- **Bubble opacity**: Average annotation confidence (faint = low, solid = high)
- **Vertical dashed lines**: Key geopolitical events (Invasion, Mobilization, Western tanks, ICC warrant, Kursk incursion, US election)
- **Color**: Dark red = RRLS, Gold = NTS

Three time windows: full (2000–2025), recent (2020–2025), war-only (2022–2025).

### Fig 3 — ACLED Conflict Events vs. RRLS/NTS

**Files:** `fig3_acled_{2000,2020,2022}_{light,dark}_{300dpi.png,.svg}`

Dual-axis chart comparing monthly counts of **explosions and remote violence events by Ukrainian military forces (2019–) inside Russia** (ACLED data, left axis, blue line) with the RRLS/NTS bubble overlay (right axis). Shows whether escalation in cross-border attacks correlates with red-line/nuclear rhetoric.

- **Left Y-axis**: Number of ACLED conflict events per month
- **Right Y-axis**: Average intensity of RRLS and NTS statements
- **Textbox**: "How to read" guide for the bubble markers

### Fig 4 — US DoD Assistance vs. RRLS/NTS

**Files:** `fig4_usdod_{2000,2020,2022}_{light,dark}_{300dpi.png,.svg}`

Dual-axis chart comparing cumulative **US Department of Defense security assistance commitments** to Ukraine (left axis, blue area) with RRLS/NTS bubble overlay (right axis). Explores whether aid announcements trigger escalatory rhetoric.

- **Left Y-axis**: Total US DoD assistance (billion USD)
- **Right Y-axis**: Intensity of RRLS and NTS statements
- **Dotted lines**: Linear trendlines for each statement type

### Fig 5a — LRLS ∩ NTS Overlap

**Files:** `fig5a_lrls_nts_overlap_{light,dark}_{300dpi.png,.svg}`

Bar chart showing documents that contain **both** a Literal Red Line Statement and a Nuclear Threat Statement, by month. Only **2 of 16** LRLS documents overlap with NTS:

- **2022-02-24** (invasion day): LRLS «красная черта, о которой неоднократно говорили» + NTS «[Украина] претендует на обладание ядерным оружием. Мы не позволим этого сделать» (Nuclear Deterrence). Line: High, Threat: Very High.
- **2023-10-05**: LRLS «это «красная черта»» + NTS «никакому человеку в здравом уме не придёт в голову применить ядерное оружие в отношении России» (Nuclear Deterrence). Line: High, Threat: Moderate.

Both target USA/allies, both Firm tone.

### Fig 5b — RRLS ∩ NTS Overlap

**Files:** `fig5b_rrls_nts_overlap_{light,dark}_{300dpi.png,.svg}`

Bar chart showing documents that contain **both** a (Real) Red Line Statement and a Nuclear Threat Statement, by month. **19 of 110** RRLS documents overlap with NTS:

- Pre-invasion: 5 documents | Post-invasion: 14 documents
- Peaks: Feb 2022 (3), Sep 2022 (3), Nov 2024 (4)
- 72% Military theme (RRLS side), 77% Deterrence purpose (NTS side)
- 57% Implicit threats, 27% Veiled threats, 40% Aggressive tone
- Average intensities: Line 0.71, RRLS Threat 0.67, NTS Threat 0.71

### Fig 6 — RRLS Synoptic Heatmap

**Files:** `fig6_rrls_synoptic_{2000,2020,2022}_{light,dark}_{300dpi.png,.svg}`

Synoptic view of **all 22 RRLS annotation variables** over time. Each cell represents one variable × one month, colored by the dominant categorical value for that period.

- **Rows** (Y-axis): Annotation variables, alphabetically sorted (Audience → Unilateral vs Multilateral)
- **Columns** (X-axis): Year-month periods
- **Cell opacity**: Variance of categorical proportions (darker = more diverse/contested values that month)
- **Top bar**: Mean temporal variance per month across all variables (45° labels)
- **Right bar**: Mean categorical variance per variable across all months
- **Variance formula**: 1 − Σ(proportion²) — higher means more evenly distributed categories

Key findings (2022 window): 161 total RRLS. Highest variance: Threat Confidence (0.2257). Lowest: Rhetorical Device (0.0455). Average: 0.1657.

### Fig 7 — NTS Synoptic Heatmap

**Files:** `fig7_nts_synoptic_{2000,2020,2022}_{light,dark}_{300dpi.png,.svg}`

Same synoptic format as Fig 6, but for **all 20 NTS annotation variables**. 41 total NTS statements.

- Highest variance: Consequences (0.1156)
- Lowest: Audience (0.0153)
- Average: 0.0693

## Output Structure

```
output/
├── light/          # Light theme (white background)
│   ├── *.png       # 300 DPI raster (for print/slides)
│   └── *.svg       # Vector (for LaTeX/infinite scaling)
└── dark/           # Dark theme (dark background)
    ├── *.png
    └── *.svg
```

Each figure is rendered in **both** light and dark themes, in **both** PNG (300 DPI) and SVG formats.

## Design Decisions

### Font Sizing
- **Scale factor**: 2× (all fonts doubled for print readability)
- **Base font size (FS)**: 20pt — used for axis labels, tick labels, legend text, textbox text
- **Title font size**: 28pt (1.4× FS)
- **In-chart annotations** (bubble counts, bar counts): 12pt (0.6× FS)
- **Temporal variance labels**: 12pt (0.6× FS), rotated 45°
- **Vertical event labels**: 12pt, all top-aligned at y=0.97

### Layout
- Textboxes positioned outside the chart area — never overlapping data
- Dual-axis charts (Fig 3, 4): textbox at x=1.12 to clear rotated right y-axis label
- Single-axis charts (Fig 2, 5): textbox aligned with legend left edge
- `fig.subplots_adjust()` used instead of `tight_layout()` for precise control

### Title Casing
- Variable names converted via `prettify_name()`: underscores → spaces, Title Case with small-word exceptions (a, an, and, as, at, but, by, for, in, nor, of, on, or, so, the, to, up, vs, yet)

### Synoptic Tables
- Categories sorted alphabetically (A at top, Z at bottom)
- Categorical variance values right-aligned
- Temporal variance at 45° above tallest bar
- Stoplight coloring: green (low variance) → red (high variance)

### Tick Intervals (adaptive)
- &gt;10 years span: `YearLocator(2)`
- &gt;6 years: `MonthLocator(interval=6)`
- &gt;4 years: `MonthLocator(interval=3)`
- ≤4 years: `MonthLocator(interval=2)`

## Regenerating the Figures

### Prerequisites

```bash
pip install matplotlib pandas numpy seaborn
```

### Running

```bash
# From the repo root
python generate_all_v7.py
```

The script:
1. Fetches RRLS, NTS, and US DoD data live from Google Sheets (public, no auth needed)
2. Fetches ACLED data via authenticated API (requires ACLED credentials — see below)
3. Reads LRLS from a local CSV (`241014_LRLS_classified.csv`, not included in this repo)
4. Outputs all figures to `/tmp/fig_output_v7/`

### ACLED API Access

The ACLED query in Fig 3 requires API credentials. Set them as environment variables or modify the script:
- Email: your ACLED-registered email
- API key: your ACLED API key

### Note on Data Freshness

The Google Sheets are the canonical data source and may be updated as the annotation campaign continues. The visualizations in `output/` reflect the data as of **2026-03-08** (END_DATE = 2025-01-13).

## Citation

If you use these visualizations or the underlying datasets, please cite the forthcoming paper:

> Spiegeleire, S. de et al. (2026). *Putin's Red Lines: Literal and Real Red Line Statements and Nuclear Threat Rhetoric, 2000–2025*. [Working paper].

## License

The visualization code is released under MIT. The underlying datasets (RRLS, NTS, LRLS) are subject to their own terms — see the respective Google Sheets for details.
