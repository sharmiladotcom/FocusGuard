import time

from collections import deque


class SmartBreakAdvisor:

    def __init__(
        self,
        study_limit=2700,
        cooldown=120
    ):

        self.study_limit = study_limit

        self.cooldown = cooldown

        self.distractions = deque()

        self.distraction_window = 60
        self.distraction_limit = 3

        self.fatigue_start = None
        self.fatigue_duration = 8

        self.last_recommendation = float("-inf")

        self.recommendation = "Continue studying"

        self.recommendation_count = 0

    def add_distraction(self, now=None):

        if now is None:

            now = time.monotonic()

        self.distractions.append(now)

    def clear_after_break(self):

        self.distractions.clear()

        self.fatigue_start = None

        self.recommendation = "Continue studying"

    def update(
        self,
        fatigue_status,
        study_seconds,
        is_break=False,
        now=None
    ):

        if now is None:

            now = time.monotonic()

        # REMOVE OLD DISTRACTION EVENTS

        while (
            self.distractions
            and now - self.distractions[0]
            > self.distraction_window
        ):

            self.distractions.popleft()

        # SUPPRESS ALERTS DURING BREAKS

        if is_break:

            self.clear_after_break()

            self.recommendation = "Enjoy your break"

            return None

        # TRACK HIGH FATIGUE DURATION

        if fatigue_status == "HIGH":

            if self.fatigue_start is None:

                self.fatigue_start = now

        else:

            self.fatigue_start = None

        reason = None

        # PRIORITY 1: HIGH FATIGUE

        if (
            self.fatigue_start is not None
            and now - self.fatigue_start
            >= self.fatigue_duration
        ):

            reason = (
                "High estimated fatigue. "
                "Consider a short rest."
            )

        # PRIORITY 2: REPEATED DISTRACTIONS

        elif (
            len(self.distractions)
            >= self.distraction_limit
        ):

            reason = (
                "Repeated distractions. "
                "Consider a reset break."
            )

        # PRIORITY 3: CONTINUOUS STUDY

        elif study_seconds >= self.study_limit:

            reason = (
                "Long study period. "
                "Consider taking a break."
            )

        if reason is None:

            self.recommendation = "Continue studying"

            return None

        self.recommendation = reason

        # PREVENT REPEATED RECOMMENDATIONS

        if (
            now - self.last_recommendation
            < self.cooldown
        ):

            return None

        self.last_recommendation = now

        self.recommendation_count += 1

        return reason

    def get_distraction_count(self):

        return len(self.distractions)