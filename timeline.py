import time
import csv
import os
import uuid

from datetime import datetime


class DistractionTimeline:

    def __init__(self):

        self.session_id = uuid.uuid4().hex
        self.start_time = None
        self.events = []

        self.event_names = {
            "start": "Study session started",
            "eye": "Prolonged eye closure",
            "face": "Face not visible",
            "away": "Head looking away",
            "yawn": "Possible yawn",
            "phone": "Phone detected",
            "gaze": "Eyes looking away",
            "fatigue": "High estimated fatigue",
            "end": "Study session ended"
        }

    def start(self):

        self.start_time = time.monotonic()
        self.events.clear()

        self.add_event("start", 100)

    def add_event(self, category, score):

        if self.start_time is None:
            return

        elapsed = int(
            time.monotonic() - self.start_time
        )

        elapsed_text = (
            f"{elapsed // 60:02d}:"
            f"{elapsed % 60:02d}"
        )

        event = {
            "Session ID": self.session_id,

            "Date": datetime.now().strftime(
                "%Y-%m-%d"
            ),

            "Time": datetime.now().strftime(
                "%H:%M:%S"
            ),

            "Elapsed Seconds": elapsed,

            "Elapsed Time": elapsed_text,

            "Category": category,

            "Event": self.event_names.get(
                category, category
            ),

            "Focus Score": score
        }

        self.events.append(event)

        print(
            f"[{elapsed_text}] "
            f"{event['Event']} "
            f"| Score: {score}%"
        )

    def get_recent_events(self, limit=5):

        return self.events[-limit:]

    def get_distraction_count(self):

        return sum(
            1 for event in self.events
            if event["Category"] not in (
                "start", "end"
            )
        )

    def save(self):

        if not self.events:
            return

        file_path = os.path.join(
            os.path.dirname(
                os.path.abspath(__file__)
            ),
            "distraction_timeline.csv"
        )

        write_header = (
            not os.path.exists(file_path)
            or os.path.getsize(file_path) == 0
        )

        headers = [
            "Session ID",
            "Date",
            "Time",
            "Elapsed Seconds",
            "Elapsed Time",
            "Category",
            "Event",
            "Focus Score"
        ]

        with open(
            file_path,
            "a",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=headers
            )

            if write_header:
                writer.writeheader()

            writer.writerows(self.events)

        print("Distraction timeline saved!")