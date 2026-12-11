class GazeDetector:

    def __init__(self):

        self.left_threshold = 0.35
        self.right_threshold = 0.65

    def get_ratio(self, iris, corner1, corner2):

        left = min(corner1.x, corner2.x)
        right = max(corner1.x, corner2.x)

        width = right - left

        if width < 0.000001:
            return 0.5

        return (iris.x - left) / width

    def detect(self, landmarks):

        if len(landmarks) < 478:
            return "UNAVAILABLE", None

        right_ratio = self.get_ratio(
            landmarks[468],
            landmarks[33],
            landmarks[133]
        )

        left_ratio = self.get_ratio(
            landmarks[473],
            landmarks[362],
            landmarks[263]
        )

        gaze_ratio = (
            right_ratio + left_ratio
        ) / 2

        if gaze_ratio < self.left_threshold:

            direction = "LEFT"

        elif gaze_ratio > self.right_threshold:

            direction = "RIGHT"

        else:

            direction = "CENTER"

        return direction, gaze_ratio