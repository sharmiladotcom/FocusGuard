
import sqlite3

from pathlib import Path
from contextlib import contextmanager


BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "focusguard.db"


@contextmanager
def get_connection():

    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    try:

        yield connection

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def initialize_database():

    with get_connection() as connection:

        connection.executescript("""

            CREATE TABLE IF NOT EXISTS sessions (

                session_id TEXT PRIMARY KEY,

                date TEXT NOT NULL,

                time TEXT NOT NULL,

                duration_seconds INTEGER DEFAULT 0,

                average_focus_score REAL,

                eye_warnings INTEGER DEFAULT 0,

                face_warnings INTEGER DEFAULT 0,

                away_warnings INTEGER DEFAULT 0,

                yawn_warnings INTEGER DEFAULT 0,

                phone_warnings INTEGER DEFAULT 0,

                gaze_warnings INTEGER DEFAULT 0,

                fatigue_warnings INTEGER DEFAULT 0,

                total_warnings INTEGER DEFAULT 0,

                total_blinks INTEGER DEFAULT 0,

                peak_fatigue REAL DEFAULT 0,

                current_streak REAL,

                longest_streak REAL,

                focused_seconds REAL,

                distracted_seconds REAL,

                focus_percentage REAL,

                streak_breaks INTEGER,

                completed_pomodoros INTEGER,

                break_recommendations INTEGER,

                distraction_events INTEGER,

                is_test INTEGER DEFAULT 1
                    CHECK(is_test IN (0, 1)),

                source TEXT DEFAULT 'live'

            );


            CREATE TABLE IF NOT EXISTS distraction_events (

                event_id TEXT PRIMARY KEY,

                session_id TEXT NOT NULL,

                date TEXT,

                time TEXT,

                elapsed_seconds INTEGER,

                category TEXT,

                event TEXT,

                focus_score REAL,

                FOREIGN KEY(session_id)

                    REFERENCES sessions(session_id)

                    ON DELETE CASCADE

            );


            CREATE INDEX IF NOT EXISTS idx_session_date

            ON sessions(date);


            CREATE INDEX IF NOT EXISTS idx_event_session

            ON distraction_events(session_id);


            CREATE INDEX IF NOT EXISTS idx_session_test

            ON sessions(is_test);

        """)


def insert_session(row):

    columns = list(row.keys())

    placeholders = ", ".join(
        ["?"] * len(columns)
    )

    column_text = ", ".join(columns)

    updates = ", ".join(
        f"{column} = excluded.{column}"
        for column in columns
        if column not in (
            "session_id",
            "is_test"
        )
    )

    query = f"""

        INSERT INTO sessions (
            {column_text}
        )

        VALUES ({placeholders})

        ON CONFLICT(session_id)

        DO UPDATE SET {updates}

    """

    with get_connection() as connection:

        connection.execute(
            query,
            list(row.values())
        )


def insert_event(row):

    columns = list(row.keys())

    placeholders = ", ".join(
        ["?"] * len(columns)
    )

    column_text = ", ".join(columns)

    query = f"""

        INSERT OR IGNORE INTO distraction_events (
            {column_text}
        )

        VALUES ({placeholders})

    """

    with get_connection() as connection:

        cursor = connection.execute(
            query,
            list(row.values())
        )

        return cursor.rowcount


def get_session_count():

    with get_connection() as connection:

        result = connection.execute(

            "SELECT COUNT(*) FROM sessions"

        ).fetchone()

        return result[0]


def get_event_count():

    with get_connection() as connection:

        result = connection.execute(

            "SELECT COUNT(*) FROM distraction_events"

        ).fetchone()

        return result[0]


if __name__ == "__main__":

    initialize_database()

    print("=" * 45)

    print("FOCUSGUARD DATABASE READY")

    print("=" * 45)

    print("Database:", DB_PATH)

    print("Sessions:", get_session_count())

    print("Events:", get_event_count())

    print("=" * 45)
