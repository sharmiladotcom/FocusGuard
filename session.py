import time


class FocusSession:

    def __init__(self):

        self.start_time = None
        self.end_time = None

        self.eye_warnings = 0
        self.face_warnings = 0
        self.away_warnings = 0
        self.yawn_warnings = 0
        self.phone_warnings = 0
        self.gaze_warnings = 0
        self.fatigue_warnings = 0

        self.total_blinks = 0
        self.peak_fatigue = 0

    def start(self):

        self.start_time = time.monotonic()
        self.end_time = None

    def stop(self):

        self.end_time = time.monotonic()

    def get_duration(self):

        if self.start_time is None:
            return 0

        end = (
            self.end_time
            if self.end_time is not None
            else time.monotonic()
        )

        return int(end - self.start_time)

    def get_time_text(self):

        duration = self.get_duration()

        return (
            f"{duration // 60:02d}:"
            f"{duration % 60:02d}"
        )

    def add_eye_warning(self):
        self.eye_warnings += 1

    def add_face_warning(self):
        self.face_warnings += 1

    def add_away_warning(self):
        self.away_warnings += 1

    def add_yawn_warning(self):
        self.yawn_warnings += 1

    def add_phone_warning(self):
        self.phone_warnings += 1

    def add_gaze_warning(self):
        self.gaze_warnings += 1

    def add_fatigue_warning(self):
        self.fatigue_warnings += 1

    def get_total_warnings(self):

        return (
            self.eye_warnings
            + self.face_warnings
            + self.away_warnings
            + self.yawn_warnings
            + self.phone_warnings
            + self.gaze_warnings
            + self.fatigue_warnings
        )