
import os
import cv2
import mediapipe as mp
import numpy as np
import math
import time
import pyttsx3
import threading
import statistics

from queue import Queue, Empty

from session import FocusSession
from storage import save_session
from gaze import GazeDetector
from fatigue import FatigueDetector
from calibration import PersonalCalibration
from productivity import ProductivityController


# =================================
# CONFIGURATION
# =================================

TEST_MODE = False

EYE_DURATION = 3
FACE_DURATION = 3
AWAY_DURATION = 2
YAWN_DURATION = 2.5
PHONE_DURATION = 0
GAZE_DURATION = 2
FATIGUE_DURATION = 8

MAR_THRESHOLD = 0.65

YAW_THRESHOLD = 25
PITCH_UP_THRESHOLD = 30
PITCH_DOWN_THRESHOLD = 35

GLOBAL_VOICE_COOLDOWN = 10
SAME_VOICE_COOLDOWN = 30

FAST_VOICE_COOLDOWN = 0
FAST_CATEGORY_COOLDOWN = 0

FAST_CATEGORIES = {"away", "phone"}

PHONE_CONFIDENCE = 0.4

PHONE_RESET_GRACE = 0.35


# =================================
# MODEL CONFIGURATION
# =================================

face_options = mp.tasks.vision.FaceLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(
        model_asset_path="models/face_landmarker.task"
    ),
    running_mode=mp.tasks.vision.RunningMode.IMAGE,
    num_faces=1
)

phone_options = mp.tasks.vision.ObjectDetectorOptions(
    base_options=mp.tasks.BaseOptions(
        model_asset_path="models/efficientdet_lite0.tflite"
    ),
    running_mode=mp.tasks.vision.RunningMode.IMAGE,
    score_threshold=PHONE_CONFIDENCE,
    category_allowlist=["cell phone"]
)


# =================================
# INITIALIZATION
# =================================

session = FocusSession()

gaze_detector = GazeDetector()
fatigue_detector = FatigueDetector()
calibration = PersonalCalibration()

productivity = ProductivityController(
    test_mode=TEST_MODE
)

if not TEST_MODE:
    productivity.timer.study_duration = 30 * 60
    productivity.timer.remaining = 30 * 60

cap = cv2.VideoCapture(0)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

face_detector = None
phone_detector = None

total_score = 0
total_frames = 0
average_score = 0

GREEN = (0, 255, 0)
RED = (0, 0, 255)
ORANGE = (0, 165, 255)
WHITE = (255, 255, 255)
CYAN = (255, 255, 0)

WINDOW_NAME = "FocusGuard"

fps = 0.0

face_inference_ms = 0.0
phone_inference_ms = 0.0

last_phone_seen = None


# =================================
# HEAD POSE CALIBRATION
# =================================

yaw_samples = []
pitch_samples = []

baseline_yaw = 0.0
baseline_pitch = 0.0


# =================================
# PERSISTENT VOICE ENGINE
# =================================

voice_queue = Queue(maxsize=1)

voice_lock = threading.Lock()

stop_event = threading.Event()

voice_ready = threading.Event()

last_voice_time = float("-inf")

last_category_time = {}

voice_candidates = []

voice_priorities = {
    "mode": 12,
    "phone": 20,
    "away": 10,
    "eye": 9,
    "face": 8,
    "gaze": 5,
    "smart_break": 4,
    "fatigue": 3,
    "yawn": 2,
    "welcome": 1
}




def speak_warning(message):

    try:

        if stop_event.is_set():
            return

        engine = pyttsx3.init()

        engine.setProperty("rate", 185)
        engine.setProperty("volume", 1.0)

        print("Speaking:", message, flush=True)

        engine.say(message)
        engine.runAndWait()
        engine.stop()

    except Exception as error:

        print("Voice error:", error, flush=True)

    finally:

        voice_lock.release()


def start_voice(category, message):

    global last_voice_time

    if stop_event.is_set():
        return False

    if category not in ("welcome", "mode"):

        if not productivity.is_monitoring():
            return False

    now = time.monotonic()

    # Preserve cooldown only for fatigue
    # and smart break recommendations.

    if category in ("fatigue", "smart_break"):

        previous = last_category_time.get(
            category,
            float("-inf")
        )

        if now - previous < 60:
            return False

    if not voice_lock.acquire(blocking=False):
        return False

    try:

        threading.Thread(
            target=speak_warning,
            args=(message,),
            daemon=True
        ).start()

        last_voice_time = now
        last_category_time[category] = now

        return True

    except Exception as error:

        voice_lock.release()

        print("Voice error:", error)

        return False


def process_voice_candidates():

    ordered = sorted(
        voice_candidates,
        key=lambda item: voice_priorities.get(
            item[0], 0
        ),
        reverse=True
    )

    for category, message in ordered:

        if start_voice(category, message):

            if category in warning_states:

                warning_states[category]["spoken"] = True

                started = warning_states[category]["start"]

                if started is not None:

                    latency = time.monotonic() - started

                    print(
                        f"Warning dispatched: {category} "
                        f"| Detection-to-dispatch: "
                        f"{latency:.2f}s"
                    )

            break

    voice_candidates.clear()


# =================================
# WARNING MANAGEMENT
# =================================

warning_scores = {
    "eye": 30,
    "face": 20,
    "away": 40,
    "yawn": 50,
    "phone": 30,
    "gaze": 40,
    "fatigue": 50
}

warning_states = {}

for name in warning_scores:

    warning_states[name] = {
        "start": None,
        "given": False,
        "spoken": False,
        "active": False,
        "episode": 0
    }


def reset_warning(name):

    state = warning_states[name]

    state["start"] = None
    state["given"] = False
    state["spoken"] = False
    state["active"] = False
    state["episode"] += 1


def reset_all_warnings():

    global last_phone_seen

    for name in warning_states:

        reset_warning(name)

    last_phone_seen = None

    voice_candidates.clear()

    fatigue_detector.reset_visibility()


def check_warning(
    name,
    condition,
    now,
    duration,
    callback,
    message
):

    state = warning_states[name]

    if not condition:

        reset_warning(name)

        return 0, False

    state["active"] = True

    if state["start"] is None:

        state["start"] = now

    elapsed = now - state["start"]

    new_warning = False

    if elapsed >= duration:

        if not state["given"]:

            callback()

            print(
                f"Warning confirmed: {name} "
                f"| {elapsed:.2f}s"
            )

            productivity.record_distraction(
                name,
                warning_scores[name]
            )

            state["given"] = True

            new_warning = True

        if not state["spoken"]:

            voice_candidates.append(
                (name, message)
            )

    return elapsed, new_warning


# =================================
# HELPER FUNCTIONS
# =================================

def show_text(
    frame,
    text,
    x,
    y,
    color=WHITE,
    size=0.55
):

    cv2.putText(
        frame,
        text,
        (x, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        size,
        color,
        2
    )


def distance(p1, p2, w, h):

    return math.dist(
        (p1.x * w, p1.y * h),
        (p2.x * w, p2.y * h)
    )


# =================================
# EYE ASPECT RATIO
# =================================

def get_ear(lm, w, h):

    right_a = distance(
        lm[160], lm[144], w, h
    )

    right_b = distance(
        lm[158], lm[153], w, h
    )

    right_c = distance(
        lm[33], lm[133], w, h
    )

    right_ear = (
        (right_a + right_b)
        / max(2 * right_c, 0.000001)
    )

    left_a = distance(
        lm[385], lm[380], w, h
    )

    left_b = distance(
        lm[387], lm[373], w, h
    )

    left_c = distance(
        lm[362], lm[263], w, h
    )

    left_ear = (
        (left_a + left_b)
        / max(2 * left_c, 0.000001)
    )

    return max(right_ear, left_ear)


# =================================
# MOUTH ASPECT RATIO
# =================================

def get_mar(lm):

    vertical = math.dist(
        (lm[13].x, lm[13].y),
        (lm[14].x, lm[14].y)
    )

    horizontal = math.dist(
        (lm[61].x, lm[61].y),
        (lm[291].x, lm[291].y)
    )

    return vertical / max(
        horizontal,
        0.000001
    )


# =================================
# LEGACY CALIBRATION COMPATIBILITY
# =================================

def get_head_ratio(lm):

    width = lm[454].x - lm[234].x

    if abs(width) < 0.000001:

        return 0.5

    return (
        lm[1].x - lm[234].x
    ) / width


# =================================
# 3D HEAD POSE ESTIMATION
# =================================


def estimate_head_pose(lm, w, h):

    # MediaPipe 3D facial landmarks.
    # Compare the two sides of the upper face.

    left = np.array([
        lm[33].x * w,
        lm[33].y * h,
        lm[33].z * w
    ])

    right = np.array([
        lm[263].x * w,
        lm[263].y * h,
        lm[263].z * w
    ])

    axis = right - left

    horizontal = math.hypot(
        axis[0], axis[1]
    )

    if horizontal < 0.000001:
        return None

    yaw = math.degrees(
        math.atan2(axis[2], horizontal)
    )

    roll = math.degrees(
        math.atan2(axis[1], axis[0])
    )

    return yaw, 0.0, roll


def angle_difference(angle, baseline):

    return (
        (angle - baseline + 180) % 360
    ) - 180


def get_head_direction(yaw, pitch):

    if abs(yaw) >= YAW_THRESHOLD:
        return "SIDEWAYS"

    return "CENTER"



# =================================
# KEYBOARD CONTROLS
# =================================

def exit_requested():

    key = cv2.waitKey(1) & 0xFF

    if key in (ord("q"), ord("Q"), 27):

        print("Exit key detected!")

        return True

    if key in (ord("p"), ord("P")):

        if productivity.started:

            productivity.toggle_pause()

            reset_all_warnings()

            print(
                "Timer resumed"
                if productivity.timer.running
                else "Timer paused"
            )

    try:

        if cv2.getWindowProperty(
            WINDOW_NAME,
            cv2.WND_PROP_VISIBLE
        ) < 1:

            return True

    except cv2.error:

        return True

    return False


# =================================
# PRODUCTIVITY DASHBOARD
# =================================

def create_dashboard(frame, score, status):

    h, w = frame.shape[:2]

    panel_height = max(h, 700)

    canvas = np.full(
        (panel_height, w + 440, 3),
        25,
        dtype=np.uint8
    )

    canvas[:h, :w] = frame

    x = w + 15

    timer = productivity.timer

    streak = productivity.streak

    advisor = productivity.advisor

    monitoring = productivity.is_monitoring()

    show_text(
        canvas,
        "FOCUSGUARD",
        x, 30, CYAN, 0.85
    )

    show_text(
        canvas,
        "Session: " + session.get_time_text(),
        x, 60
    )

    show_text(
        canvas,
        status,
        x, 90,
        GREEN if monitoring and score == 100
        else ORANGE
    )

    score_text = (
        f"Current score: {score}%"
        if monitoring
        else "Current score: Suspended"
    )

    show_text(
        canvas,
        score_text,
        x, 120
    )

    show_text(
        canvas,
        f"Average score: {average_score:.1f}%",
        x, 145, CYAN
    )

    cv2.line(
        canvas,
        (x, 160),
        (w + 425, 160),
        WHITE, 1
    )

    show_text(
        canvas,
        f"Pomodoro: {timer.mode}",
        x, 190, CYAN
    )

    show_text(
        canvas,
        timer.get_time_text(),
        x, 240,
        GREEN if monitoring else ORANGE,
        1.4
    )

    show_text(
        canvas,
        "RUNNING" if timer.running else "PAUSED",
        x + 180, 235,
        GREEN if timer.running else ORANGE
    )

    progress = timer.get_progress()

    cv2.rectangle(
        canvas,
        (x, 255),
        (x + 390, 270),
        WHITE, 1
    )

    cv2.rectangle(
        canvas,
        (x, 255),
        (x + int(390 * progress / 100), 270),
        GREEN, -1
    )

    show_text(
        canvas,
        f"Completed Pomodoros: {timer.completed_pomodoros}",
        x, 295
    )

    show_text(
        canvas,
        f"Current streak: {streak.get_current_streak()}",
        x, 325, GREEN
    )

    show_text(
        canvas,
        f"Longest streak: {streak.get_longest_streak()}",
        x, 350, GREEN
    )

    show_text(
        canvas,
        f"Focused time: {streak.get_focused_time()}",
        x, 375
    )

    show_text(
        canvas,
        f"Distracted time: {streak.get_distracted_time()}",
        x, 400
    )

    show_text(
        canvas,
        f"Focused time: {streak.get_focus_percentage():.1f}%",
        x, 425, CYAN
    )

    show_text(
        canvas,
        f"Total warnings: {session.get_total_warnings()}",
        x, 450, ORANGE
    )

    show_text(
        canvas,
        f"Break recommendations: {advisor.recommendation_count}",
        x, 475, ORANGE
    )

    if not timer.running:

        message = "Monitoring paused"

    elif timer.is_break():

        message = "Enjoy your scheduled break"

    else:

        message = advisor.recommendation

    words = message.split()

    lines = []

    line = ""

    for word in words:

        candidate = (line + " " + word).strip()

        if len(candidate) > 35:

            lines.append(line)

            line = word

        else:

            line = candidate

    if line:

        lines.append(line)

    for i, line in enumerate(lines):

        show_text(
            canvas,
            line,
            x, 505 + i * 23,
            ORANGE,
            0.52
        )

    pending = [
        name
        for name in FAST_CATEGORIES
        if warning_states[name]["active"]
        and warning_states[name]["given"]
        and not warning_states[name]["spoken"]
    ]

    if not monitoring:

        voice_status = "Voice: Suspended"

    elif not voice_ready.is_set():

        voice_status = "Voice: Initializing / unavailable"

    elif voice_lock.locked():

        voice_status = "Voice: Speaking"

    elif pending:

        voice_status = "Pending: " + ", ".join(pending)

    else:

        voice_status = "Voice: Ready"

    show_text(
        canvas,
        voice_status,
        x, 575, CYAN
    )

    show_text(
        canvas,
        f"FPS: {fps:.1f}",
        x, 605, GREEN
    )

    show_text(
        canvas,
        f"Face: {face_inference_ms:.0f}ms  "
        f"Phone: {phone_inference_ms:.0f}ms",
        x, 630, CYAN, 0.50
    )

    show_text(
        canvas,
        "P: Pause/Resume   Q: Exit",
        x, 660, GREEN
    )

    if TEST_MODE:

        show_text(
            canvas,
            "TEST MODE",
            x, 685, ORANGE
        )

    return canvas


# =================================
# START VOICE WORKER
# =================================

voice_ready.set()
print('Voice system ready!')



# =================================
# MAIN APPLICATION
# =================================

try:

    if not cap.isOpened():

        raise RuntimeError("Camera unavailable")

    face_detector = (
        mp.tasks.vision.FaceLandmarker
        .create_from_options(face_options)
    )

    phone_detector = (
        mp.tasks.vision.ObjectDetector
        .create_from_options(phone_options)
    )

    cv2.namedWindow(
        WINDOW_NAME,
        cv2.WINDOW_NORMAL
    )

    print("Both ML models loaded!")

    print("Head warning: 2 seconds")

    print("Phone warning: Immediate")

    print("Look straight during calibration.")

    print("P: Pause or resume")

    print("Q: Save and exit")

    while True:

        frame_started = time.monotonic()

        ret, frame = cap.read()

        if not ret:

            break

        frame = cv2.flip(frame, 1)

        h, w = frame.shape[:2]

        voice_candidates.clear()

        # =================================
        # POMODORO STATE
        # =================================

        if calibration.completed:

            mode_message = productivity.update_timer()

            if mode_message:

                reset_all_warnings()

                print(mode_message)

                start_voice(
                    "mode",
                    mode_message
                )

            if not productivity.is_monitoring():

                status = (
                    "PAUSED"
                    if not productivity.timer.running
                    else productivity.timer.mode
                )

                show_text(
                    frame,
                    "Monitoring suspended",
                    20, 40, ORANGE, 0.8
                )

                show_text(
                    frame,
                    status,
                    20, 80, CYAN, 0.8
                )

                dashboard = create_dashboard(
                    frame,
                    100,
                    status
                )

                cv2.imshow(
                    WINDOW_NAME,
                    dashboard
                )

                if exit_requested():

                    break

                continue

        # =================================
        # FACE MODEL INFERENCE
        # =================================

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        inference_start = time.monotonic()

        face_result = face_detector.detect(
            mp_image
        )

        face_inference_ms = (
            time.monotonic() - inference_start
        ) * 1000

        now = time.monotonic()

        # =================================
        # PERSONAL CALIBRATION
        # =================================

        if not calibration.completed:

            if face_result.face_landmarks:

                lm = face_result.face_landmarks[0]

                ear = get_ear(lm, w, h)

                head = get_head_ratio(lm)

                _, ratio = gaze_detector.detect(lm)

                pose = estimate_head_pose(lm, w, h)

                if pose is not None:

                    yaw, pitch, roll = pose

                    if ear > 0.15 and ratio is not None:

                        yaw_samples.append(yaw)

                        pitch_samples.append(pitch)

                    calibration.update(
                        ear,
                        ratio,
                        head,
                        now
                    )

                show_text(
                    frame,
                    "Look straight and sit naturally",
                    20, 70, WHITE
                )

            else:

                calibration.reset()

                yaw_samples.clear()

                pitch_samples.clear()

                show_text(
                    frame,
                    "Keep your face visible",
                    20, 70, RED
                )

            progress = calibration.progress(now)

            show_text(
                frame,
                f"Calibrating: {progress}%",
                20, 35, CYAN
            )

            bar_width = max(1, w - 40)

            cv2.rectangle(
                frame,
                (20, 100),
                (20 + bar_width, 120),
                WHITE, 2
            )

            cv2.rectangle(
                frame,
                (20, 100),
                (
                    20 + int(
                        bar_width * progress / 100
                    ),
                    120
                ),
                GREEN, -1
            )

            if calibration.completed:

                baseline_yaw = (
                    statistics.median(yaw_samples)
                    if yaw_samples else 0.0
                )

                baseline_pitch = (
                    statistics.median(pitch_samples)
                    if pitch_samples else 0.0
                )

                print(
                    "Baseline yaw:",
                    round(baseline_yaw, 2)
                )

                print(
                    "Baseline pitch:",
                    round(baseline_pitch, 2)
                )

                gaze_detector.left_threshold = (
                    calibration.gaze_left
                )

                gaze_detector.right_threshold = (
                    calibration.gaze_right
                )

                fatigue_detector.ear_threshold = (
                    calibration.ear_threshold
                )

                session.start()

                productivity.start()

                start_voice(
                    "welcome",
                    "Study session started."
                )

            cv2.imshow(
                WINDOW_NAME,
                frame
            )

            if exit_requested():

                break

            continue

        # =================================
        # PHONE MODEL INFERENCE
        # =================================

        inference_start = time.monotonic()

        phone_result = phone_detector.detect(
            mp_image
        )

        phone_inference_ms = (
            time.monotonic() - inference_start
        ) * 1000

        now = time.monotonic()

        score = 100

        status = "FOCUSED"

        fatigue_status = "UNAVAILABLE"

        penalties = []

        # =================================
        # PHONE DETECTION
        # =================================

        phone_detected = False

        phone_confidence = 0.0

        for detection in phone_result.detections:

            if not detection.categories:

                continue

            category = detection.categories[0]

            if category.category_name != "cell phone":

                continue

            phone_detected = True

            phone_confidence = max(
                phone_confidence,
                category.score
            )

            bbox = detection.bounding_box

            x = bbox.origin_x

            y = bbox.origin_y

            cv2.rectangle(
                frame,
                (x, y),
                (
                    x + bbox.width,
                    y + bbox.height
                ),
                RED, 2
            )

            show_text(
                frame,
                f"Phone: {category.score * 100:.1f}%",
                x,
                max(20, y - 10),
                RED
            )

        if phone_detected:

            last_phone_seen = now

            phone_time, _ = check_warning(
                "phone",
                True,
                now,
                PHONE_DURATION,
                session.add_phone_warning,
                "Please keep your phone aside."
            )

            penalties.append((
                30 if phone_time >= PHONE_DURATION
                else 60,
                "PHONE DETECTED"
            ))

            show_text(
                frame,
                f"Phone: {phone_confidence * 100:.1f}%",
                15, 305, RED
            )

        else:

            warning_states["phone"]["active"] = False

            if (
                last_phone_seen is None
                or now - last_phone_seen
                >= PHONE_RESET_GRACE
            ):

                reset_warning("phone")

            show_text(
                frame,
                "No phone detected",
                15, 305, GREEN
            )

        # =================================
        # FACE DETECTION
        # =================================

        if face_result.face_landmarks:

            reset_warning("face")

            lm = face_result.face_landmarks[0]

            ear = get_ear(lm, w, h)

            mar = get_mar(lm)

            # =================================
            # HEAD POSE
            # =================================

            pose = estimate_head_pose(lm, w, h)

            head_direction = "UNAVAILABLE"

            looking_away = False

            if pose is not None:

                raw_yaw, raw_pitch, roll = pose

                yaw = angle_difference(
                    raw_yaw,
                    baseline_yaw
                )

                pitch = angle_difference(
                    raw_pitch,
                    baseline_pitch
                )

                head_direction = get_head_direction(
                    yaw,
                    pitch
                )

                looking_away = (
                    head_direction != "CENTER"
                )

                show_text(
                    frame,
                    f"Yaw: {yaw:.1f} Pitch: {pitch:.1f}",
                    15, 80, CYAN
                )

            else:

                show_text(
                    frame,
                    "Head pose unavailable",
                    15, 80, ORANGE
                )

            away_time, _ = check_warning(
                "away",
                looking_away,
                now,
                AWAY_DURATION,
                session.add_away_warning,
                "Please look at your screen."
            )

            if looking_away:

                penalties.append((
                    40 if away_time >= AWAY_DURATION
                    else 60,
                    head_direction
                ))

            show_text(
                frame,
                (
                    f"SIDEWAYS: {away_time:.1f}s"
                    if looking_away
                    else head_direction
                ),
                15, 105,
                RED if looking_away
                else GREEN if head_direction == "CENTER"
                else ORANGE
            )

            # =================================
            # EYE CLOSURE
            # =================================

            eyes_closed = (
                ear < calibration.ear_threshold
            )

            eye_time, _ = check_warning(
                "eye",
                eyes_closed,
                now,
                EYE_DURATION,
                session.add_eye_warning,
                "Please open your eyes and stay focused."
            )

            if eyes_closed and eye_time >= 0.5:

                penalties.append((
                    30 if eye_time >= EYE_DURATION
                    else 50,
                    "EYES CLOSED"
                ))

            show_text(
                frame,
                f"EAR: {ear:.2f}",
                15, 30, CYAN
            )

            show_text(
                frame,
                "Eyes closed" if eyes_closed
                else "Eyes open",
                15, 55,
                RED if eyes_closed else GREEN
            )

            # =================================
            # POSSIBLE YAWNING
            # =================================

            mouth_open = mar > MAR_THRESHOLD

            yawn_time, new_yawn = check_warning(
                "yawn",
                mouth_open,
                now,
                YAWN_DURATION,
                session.add_yawn_warning,
                "Consider taking a short rest."
            )

            if new_yawn:

                fatigue_detector.add_yawn()

            if mouth_open and yawn_time >= 1:

                penalties.append((
                    50 if yawn_time >= YAWN_DURATION
                    else 70,
                    "POSSIBLE YAWN"
                    if yawn_time >= YAWN_DURATION
                    else "MOUTH OPEN"
                ))

            show_text(
                frame,
                f"MAR: {mar:.2f}",
                15, 130, CYAN
            )

            show_text(
                frame,
                "Mouth open" if mouth_open
                else "Mouth normal",
                15, 155,
                ORANGE if mouth_open else GREEN
            )

            # =================================
            # GAZE ESTIMATION
            # =================================

            if eyes_closed:

                gaze_direction = "EYES CLOSED"

            elif looking_away:

                gaze_direction = "HEAD TURNED"

            elif pose is None:

                gaze_direction = "UNAVAILABLE"

            else:

                gaze_direction, ratio = (
                    gaze_detector.detect(lm)
                )

            gaze_away = False

            gaze_time, _ = check_warning(
                "gaze",
                gaze_away,
                now,
                GAZE_DURATION,
                session.add_gaze_warning,
                "Keep your eyes on your study material."
            )

            if gaze_away:

                penalties.append((
                    40 if gaze_time >= GAZE_DURATION
                    else 65,
                    "GAZE AWAY"
                ))

            show_text(
                frame,
                f"Gaze: {gaze_direction}",
                15, 180,
                GREEN if gaze_direction == "CENTER"
                else ORANGE
            )

            for index in [468, 473]:

                if index < len(lm):

                    cv2.circle(
                        frame,
                        (
                            int(lm[index].x * w),
                            int(lm[index].y * h)
                        ),
                        3,
                        GREEN,
                        -1
                    )

            # =================================
            # FATIGUE ESTIMATION
            # =================================

            fatigue_status = fatigue_detector.update(
                ear, now
            )

            session.total_blinks = (
                fatigue_detector.blink_count
            )

            if fatigue_status != "CALIBRATING":

                session.peak_fatigue = max(
                    session.peak_fatigue,
                    fatigue_detector.fatigue_score
                )

            fatigue_high = (
                fatigue_status == "HIGH"
            )

            fatigue_time, _ = check_warning(
                "fatigue",
                fatigue_high,
                now,
                FATIGUE_DURATION,
                session.add_fatigue_warning,
                "You may be tired. Take a short break."
            )

            if (
                fatigue_high
                and fatigue_time >= FATIGUE_DURATION
            ):

                penalties.append((
                    50,
                    "HIGH FATIGUE"
                ))

            show_text(
                frame,
                f"Blinks: {session.total_blinks}",
                15, 205, WHITE
            )

            show_text(
                frame,
                f"Eye closure: {fatigue_detector.perclos:.1f}%",
                15, 230, CYAN
            )

            show_text(
                frame,
                f"Fatigue: {fatigue_status}",
                15, 255,
                RED if fatigue_high
                else GREEN if fatigue_status == "LOW"
                else ORANGE
            )

            show_text(
                frame,
                f"Fatigue score: {fatigue_detector.fatigue_score}",
                15, 280, WHITE
            )

        # =================================
        # FACE ABSENCE
        # =================================

        else:

            if warning_states["away"]["active"]:

                check_warning(
                    "away",
                    True,
                    now,
                    AWAY_DURATION,
                    session.add_away_warning,
                    "Please look at your screen."
                )

            for name in [
                "eye", "yawn",
                "gaze", "fatigue"
            ]:

                reset_warning(name)

            fatigue_detector.reset_visibility()

            hidden_time, _ = check_warning(
                "face",
                True,
                now,
                FACE_DURATION,
                session.add_face_warning,
                "Please keep your face visible."
            )

            penalties.append((
                20,
                "FACE NOT VISIBLE"
            ))

            show_text(
                frame,
                "FACE NOT DETECTED",
                15, 40, RED
            )

            show_text(
                frame,
                f"Hidden: {hidden_time:.1f}s",
                15, 70, RED
            )

        # =================================
        # FOCUS SCORING
        # =================================

        if penalties:

            score, status = min(
                penalties,
                key=lambda item: item[0]
            )

        total_score += score

        total_frames += 1

        average_score = (
            total_score / total_frames
        )

        # =================================
        # PRODUCTIVITY INTELLIGENCE
        # =================================

        recommendation = productivity.update(
            score,
            fatigue_status
        )

        if recommendation:

            voice_candidates.append((
                "smart_break",
                recommendation
            ))

        process_voice_candidates()

        # =================================
        # WARNING STATISTICS
        # =================================

        show_text(
            frame,
            f"Eyes: {session.eye_warnings}  Face: {session.face_warnings}",
            15, 340, WHITE
        )

        show_text(
            frame,
            f"Away: {session.away_warnings}  Yawn: {session.yawn_warnings}",
            15, 365, WHITE
        )

        show_text(
            frame,
            f"Phone: {session.phone_warnings}  Gaze: {session.gaze_warnings}",
            15, 390, WHITE
        )

        show_text(
            frame,
            f"Fatigue warnings: {session.fatigue_warnings}",
            15, 415, WHITE
        )

        # =================================
        # PERFORMANCE MONITORING
        # =================================

        frame_elapsed = max(
            time.monotonic() - frame_started,
            0.000001
        )

        current_fps = 1.0 / frame_elapsed

        if fps == 0:

            fps = current_fps

        else:

            fps = (
                0.85 * fps
                + 0.15 * current_fps
            )

        # =================================
        # DISPLAY AND EXIT
        # =================================

        dashboard = create_dashboard(
            frame,
            score,
            status
        )

        cv2.imshow(
            WINDOW_NAME,
            dashboard
        )

        if exit_requested():

            break


except KeyboardInterrupt:

    print("Session stopped by user")


except Exception as error:

    print("Application error:", error)

    import traceback

    traceback.print_exc()


# =================================
# SAFE SHUTDOWN
# =================================

finally:

    stop_event.set()

    reset_all_warnings()

    session.stop()

    print("Ending FocusGuard session...")

    try:

        cv2.destroyAllWindows()

        for _ in range(5):

            cv2.waitKey(1)

    except cv2.error:

        pass

    if productivity.started:

        try:

            productivity.finish()

        except Exception as error:

            print("Timeline storage error:", error)

    if total_frames > 0:

        try:

            save_session(
                session,
                average_score,
                productivity.get_statistics()
            )

        except Exception as error:

            print("Session storage error:", error)

    else:

        print("No session data to save.")

    cap.release()

    for detector in [
        face_detector,
        phone_detector
    ]:

        if detector is not None:

            try:

                detector.close()

            except Exception as error:

                print("Cleanup error:", error)


# =================================
# FINAL SESSION SUMMARY
# =================================

print("\n" + "=" * 45)

print("FOCUSGUARD SESSION SUMMARY")

print("=" * 45)

print("Duration:", session.get_time_text())

print(
    f"Average focus: {average_score:.1f}%"
)

print("Eye warnings:", session.eye_warnings)

print("Face warnings:", session.face_warnings)

print("Away warnings:", session.away_warnings)

print("Yawn warnings:", session.yawn_warnings)

print("Phone warnings:", session.phone_warnings)

print("Gaze warnings:", session.gaze_warnings)

print("Fatigue warnings:", session.fatigue_warnings)

print("Total blinks:", session.total_blinks)

print("Peak fatigue:", session.peak_fatigue)

print("Total warnings:", session.get_total_warnings())

print("\nPRODUCTIVITY STATISTICS")

for name, value in productivity.get_statistics().items():

    print(f"{name}: {value}")

print("=" * 45)

print("FocusGuard shutdown finished!")
