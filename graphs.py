
import argparse

from pathlib import Path
from datetime import date, timedelta

import matplotlib.pyplot as plt
import numpy as np

from database import initialize_database

from analytics import (
    get_summary,
    get_daily_trends
)


BASE_DIR = Path(__file__).resolve().parent

GRAPH_DIR = BASE_DIR / "reports"


def save_graph(figure, filename):

    GRAPH_DIR.mkdir(exist_ok=True)

    path = GRAPH_DIR / filename

    figure.tight_layout()

    figure.savefig(
        path,
        dpi=150,
        bbox_inches="tight"
    )

    print("Graph saved:", path.name)


def generate_graphs(
    days=7,
    include_test=False,
    show=True
):

    initialize_database()

    trends = get_daily_trends(
        days,
        include_test
    )

    end_date = date.today()

    start_date = end_date - timedelta(
        days=days - 1
    )

    summary = get_summary(
        start_date,
        end_date,
        include_test
    )

    if summary["total_sessions"] == 0:

        print(
            "No study data available for this period."
        )

        return

    labels = [

        row["date"][5:]

        for row in trends

    ]

    scores = [

        row["average_focus"]

        if row["average_focus"] is not None

        else np.nan

        for row in trends

    ]

    focused_minutes = [

        row["focused_seconds"] / 60

        if row["focused_seconds"] is not None

        else np.nan

        for row in trends

    ]

    distracted_minutes = [

        row["distracted_seconds"] / 60

        if row["distracted_seconds"] is not None

        else np.nan

        for row in trends

    ]

    warnings = [

        row["warnings"]

        for row in trends

    ]

    suffix = (
        "_test" if include_test
        else ""
    )

    data_label = (

        "Includes development data"

        if include_test

        else "Real study data"

    )

    # =================================
    # GRAPH 1: FOCUS TREND
    # =================================

    fig1, ax1 = plt.subplots(
        figsize=(9, 5)
    )

    ax1.plot(
        labels,
        scores,
        marker="o",
        linewidth=2
    )

    ax1.set_title(
        "Focus Score Trend\n" + data_label
    )

    ax1.set_xlabel("Date")

    ax1.set_ylabel("Average focus score (%)")

    ax1.set_ylim(0, 105)

    ax1.grid(alpha=0.3)

    save_graph(
        fig1,
        f"focus_trend{suffix}.png"
    )

    # =================================
    # GRAPH 2: FOCUSED VS DISTRACTED
    # =================================

    fig2, ax2 = plt.subplots(
        figsize=(9, 5)
    )

    x = np.arange(len(labels))

    ax2.bar(
        x - 0.18,
        focused_minutes,
        width=0.36,
        label="Focused"
    )

    ax2.bar(
        x + 0.18,
        distracted_minutes,
        width=0.36,
        label="Distracted"
    )

    ax2.set_xticks(x)

    ax2.set_xticklabels(labels)

    ax2.set_title(
        "Daily Monitored Time\n" + data_label
    )

    ax2.set_ylabel("Minutes")

    ax2.legend()

    ax2.grid(
        axis="y",
        alpha=0.3
    )

    save_graph(
        fig2,
        f"study_time{suffix}.png"
    )

    # =================================
    # GRAPH 3: DISTRACTION DISTRIBUTION
    # =================================

    fig3, ax3 = plt.subplots(
        figsize=(8, 6)
    )

    breakdown = {

        name: count

        for name, count in summary[
            "warning_breakdown"
        ].items()

        if count > 0

    }

    if breakdown:

        ax3.pie(

            list(breakdown.values()),

            labels=list(breakdown.keys()),

            autopct="%1.1f%%",

            startangle=90

        )

    else:

        ax3.text(

            0.5,

            0.5,

            "No warnings recorded",

            ha="center",

            va="center",

            transform=ax3.transAxes

        )

        ax3.axis("off")

    ax3.set_title(
        "Warning Distribution\n" + data_label
    )

    save_graph(
        fig3,
        f"distractions{suffix}.png"
    )

    # =================================
    # GRAPH 4: DAILY WARNINGS
    # =================================

    fig4, ax4 = plt.subplots(
        figsize=(9, 5)
    )

    ax4.bar(
        labels,
        warnings
    )

    ax4.set_title(
        "Daily Warning Frequency\n" + data_label
    )

    ax4.set_xlabel("Date")

    ax4.set_ylabel("Warning count")

    ax4.grid(
        axis="y",
        alpha=0.3
    )

    save_graph(
        fig4,
        f"daily_warnings{suffix}.png"
    )

    print("\nAll four graphs generated.")

    if show:

        plt.show()

    else:

        plt.close("all")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--include-test",
        action="store_true"
    )

    parser.add_argument(
        "--no-show",
        action="store_true"
    )

    parser.add_argument(
        "--days",
        type=int,
        default=7
    )

    args = parser.parse_args()

    if args.days < 1:

        parser.error(
            "--days must be at least 1"
        )

    generate_graphs(

        days=args.days,

        include_test=args.include_test,

        show=not args.no_show

    )
