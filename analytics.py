
import argparse

from datetime import date, timedelta

from database import (
    initialize_database,
    get_connection
)


WARNING_COLUMNS = {

    "Eye closure": "eye_warnings",

    "Face absence": "face_warnings",

    "Head direction": "away_warnings",

    "Possible yawning": "yawn_warnings",

    "Phone": "phone_warnings",

    "Eye gaze": "gaze_warnings",

    "Estimated fatigue": "fatigue_warnings"

}


def get_summary(
    start_date=None,
    end_date=None,
    include_test=False
):

    conditions = ["1 = 1"]

    parameters = []

    if not include_test:

        conditions.append("is_test = 0")

    if start_date:

        conditions.append("date >= ?")

        parameters.append(str(start_date))

    if end_date:

        conditions.append("date <= ?")

        parameters.append(str(end_date))

    where = " AND ".join(conditions)

    query = f"""

        SELECT

            COUNT(*) AS total_sessions,

            COALESCE(
                SUM(duration_seconds), 0
            ) AS duration_seconds,

            AVG(
                average_focus_score
            ) AS average_focus,

            COALESCE(
                SUM(total_warnings), 0
            ) AS total_warnings,

            SUM(
                focused_seconds
            ) AS focused_seconds,

            SUM(
                distracted_seconds
            ) AS distracted_seconds,

            MAX(
                longest_streak
            ) AS longest_streak,

            SUM(
                completed_pomodoros
            ) AS completed_pomodoros,

            SUM(
                break_recommendations
            ) AS break_recommendations,

            COALESCE(
                SUM(eye_warnings), 0
            ) AS eye_warnings,

            COALESCE(
                SUM(face_warnings), 0
            ) AS face_warnings,

            COALESCE(
                SUM(away_warnings), 0
            ) AS away_warnings,

            COALESCE(
                SUM(yawn_warnings), 0
            ) AS yawn_warnings,

            COALESCE(
                SUM(phone_warnings), 0
            ) AS phone_warnings,

            COALESCE(
                SUM(gaze_warnings), 0
            ) AS gaze_warnings,

            COALESCE(
                SUM(fatigue_warnings), 0
            ) AS fatigue_warnings

        FROM sessions

        WHERE {where}

    """

    with get_connection() as connection:

        row = connection.execute(
            query,
            parameters
        ).fetchone()

    result = dict(row)

    focused = result["focused_seconds"]

    distracted = result["distracted_seconds"]

    if focused is not None and distracted is not None:

        active_time = focused + distracted

        result["active_seconds"] = active_time

        result["focus_percentage"] = (

            focused / active_time * 100

            if active_time > 0

            else None

        )

    else:

        result["active_seconds"] = None

        result["focus_percentage"] = None

    result["warning_breakdown"] = {

        label: result[column]

        for label, column in WARNING_COLUMNS.items()

    }

    return result


def get_daily_trends(days=7, include_test=False):

    end_date = date.today()

    start_date = end_date - timedelta(
        days=days - 1
    )

    test_filter = (
        "" if include_test
        else "AND is_test = 0"
    )

    query = f"""

        SELECT

            date,

            COUNT(*) AS sessions,

            AVG(
                average_focus_score
            ) AS average_focus,

            SUM(
                duration_seconds
            ) AS duration_seconds,

            SUM(
                focused_seconds
            ) AS focused_seconds,

            SUM(
                distracted_seconds
            ) AS distracted_seconds,

            SUM(
                total_warnings
            ) AS warnings

        FROM sessions

        WHERE date BETWEEN ? AND ?

        {test_filter}

        GROUP BY date

        ORDER BY date

    """

    with get_connection() as connection:

        rows = connection.execute(

            query,

            (
                str(start_date),
                str(end_date)
            )

        ).fetchall()

    indexed = {

        row["date"]: dict(row)

        for row in rows

    }

    results = []

    for offset in range(days):

        day = str(
            start_date + timedelta(days=offset)
        )

        results.append(

            indexed.get(day, {

                "date": day,

                "sessions": 0,

                "average_focus": None,

                "duration_seconds": 0,

                "focused_seconds": None,

                "distracted_seconds": None,

                "warnings": 0

            })

        )

    return results


def get_top_distraction(summary):

    warnings = summary["warning_breakdown"]

    if not any(warnings.values()):

        return "None", 0

    return max(
        warnings.items(),
        key=lambda item: item[1]
    )


def format_duration(seconds):

    if seconds is None:

        return "Unavailable"

    seconds = int(seconds)

    hours = seconds // 3600

    minutes = (seconds % 3600) // 60

    remaining = seconds % 60

    return (
        f"{hours:02d}:"
        f"{minutes:02d}:"
        f"{remaining:02d}"
    )


def format_percentage(value):

    if value is None:

        return "Unavailable"

    return f"{value:.1f}%"


def print_summary(title, summary):

    print("\n" + "=" * 50)

    print(title)

    print("=" * 50)

    print(
        "Sessions:",
        summary["total_sessions"]
    )

    print(
        "Session duration:",
        format_duration(
            summary["duration_seconds"]
        )
    )

    print(
        "Active monitored time:",
        format_duration(
            summary["active_seconds"]
        )
    )

    print(
        "Average focus score:",
        format_percentage(
            summary["average_focus"]
        )
    )

    print(
        "Focused time:",
        format_duration(
            summary["focused_seconds"]
        )
    )

    print(
        "Distracted time:",
        format_duration(
            summary["distracted_seconds"]
        )
    )

    print(
        "Focused time percentage:",
        format_percentage(
            summary["focus_percentage"]
        )
    )

    print(
        "Longest streak:",
        format_duration(
            summary["longest_streak"]
        )
    )

    print(
        "Completed Pomodoros:",
        summary["completed_pomodoros"]
    )

    print(
        "Break recommendations:",
        summary["break_recommendations"]
    )

    print(
        "Total warnings:",
        summary["total_warnings"]
    )

    distraction, count = get_top_distraction(
        summary
    )

    print(
        "Most frequent warning:",
        distraction,
        f"({count})"
    )

    print("\nWARNING BREAKDOWN")

    for name, count in summary[
        "warning_breakdown"
    ].items():

        print(f"{name}: {count}")


if __name__ == "__main__":

    initialize_database()

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--include-test",
        action="store_true"
    )

    args = parser.parse_args()

    today = date.today()

    week_start = today - timedelta(days=6)

    print(
        "DEVELOPMENT DATA INCLUDED"
        if args.include_test
        else "REAL STUDY DATA ONLY"
    )

    print_summary(

        "TODAY'S PRODUCTIVITY",

        get_summary(
            today,
            today,
            args.include_test
        )

    )

    print_summary(

        "LAST 7 DAYS PRODUCTIVITY",

        get_summary(
            week_start,
            today,
            args.include_test
        )

    )

    print_summary(

        "ALL-TIME PRODUCTIVITY",

        get_summary(
            include_test=args.include_test
        )

    )
