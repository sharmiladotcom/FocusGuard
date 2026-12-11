from collections import deque
import time


class FatigueDetector:

    def __init__(self):

        self.blink_count = 0

        self.closed_start = None
        self.last_time = None
        self.previous_closed = False

        self.samples = deque()
        self.yawn_events = deque()

        self.window_seconds = 60
        self.ear_threshold = 0.16

        self.perclos = 0.0
        self.fatigue_score = 0

        self.status = "CALIBRATING"

    def add_yawn(self):

        self.yawn_events.append(
            time.monotonic()
        )

    def update(self, ear, now):

        eyes_closed = ear < self.ear_threshold

        if self.last_time is not None:

            elapsed = now - self.last_time

            if 0 < elapsed <= 0.5:

                prolonged_closure = (
                    self.previous_closed
                    and self.closed_start is not None
                    and self.last_time
                    - self.closed_start >= 0.5
                )

                self.samples.append(
                    (
                        now,
                        elapsed,
                        prolonged_closure
                    )
                )

            else:

                self.closed_start = None

        self.last_time = now
        self.previous_closed = eyes_closed

        # BLINK DETECTION

        if eyes_closed:

            if self.closed_start is None:
                self.closed_start = now

        else:

            if self.closed_start is not None:

                duration = now - self.closed_start

                if 0.08 <= duration <= 0.5:

                    self.blink_count += 1

                self.closed_start = None

        # REMOVE OLD OBSERVATIONS

        while (
            self.samples
            and now - self.samples[0][0]
            > self.window_seconds
        ):

            self.samples.popleft()

        while (
            self.yawn_events
            and now - self.yawn_events[0]
            > self.window_seconds
        ):

            self.yawn_events.popleft()

        total_time = sum(
            sample[1]
            for sample in self.samples
        )

        closed_time = sum(
            sample[1]
            for sample in self.samples
            if sample[2]
        )

        self.perclos = (
            closed_time / total_time * 100
            if total_time > 0
            else 0
        )

        # FATIGUE SCORE

        eye_score = min(
            70,
            self.perclos * 3.5
        )

        yawn_score = min(
            30,
            len(self.yawn_events) * 10
        )

        self.fatigue_score = int(
            eye_score + yawn_score
        )

        # FATIGUE CLASSIFICATION

        if total_time < 20:

            self.status = "CALIBRATING"

        elif self.fatigue_score >= 70:

            self.status = "HIGH"

        elif self.fatigue_score >= 40:

            self.status = "MODERATE"

        else:

            self.status = "LOW"

        return self.status

    def reset_visibility(self):

        self.closed_start = None
        self.last_time = None
        self.previous_closed = False

        self.samples.clear()
        self.yawn_events.clear()

        self.perclos = 0.0
        self.fatigue_score = 0

        self.status = "UNAVAILABLE"