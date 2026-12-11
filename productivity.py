import time

from timeline import DistractionTimeline
from streak import FocusStreak
from pomodoro import PomodoroTimer
from smart_break import SmartBreakAdvisor


class ProductivityController:

    def __init__(self, test_mode=False):

        self.timeline = DistractionTimeline()
        self.streak = FocusStreak()

        self.test_mode = test_mode

        if test_mode:

            self.timer = PomodoroTimer(
                study_minutes=30 / 60,
                short_break_minutes=10 / 60,
                long_break_minutes=20 / 60
            )

            self.advisor = SmartBreakAdvisor(
                study_limit=20,
                cooldown=5
            )

        else:

            self.timer = PomodoroTimer()

            self.advisor = SmartBreakAdvisor()

        self.started = False

        self.last_score = 100

        self.study_seconds = 0.0

        self.last_study_time = None

        self.timeline.event_names.update({
            "pause": "Monitoring paused",
            "resume": "Monitoring resumed",
            "short_break": "Short break started",
            "long_break": "Long break started",
            "study": "Study period started",
            "recommendation": "Smart break recommended"
        })

        self.distraction_categories = {
            "eye", "face", "away",
            "yawn", "phone", "gaze", "fatigue"
        }

    def start(self):

        if self.started:
            return

        self.timeline.start()

        self.timer.start()

        self.started = True

        self.last_study_time = None

    def is_monitoring(self):

        return (
            self.started
            and self.timer.running
            and not self.timer.is_break()
        )

    def suspend_tracking(self):

        if self.streak.last_time is not None:

            self.streak.update(
                self.last_score,
                time.monotonic()
            )

        self.streak.current_streak = 0.0

        self.streak.last_time = None

        self.streak.previous_focused = None

        self.last_study_time = None

        self.advisor.fatigue_start = None

    def update_timer(self):

        if not self.started:
            return None

        new_mode = self.timer.update()

        if new_mode is None:
            return None

        self.suspend_tracking()

        if new_mode == "SHORT BREAK":

            self.timeline.add_event(
                "short_break",
                ""
            )

            self.advisor.clear_after_break()

            return "Study period completed. Take a short break."

        elif new_mode == "LONG BREAK":

            self.timeline.add_event(
                "long_break",
                ""
            )

            self.advisor.clear_after_break()

            return "Four study periods completed. Take a long break."

        else:

            self.study_seconds = 0.0

            self.advisor.clear_after_break()

            self.timeline.add_event(
                "study",
                ""
            )

            return "Break completed. Let us resume studying."

    def toggle_pause(self):

        if not self.started:
            return

        if self.timer.running:

            self.suspend_tracking()

            self.timer.pause()

            self.timeline.add_event(
                "pause",
                ""
            )

        else:

            self.timer.resume()

            self.last_study_time = None

            self.timeline.add_event(
                "resume",
                ""
            )

    def record_distraction(self, category, score):

        if not self.is_monitoring():
            return

        self.timeline.add_event(
            category,
            score
        )

        self.advisor.add_distraction()

    def update(self, score, fatigue_status):

        if not self.is_monitoring():
            return None

        now = time.monotonic()

        if self.last_study_time is not None:

            self.study_seconds += max(
                0,
                now - self.last_study_time
            )

        self.last_study_time = now

        self.last_score = score

        self.streak.update(score, now)

        recommendation = self.advisor.update(
            fatigue_status,
            self.study_seconds,
            False,
            now
        )

        if recommendation:

            self.timeline.add_event(
                "recommendation",
                score
            )

            print(
                "Smart break:",
                recommendation
            )

        return recommendation

    def get_distraction_count(self):

        return sum(
            1
            for event in self.timeline.events
            if event["Category"]
            in self.distraction_categories
        )

    def get_statistics(self):

        return {
            "Session ID":
                self.timeline.session_id,

            "Current Focus Streak Seconds":
                round(self.streak.current_streak, 2),

            "Longest Focus Streak Seconds":
                round(self.streak.longest_streak, 2),

            "Focused Time Seconds":
                round(self.streak.total_focused_time, 2),

            "Distracted Time Seconds":
                round(self.streak.total_distracted_time, 2),

            "Focused Time Percentage":
                round(self.streak.get_focus_percentage(), 2),

            "Streak Breaks":
                self.streak.streak_breaks,

            "Completed Pomodoros":
                self.timer.completed_pomodoros,

            "Smart Break Recommendations":
                self.advisor.recommendation_count,

            "Distraction Events":
                self.get_distraction_count()
        }

    def finish(self):

        if not self.started:
            return

        if self.is_monitoring():

            self.streak.update(
                self.last_score,
                time.monotonic()
            )

        self.timeline.add_event(
            "end",
            self.last_score
            if self.is_monitoring()
            else ""
        )

        self.timer.running = False

        self.timeline.save()