
import csv
import hashlib
import json
import math

from pathlib import Path

from database import (
    initialize_database,
    insert_session,
    insert_event,
    get_connection,
    get_session_count,
    get_event_count
)


BASE_DIR = Path(__file__).resolve().parent

SESSION_FILE = BASE_DIR / "session_history.csv"

TIMELINE_FILE = BASE_DIR / "distraction_timeline.csv"


def to_float(value, default=None):

    try:

        number = float(value)

        return number if math.isfinite(number) else default

    except (ValueError, TypeError):

        return default


def to_int(value, default=0):

    number = to_float(value)

    return int(number) if number is not None else default


def duration_to_seconds(value):

    try:

        parts = [
            int(part)
            for part in str(value).split(":")
        ]

        if len(parts) == 2:

            return parts[0] * 60 + parts[1]

        if len(parts) == 3:

            return (
                parts[0] * 3600
                + parts[1] * 60
                + parts[2]
            )

    except (ValueError, TypeError):

        pass

    return 0


def make_id(data):

    text = json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


def convert_session(row, is_test=1, source="csv"):

    session_id = str(
        row.get("Session ID") or ""
    ).strip()

    if not session_id:

        session_id = "legacy_" + make_id({

            "date": row.get("Date", ""),

            "time": row.get("Time", ""),

            "duration": row.get("Duration", ""),

            "score": row.get(
                "Average Focus Score", ""
            )

        })

    return {

        "session_id": session_id,

        "date": row.get("Date", "") or "",

        "time": row.get("Time", "") or "",

        "duration_seconds": to_int(
            row.get("Duration Seconds"),
            duration_to_seconds(
                row.get("Duration")
            )
        ),

        "average_focus_score": to_float(
            row.get("Average Focus Score")
        ),

        "eye_warnings": to_int(
            row.get("Eye Warnings")
        ),

        "face_warnings": to_int(
            row.get("Face Warnings")
        ),

        "away_warnings": to_int(
            row.get("Away Warnings")
        ),

        "yawn_warnings": to_int(
            row.get("Yawn Warnings")
        ),

        "phone_warnings": to_int(
            row.get("Phone Warnings")
        ),

        "gaze_warnings": to_int(
            row.get("Gaze Warnings")
        ),

        "fatigue_warnings": to_int(
            row.get("Fatigue Warnings")
        ),

        "total_warnings": to_int(
            row.get("Total Warnings")
        ),

        "total_blinks": to_int(
            row.get("Total Blinks")
        ),

        "peak_fatigue": to_float(
            row.get("Peak Fatigue Score"),
            0
        ),

        "current_streak": to_float(
            row.get("Current Focus Streak Seconds")
        ),

        "longest_streak": to_float(
            row.get("Longest Focus Streak Seconds")
        ),

        "focused_seconds": to_float(
            row.get("Focused Time Seconds")
        ),

        "distracted_seconds": to_float(
            row.get("Distracted Time Seconds")
        ),

        "focus_percentage": to_float(
            row.get("Focused Time Percentage")
        ),

        "streak_breaks": to_int(
            row.get("Streak Breaks"), None
        ),

        "completed_pomodoros": to_int(
            row.get("Completed Pomodoros"), None
        ),

        "break_recommendations": to_int(
            row.get("Smart Break Recommendations"), None
        ),

        "distraction_events": to_int(
            row.get("Distraction Events"), None
        ),

        "is_test": is_test,

        "source": source

    }


def migrate_sessions():

    if not SESSION_FILE.exists():

        print("Session CSV not found.")

        return 0

    count = 0

    with open(
        SESSION_FILE,
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            if not row.get("Date"):

                continue

            record_type = str(
                row.get("Record Type") or ""
            ).strip().upper()

            is_test = (
                0 if record_type == "REAL"
                else 1
            )

            insert_session(

                convert_session(
                    row,
                    is_test=is_test
                )

            )

            count += 1

    return count


def migrate_events():

    if not TIMELINE_FILE.exists():

        print("Timeline CSV not found.")

        return 0, 0

    inserted = 0

    skipped = 0

    occurrences = {}

    with get_connection() as connection:

        known_sessions = {

            row["session_id"]

            for row in connection.execute(

                "SELECT session_id FROM sessions"

            )

        }

    with open(
        TIMELINE_FILE,
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            session_id = str(
                row.get("Session ID") or ""
            ).strip()

            if session_id not in known_sessions:

                skipped += 1

                continue

            identity = make_id(row)

            occurrence = occurrences.get(
                identity, 0
            )

            occurrences[identity] = occurrence + 1

            event_id = make_id({

                "identity": identity,

                "occurrence": occurrence

            })

            inserted += insert_event({

                "event_id": event_id,

                "session_id": session_id,

                "date": row.get("Date", ""),

                "time": row.get("Time", ""),

                "elapsed_seconds": to_int(
                    row.get("Elapsed Seconds")
                ),

                "category": row.get("Category", ""),

                "event": row.get("Event", ""),

                "focus_score": to_float(
                    row.get("Focus Score")
                )

            })

    return inserted, skipped


def migrate_all(verbose=True):

    initialize_database()

    sessions = migrate_sessions()

    events, skipped = migrate_events()

    if verbose:

        print("=" * 45)

        print("CSV MIGRATION COMPLETED")

        print("=" * 45)

        print("Session rows processed:", sessions)

        print("New events inserted:", events)

        print("Unmatched events skipped:", skipped)

        print("Database sessions:", get_session_count())

        print("Database events:", get_event_count())

        print("=" * 45)

    return sessions, events, skipped


if __name__ == "__main__":

    migrate_all()
