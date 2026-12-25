"""
Plotly theme, registered once and applied to every figure via
template="report".

TWO PAGE THEMES, ONE SET OF FIGURES. The report has a light and a dark theme,
but a Plotly figure carries fixed colors. The two mark colors below are
therefore picked to stay readable on both backgrounds (3:1 at least), and
everything else (labels, axis text, grid) takes its color from the CSS
variables of report_template.html, which override the values set here.

FONT. Inter only, embedded in the page as base64 (see prepare_fonts.py); this
module declares its name, with a system fallback in case the CSS doesn't load.
"""

import plotly.graph_objects as go
import plotly.io as pio

ACCENT = "#8B5CF6"    # violet, the accent of this project: single series
SECOND = "#838B9A"    # second series of a pair: neutral, never a second hue

# Light-theme values, overridden by the page CSS in both themes.
INK = "#0B0C0F"
MUTED = "#555C69"
LINE = "#DDE1E8"

FONT = "Inter, system-ui, sans-serif"

_template = go.layout.Template()

_template.layout = go.Layout(
    # Transparent: the page background shows through, in both themes.
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family=FONT, color=MUTED, size=13),
    # NO TITLE IN THE FIGURE. Measured 2026-08-31: Plotly sizes its title box
    # on the height of capital letters, and accents that rise above it get
    # clipped -- "CATEGORIE" displayed without its accent even though the DOM
    # did contain É and the embedded font has the glyph (verified by
    # isolating HTML and SVG side by side). Titles now live in the HTML,
    # where nothing clips them.
    title=dict(text=None),
    colorway=[ACCENT, SECOND],
    xaxis=dict(
        showgrid=False,
        showline=True,
        linecolor=LINE,
        tickfont=dict(family=FONT, color=MUTED, size=13),
        ticks="",
        automargin=True,
    ),
    yaxis=dict(
        showgrid=True,
        gridcolor=LINE,
        gridwidth=1,
        showline=False,
        tickfont=dict(family=FONT, color=MUTED, size=13),
        ticks="",
        automargin=True,
    ),
    margin=dict(l=20, r=24, t=16, b=40, autoexpand=True),
    legend=dict(
        orientation="h",
        yanchor="bottom", y=1.02,
        xanchor="left", x=0,
        font=dict(family=FONT, color=MUTED, size=13),
        bgcolor="rgba(0,0,0,0)",
    ),
    hoverlabel=dict(
        # Dark in both themes, like the tooltips of the other project pages.
        bgcolor="#15171C",
        bordercolor="#15171C",
        font=dict(family=FONT, color="#F2F3F5", size=13),
    ),
    autosize=True,
)

pio.templates["report"] = _template

_LABEL_FONT = dict(family=FONT, size=13, color=INK)


def horizontal_bar_chart(rows, cat_col, val_col, title, suffix="",
                         color=ACCENT, height=None, note=None,
                         labels=None):
    """Horizontal bars: the default format as soon as labels get long.

    Vertical bars forced labels to tilt at 45 degrees; on the seventeen domain
    clusters, they overlapped and overflowed the card. Horizontally, a label
    reads without rotation regardless of its length, and descending order
    becomes a natural top-to-bottom read.

    Plotly draws the first category at the bottom: we therefore sort
    ascending so the largest value ends up on top.
    """
    data = sorted(rows, key=lambda l: l[val_col])
    cats = [l[cat_col] for l in data]
    vals = [l[val_col] for l in data]

    if labels:
        texts = [labels[l[cat_col]] for l in data]
    else:
        texts = [f"{v:,.0f}{suffix}" for v in vals]

    fig = go.Figure(go.Bar(
        x=vals, y=cats,
        orientation="h",
        text=texts,
        textposition="outside",
        textfont=_LABEL_FONT,
        marker_color=color,
        cliponaxis=False,  # otherwise the longest bar's label gets clipped
        # Reuses `text` (already formatted with the suffix) rather than
        # reformatting %{x}: a single source of truth for the displayed
        # value, on the bar and in the tooltip. <extra></extra> removes the
        # "trace 0" box Plotly adds next to the tooltip by default.
        hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>",
    ))
    fig.update_layout(
        template="report",
        meta=dict(title=title, note=note),
        height=height or max(200, 38 * len(cats) + 40),
        bargap=0.45,
        xaxis=dict(showgrid=False, showline=False,
                   showticklabels=False, zeroline=False),
        yaxis=dict(showgrid=False, showline=False, ticksuffix="  ",
                   tickfont=dict(family=FONT, color=MUTED, size=13)),
        # Margins computed from label length rather than fixed, on both left
        # and right. The right one already existed (value labels sticking
        # out past the bars); the left one was missing, and a category name
        # like "Databricks" (10 characters) got truncated by a fixed 20px
        # margin calibrated for short acronyms (measured 2026-09-04, see
        # session report). Inter is proportional: 7 px per character is
        # a safe average at this size, not an exact width.
        margin=dict(l=24 + 7 * max(len(str(c)) for c in cats),
                    r=30 + 7 * max(len(t) for t in texts),
                    t=16, b=16, autoexpand=True),
    )
    return fig


def column_chart(rows, cat_col, val_col, title, y_title="", suffix="",
                 color=ACCENT, height=340, note=None, labels=None):
    """Vertical columns: reserved for a small number of short categories.

    A single hue, direct labels above the bars rather than a legend.
    """
    # One word per line: on a phone, a longer label would be tilted.
    cats = [l[cat_col].replace(" ", "<br>") for l in rows]
    vals = [l[val_col] for l in rows]

    fig = go.Figure(go.Bar(
        x=cats, y=vals,
        constraintext="none",  # a label wider than its bar keeps its size
        text=([labels[l[cat_col]] for l in rows] if labels
              else [f"{v:,.0f}{suffix}" for v in vals]),
        textposition="outside",
        textfont=_LABEL_FONT,
        marker_color=color,
        cliponaxis=False,
        hovertemplate="<b>%{x}</b><br>%{text}<extra></extra>",
    ))
    fig.update_layout(template="report", meta=dict(title=title, note=note),
                      yaxis_title=y_title, height=height, bargap=0.6)
    return fig


def grouped_bar_chart(rows, cat_col, series, title, height=340):
    """Two compared series: the accent, and a neutral gray.

    `series`: list of (column, label). Capped at two -- beyond that,
    group the tail rather than adding a hue.
    """
    assert len(series) <= 2, "Two series maximum"
    cats = [l[cat_col] for l in rows]
    fig = go.Figure()
    for (col, label), color in zip(series, [ACCENT, SECOND]):
        vals = [l[col] for l in rows]
        fig.add_trace(go.Bar(
            x=cats, y=vals, name=label,
            # No label on the bars: the series gains two of them every week,
            # and the values stay in the tooltip and on the axis.
            marker_color=color, cliponaxis=False,
            hovertemplate=f"<b>%{{x}}</b><br>{label}: %{{y}}<extra></extra>",
        ))
    fig.update_layout(template="report", meta=dict(title=title, note=None),
                      barmode="group", height=height, bargap=0.3)
    return fig


def line_chart(rows, x_col, y_col, title, suffix="", color=ACCENT, height=340):
    """Trend: straight segments, no smoothing.

    Smoothing would invent values between two measurements. On four points,
    that would be particularly dishonest.
    """
    xs = [l[x_col] for l in rows]
    ys = [l[y_col] for l in rows]
    # The first, the highest and the last point are named; the others are in
    # the tooltip, otherwise the labels overlap as weeks go by.
    peak = max((v for v in ys if v is not None), default=None)
    named = {0, len(ys) - 1} | ({ys.index(peak)} if peak is not None else set())

    fig = go.Figure(go.Scatter(
        x=xs, y=ys,
        mode="lines+markers+text",
        line=dict(color=color, width=2, shape="linear"),
        marker=dict(size=8, color=color),
        text=[f"{v}{suffix}" if i in named else "" for i, v in enumerate(ys)],
        # The last label goes under its point, clear of the line coming down.
        textposition=["top center"] * (len(ys) - 1) + ["bottom center"],
        textfont=_LABEL_FONT,
        cliponaxis=False,
        hovertemplate=f"<b>%{{x}}</b><br>%{{y}}{suffix}<extra></extra>",
    ))
    fig.update_layout(template="report", meta=dict(title=title, note=None), height=height)
    return fig


def empty_figure(message: str) -> go.Figure:
    """"Section unavailable" state rather than a broken chart or an exception.

    Used when the source query depends on stg_extraction__skills and
    CI_WITHOUT_EXTRACTION=true returned 0 rows (schema present, data
    absent). Documents the absence instead of hiding it, consistent with the
    project principle: never a silent correction.
    """
    fig = go.Figure()
    fig.update_layout(
        template="report",
        meta=dict(title="", note=None),
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        height=200,
        annotations=[dict(
            text=message, xref="paper", yref="paper", x=0.5, y=0.5,
            showarrow=False,
            font=dict(family=FONT, color=MUTED, size=13),
        )],
    )
    return fig
