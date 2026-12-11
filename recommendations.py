
import argparse

from datetime import date, timedelta

from database import initialize_database

from analytics import (
    get_summary,
    get_top_distraction,
    format_duration
)


DISTRACTION_ADVICE = {

    "Phone":
        "Keep your phone outside your immediate "
        "study area and silence unnecessary notifications.",

    "Eye closure":
        "Frequent prolonged eye closure was recorded. "
        "Consider resting and studying when you feel alert.",

    "Face absence":
        "Arrange your books, water and study materials "
        "before starting to reduce interruptions.",

    "Head direction":
        "Try a quieter study environment with fewer "
        "visual distractions. Check whether your reading "
        "position is causing unnecessary warnings.",

    "Eye gaze":
        "Try focusing on one study task at a time. "
        "Avoid unnecessary switching between materials.",

    "Possible yawning":
        "Frequent mouth-opening events were recorded. "
        "Consider a short rest if you feel tired.",

    "Estimated fatigue":
        "Your recent sessions contain estimated fatigue "
        "warnings. Consider shorter sessions and "
        "adequate rest."

}


def generate_recommendations(include_test=False):

    today = date.today()

    current_start = today - timedelta(days=6)

    previous_start = today - timedelta(days=13)

    previous_end = today - timedelta(days=7)

    current = get_summary(

        current_start,

        today,

        include_test

    )

    previous = get_summary(

        previous_start,

        previous_end,

        include_test

    )

    recommendations = []

    if current["total_sessions"] == 0:

        return [

            "No recent study sessions are available. "
            "Complete a study session to receive "
            "personalized recommendations."

        ]

    if current["total_sessions"] < 3:

        recommendations.append(

            "Your study history is still limited. "
            "These recommendations are preliminary."

        )

    score = current["average_focus"]

    if score is not None:

        if score >= 85:

            recommendations.append(

                "Your recorded focus score is strong. "
                "Continue your current study routine."

            )

        elif score >= 65:

            recommendations.append(

                "Your recorded focus is moderate. "
                "Try setting a clear goal for each "
                "30-minute study period."

            )

        else:

            recommendations.append(

                "Your recorded focus score is low. "
                "Try shorter, achievable study goals "
                "and reduce environmental distractions."

            )

    category, count = get_top_distraction(
        current
    )

    if count > 0 and category in DISTRACTION_ADVICE:

        recommendations.append(

            f"Most frequent warning: {category} "
            f"({count} events). "

            + DISTRACTION_ADVICE[category]

        )

    longest = current["longest_streak"]

    if longest is not None:

        if longest < 300:

            recommendations.append(

                "Your longest recorded focus streak is "

                + format_duration(longest)

                + ". Try building uninterrupted study "
                "periods gradually."

            )

        elif longest >= 1200:

            recommendations.append(

                "You have maintained a recorded focus "
                "streak of at least 20 minutes. "
                "Continue using scheduled breaks."

            )

    active_time = current["active_seconds"]

    if active_time is not None and active_time > 0:

        warning_rate = (

            current["total_warnings"]

            / (active_time / 60)

        )

        if active_time >= 300 and warning_rate >= 1:

            recommendations.append(

                "Warnings occur frequently relative to "
                "your monitored study time. Review your "
                "environment and calibration settings."

            )

    fatigue_count = current["fatigue_warnings"]

    if fatigue_count >= 3:

        recommendations.append(

            "Multiple estimated fatigue warnings were "
            "recorded. Take regular breaks and avoid "
            "forcing yourself to continue when tired."

        )

    previous_score = previous["average_focus"]

    if (

        score is not None

        and previous_score is not None

        and current["total_sessions"] >= 3

        and previous["total_sessions"] >= 3

    ):

        change = score - previous_score

        if change >= 5:

            recommendations.append(

                f"Your average focus score improved by "
                f"{change:.1f} percentage points compared "
                "with the previous seven days."

            )

        elif change <= -5:

            recommendations.append(

                f"Your average focus score decreased by "
                f"{abs(change):.1f} percentage points. "
                "Review changes in your study routine."

            )

        else:

            recommendations.append(

                "Your average focus score is relatively "
                "stable compared with the previous week."

            )

    recommendations.append(

        "Use the 30-minute study timer with scheduled "
        "breaks. Treat FocusGuard scores as estimates, "
        "not definitive measurements of attention."

    )

    return recommendations


if __name__ == "__main__":

    initialize_database()

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--include-test",
        action="store_true"
    )

    args = parser.parse_args()

    print("=" * 50)

    print("PERSONALIZED STUDY RECOMMENDATIONS")

    print("=" * 50)

    if args.include_test:

        print(
            "DEMONSTRATION USING DEVELOPMENT DATA\n"
        )

    results = generate_recommendations(
        args.include_test
    )

    for index, message in enumerate(
        results,
        start=1
    ):

        print(f"\n{index}. {message}")

    print("\n" + "=" * 50)
