import statistics


class PersonalCalibration:

    def __init__(self):

        self.duration = 5
        self.start_time = None

        self.ear_samples = []
        self.gaze_samples = []
        self.head_samples = []

        self.completed = False

        self.ear_threshold = 0.16

        self.gaze_left = 0.35
        self.gaze_right = 0.65

        self.head_left = 0.30
        self.head_right = 0.70

    def reset(self):

        if not self.completed:

            self.start_time = None
            self.ear_samples.clear()
            self.gaze_samples.clear()
            self.head_samples.clear()

    def update(self, ear, gaze, head, now):

        if self.completed:
            return

        if self.start_time is None:
            self.start_time = now

        if ear > 0.15 and gaze is not None:

            self.ear_samples.append(ear)
            self.gaze_samples.append(gaze)
            self.head_samples.append(head)

        if now - self.start_time >= self.duration:

            if len(self.ear_samples) >= 10:

                baseline_ear = statistics.median(
                    self.ear_samples
                )

                baseline_gaze = statistics.median(
                    self.gaze_samples
                )

                baseline_head = statistics.median(
                    self.head_samples
                )

                self.ear_threshold = max(
                    0.10,
                    min(0.25, baseline_ear * 0.60)
                )

                self.gaze_left = baseline_gaze - 0.15
                self.gaze_right = baseline_gaze + 0.15

                self.head_left = baseline_head - 0.20
                self.head_right = baseline_head + 0.20

                self.completed = True

                print("Calibration completed!")

                print(
                    "Baseline EAR:",
                    round(baseline_ear, 3)
                )

                print(
                    "Personal EAR threshold:",
                    round(self.ear_threshold, 3)
                )

                print(
                    "Personal gaze range:",
                    round(self.gaze_left, 3),
                    round(self.gaze_right, 3)
                )

                print(
                    "Personal head range:",
                    round(self.head_left, 3),
                    round(self.head_right, 3)
                )

    def progress(self, now):

        if self.completed:
            return 100

        if self.start_time is None:
            return 0

        return min(
            99,
            int(
                (now - self.start_time)
                / self.duration * 100
            )
        )