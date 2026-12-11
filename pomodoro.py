import time
import math


class PomodoroTimer:

    def __init__(
        self,
        study_minutes=30,
        short_break_minutes=5,
        long_break_minutes=15
    ):

        self.study_duration = study_minutes * 60
        self.short_break_duration = short_break_minutes * 60
        self.long_break_duration = long_break_minutes * 60

        self.mode = "STUDY"

        self.remaining = self.study_duration

        self.completed_pomodoros = 0

        self.running = False
        self.last_time = None

    def start(self):

        if not self.running:

            self.running = True
            self.last_time = time.monotonic()

    def pause(self):

        self.update()

        self.running = False
        self.last_time = None

    def resume(self):

        self.start()

    def toggle(self):

        if self.running:
            self.pause()
        else:
            self.resume()

    def update(self):

        if not self.running:
            return None

        now = time.monotonic()

        elapsed = now - self.last_time

        self.last_time = now

        self.remaining = max(
            0,
            self.remaining - elapsed
        )

        if self.remaining <= 0:

            return self.next_mode()

        return None

    def next_mode(self):

        if self.mode == "STUDY":

            self.completed_pomodoros += 1

            if self.completed_pomodoros % 4 == 0:

                self.mode = "LONG BREAK"

                self.remaining = (
                    self.long_break_duration
                )

            else:

                self.mode = "SHORT BREAK"

                self.remaining = (
                    self.short_break_duration
                )

        else:

            self.mode = "STUDY"

            self.remaining = self.study_duration

        self.last_time = time.monotonic()

        return self.mode

    def get_time_text(self):

        seconds = math.ceil(self.remaining)

        minutes = seconds // 60
        seconds = seconds % 60

        return f"{minutes:02d}:{seconds:02d}"

    def get_progress(self):

        if self.mode == "STUDY":

            duration = self.study_duration

        elif self.mode == "SHORT BREAK":

            duration = self.short_break_duration

        else:

            duration = self.long_break_duration

        return max(
            0,
            min(
                100,
                (1 - self.remaining / duration) * 100
            )
        )

    def is_break(self):

        return self.mode != "STUDY"