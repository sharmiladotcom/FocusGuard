
import argparse

from database import (
    initialize_database,
    get_connection
)


def list_sessions():

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT
                session_id,
                date,
                time,
                duration_seconds,
                average_focus_score,
                is_test

            FROM sessions

            ORDER BY date DESC, time DESC

        """).fetchall()

    if not rows:

        print("No sessions available.")

        return

    print("=" * 65)

    print("FOCUSGUARD SESSION MANAGEMENT")

    print("=" * 65)

    for row in rows:

        status = (
            "TEST / UNVERIFIED"
            if row["is_test"]
            else "REAL"
        )

        print("\nSession ID:", row["session_id"])

        print("Date:", row["date"], row["time"])

        print(
            "Duration:",
            row["duration_seconds"],
            "seconds"
        )

        print("Score:", row["average_focus_score"])

        print("Type:", status)

    print("\nTotal sessions:", len(rows))


def mark_session(session_id, is_test):

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT session_id

            FROM sessions

            WHERE substr(
                session_id, 1, length(?)
            ) = ?

        """, (
            session_id,
            session_id
        )).fetchall()

        if len(rows) != 1:

            print(
                "Session ID not found or ambiguous."
            )

            return

        connection.execute("""

            UPDATE sessions

            SET is_test = ?

            WHERE session_id = ?

        """, (
            is_test,
            rows[0]["session_id"]
        ))

    print(
        "Session marked as",
        "TEST" if is_test else "REAL"
    )


if __name__ == "__main__":

    initialize_database()

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--real",
        metavar="SESSION_ID"
    )

    parser.add_argument(
        "--test",
        metavar="SESSION_ID"
    )

    args = parser.parse_args()

    if args.real:

        mark_session(args.real, 0)

    elif args.test:

        mark_session(args.test, 1)

    else:

        list_sessions()
