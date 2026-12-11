
import csv
import os
import uuid

from datetime import datetime

from database import (
    initialize_database,
    insert_session
)

from migration import (
    convert_session,
    migrate_events
)


FILE_PATH = os.path.join(

    os.path.dirname(
        os.path.abspath(__file__)
    ),

    "session_history.csv"

)


HEADERS = [

    "Date",

    "Time",

    "Duration",

    "Duration Seconds",

    "Average Focus Score",

    "Eye Warnings",

    "Face Warnings",

    "Away Warnings",

    "Yawn Warnings",

    "Phone Warnings",

    "Gaze Warnings",

    "Fatigue Warnings",

    "Total Blinks",

    "Peak Fatigue Score",

    "Total Warnings",

    "Session ID",

    "Current Focus Streak Seconds",

    "Longest Focus Streak Seconds",

    "Focused Time Seconds",

    "Distracted Time Seconds",

    "Focused Time Percentage",

    "Streak Breaks",

    "Completed Pomodoros",

    "Smart Break Recommendations",

    "Distraction Events",

    "Record Type"

]


def update_csv_structure():

    if not os.path.exists(FILE_PATH):

        return

    if os.path.getsize(FILE_PATH) == 0:

        return

    with open(

        FILE_PATH,

        "r",

        newline="",

        encoding="utf-8-sig"

    ) as file:

        reader = csv.DictReader(file)

        old_headers = reader.fieldnames

        old_rows = list(reader)

    if old_headers == HEADERS:

        return

    temp_path = FILE_PATH + ".tmp"

    with open(

        temp_path,

        "w",

        newline="",

        encoding="utf-8"

    ) as file:

        writer = csv.DictWriter(

            file,

            fieldnames=HEADERS

        )

        writer.writeheader()

        for row in old_rows:

            updated = {

                header: row.get(header, "")

                for header in HEADERS

            }

            writer.writerow(updated)

    os.replace(

        temp_path,

        FILE_PATH

    )


def save_session(

    session,

    average_score,

    productivity=None

):

    update_csv_structure()

    write_header = (

        not os.path.exists(FILE_PATH)

        or os.path.getsize(FILE_PATH) == 0

    )

    now = datetime.now()

    # By default, new records remain unverified.
    # Explicitly select real mode before a genuine
    # study session.

    real_mode = (

        os.environ.get(

            "FOCUSGUARD_REAL_SESSION",

            "0"

        ) == "1"

    )

    is_test = 0 if real_mode else 1

    row = {

        "Date":
            now.strftime("%Y-%m-%d"),

        "Time":
            now.strftime("%H:%M:%S"),

        "Duration":
            session.get_time_text(),

        "Duration Seconds":
            session.get_duration(),

        "Average Focus Score":
            round(average_score, 2),

        "Eye Warnings":
            session.eye_warnings,

        "Face Warnings":
            session.face_warnings,

        "Away Warnings":
            session.away_warnings,

        "Yawn Warnings":
            session.yawn_warnings,

        "Phone Warnings":
            session.phone_warnings,

        "Gaze Warnings":
            session.gaze_warnings,

        "Fatigue Warnings":
            session.fatigue_warnings,

        "Total Blinks":
            session.total_blinks,

        "Peak Fatigue Score":
            session.peak_fatigue,

        "Total Warnings":
            session.get_total_warnings(),

        "Record Type":
            "REAL" if real_mode else "TEST"

    }

    if productivity:

        row.update(productivity)

    if not row.get("Session ID"):

        row["Session ID"] = uuid.uuid4().hex

    # =================================
    # CSV BACKUP STORAGE
    # =================================

    with open(

        FILE_PATH,

        "a",

        newline="",

        encoding="utf-8"

    ) as file:

        writer = csv.DictWriter(

            file,

            fieldnames=HEADERS

        )

        if write_header:

            writer.writeheader()

        writer.writerow(row)

    print("Session saved successfully to CSV!")

    # =================================
    # SQLITE DATABASE STORAGE
    # =================================

    try:

        initialize_database()

        database_row = convert_session(

            row,

            is_test=is_test,

            source="live"

        )

        insert_session(database_row)

        inserted, skipped = migrate_events()

        print("Session saved successfully to SQLite!")

        print(

            "Session type:",

            "REAL" if real_mode else "TEST"

        )

        print(

            "New timeline events saved:",

            inserted

        )

        if skipped:

            print(

                "Unmatched historical events:",

                skipped

            )

    except Exception as error:

        print("Database storage error:", error)

        print(

            "CSV backup is available. "

            "Run migration.py to recover database records."

        )
