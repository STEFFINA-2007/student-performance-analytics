"""Matplotlib charts. Each function takes data and returns a new Figure."""
import numpy as np
from matplotlib.figure import Figure

NAVY, BLUE, PURPLE, LAVENDER, GREY = "#14213d", "#4361ee", "#7b5cd6", "#b8b5f0", "#64748b"
GRADE_COLORS = {"A": "#14213d", "B": "#2f46a8", "C": "#4361ee", "D": "#7b5cd6",
                "E": "#b8b5f0", "F": "#d1495b"}


def _figure(width=7.0, height=4.2):
    fig = Figure(figsize=(width, height), dpi=130, facecolor="white", layout="constrained")
    ax = fig.add_subplot()
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#cbd5e1")
    ax.tick_params(colors=GREY, labelsize=9)
    ax.set_axisbelow(True)
    return fig, ax


def _labels(ax, xlabel, ylabel):
    ax.set_xlabel(xlabel, color=NAVY, fontsize=10)
    ax.set_ylabel(ylabel, color=NAVY, fontsize=10)


def _wrap(names):
    return [name.replace(" ", "\n") for name in names]


def subject_average_chart(subjects):
    fig, ax = _figure()
    bars = ax.bar(_wrap(subjects["Subject"]), subjects["Average"], color=BLUE, width=0.6)
    ax.bar_label(bars, fmt="%.1f", padding=2, color=NAVY, fontsize=9)
    ax.set_ylim(0, 108)
    ax.grid(axis="y", color="#e2e8f0")
    _labels(ax, "Subject", "Average marks")
    return fig


def grade_pie_chart(distribution):
    fig, ax = _figure()
    present = distribution[distribution > 0]
    wedges, _, percents = ax.pie(
        present.to_numpy(), colors=[GRADE_COLORS[g] for g in present.index],
        autopct=lambda p: f"{p:.0f}%" if p >= 4 else "", pctdistance=0.72, startangle=90,
        counterclock=False, wedgeprops={"edgecolor": "white", "linewidth": 2})
    for wedge, text in zip(wedges, percents):
        r, g, b, _alpha = wedge.get_facecolor()
        text.set_color(NAVY if 0.299 * r + 0.587 * g + 0.114 * b > 0.6 else "white")
        text.set_fontsize(9)
    ax.legend(wedges, [f"Grade {g} ({n})" for g, n in present.items()],
              loc="center left", bbox_to_anchor=(0.98, 0.5), frameon=False, fontsize=9)
    ax.set_aspect("equal")
    return fig


def score_histogram(averages):
    fig, ax = _figure()
    values = averages.dropna().to_numpy()
    counts, edges = np.histogram(values, bins=np.arange(0, 101, 5))
    ax.bar(edges[:-1], counts, width=np.diff(edges), align="edge", color=PURPLE, edgecolor="white")
    mean, median = np.mean(values), np.median(values)
    ax.axvline(mean, color=NAVY, linewidth=2, label=f"Mean {mean:.1f}")
    ax.axvline(median, color=NAVY, linewidth=2, linestyle="--", label=f"Median {median:.1f}")
    ax.set_xlim(max(0, np.floor(values.min() / 10) * 10 - 5), 100)
    ax.legend(frameon=False, fontsize=9)
    ax.grid(axis="y", color="#e2e8f0")
    _labels(ax, "Student average", "Number of students")
    return fig


def top_students_chart(top):
    fig, ax = _figure(7.0, 4.2)
    labels = [f"{name} ({sid})" for name, sid in zip(top["Student Name"], top["Student ID"])]
    positions = np.arange(len(top))
    bars = ax.barh(positions, top["Average"], color=NAVY, height=0.65)
    # Names are user data: stop '$' being read as maths notation.
    ax.set_yticks(positions, [label.replace("$", r"\$") for label in labels])
    ax.invert_yaxis()
    ax.bar_label(bars, fmt="%.1f", padding=3, color=NAVY, fontsize=9)
    ax.set_xlim(0, 110)
    ax.grid(axis="x", color="#e2e8f0")
    _labels(ax, "Average marks", "")
    return fig


def subject_comparison_chart(subjects):
    fig, ax = _figure(10, 4.2)
    x = np.arange(len(subjects))
    for offset, column, color in [(-0.27, "Lowest", LAVENDER), (0, "Average", BLUE), (0.27, "Highest", NAVY)]:
        bars = ax.bar(x + offset, subjects[column], width=0.26, color=color, label=column)
        ax.bar_label(bars, fmt="%.0f", padding=2, fontsize=8, color=NAVY)
    ax.set_xticks(x, subjects["Subject"])
    ax.set_ylim(0, 118)
    ax.legend(frameon=False, ncols=3, loc="upper right", fontsize=9)
    ax.grid(axis="y", color="#e2e8f0")
    _labels(ax, "Subject", "Marks")
    return fig


def subject_boxplot(results, subjects):
    fig, ax = _figure(10, 4.2)
    data = [results[name].dropna().to_numpy() for name in subjects["Subject"]]
    ax.boxplot(data, tick_labels=list(subjects["Subject"]), patch_artist=True, widths=0.5,
               boxprops={"facecolor": "#e4e2fa", "edgecolor": PURPLE},
               medianprops={"color": NAVY, "linewidth": 2},
               whiskerprops={"color": PURPLE}, capprops={"color": PURPLE})
    ax.grid(axis="y", color="#e2e8f0")
    _labels(ax, "Subject", "Marks (line = median, dots = outliers)")
    return fig
