import time


class FocusStreak:

    def __init__(self):

        self.current_streak = 0.0
        self.longest_streak = 0.0

        self.total_focused_time = 0.0
        self.total_distracted_time = 0.0

        self.last_time = None
        self.previous_focused = None

        self.streak_breaks = 0

        self.focus_threshold = 80

    def update(self, score, now=None):

        if now is None:
            now = time.monotonic()

        focused = score >= self.focus_threshold

        if self.last_time is not None:

            elapsed = max(
                0,
                now - self.last_time
            )

            if self.previous_focused:

                self.total_focused_time += elapsed

                self.current_streak += elapsed

                self.longest_streak = max(
                    self.longest_streak,
                    self.current_streak
                )

            else:

                self.total_distracted_time += elapsed

        if not focused:

            if self.previous_focused:

                self.streak_breaks += 1

            self.current_streak = 0.0

        self.last_time = now
        self.previous_focused = focused

    def get_total_time(self):

        return (
            self.total_focused_time
            + self.total_distracted_time
        )

    def get_focus_percentage(self):

        total_time = self.get_total_time()

        if total_time == 0:
            return 0.0

        return (
            self.total_focused_time
            / total_time
        ) * 100

    @staticmethod
    def format_time(seconds):

        seconds = int(seconds)

        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        remaining = seconds % 60

        if hours > 0:

            return (
                f"{hours:02d}:"
                f"{minutes:02d}:"
                f"{remaining:02d}"
            )

        return (
            f"{minutes:02d}:"
            f"{remaining:02d}"
        )

    def get_current_streak(self):

        return self.format_time(
            self.current_streak
        )

    def get_longest_streak(self):

        return self.format_time(
            self.longest_streak
        )

    def get_focused_time(self):

        return self.format_time(
            self.total_focused_time
        )

    def get_distracted_time(self):

        return self.format_time(
            self.total_distracted_time
        )