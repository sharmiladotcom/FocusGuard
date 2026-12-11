
# FocusGuard

### AI-Powered Intelligent Study Monitoring and Personalized Productivity Assistant

![Python](https://img.shields.io/badge/Python-3.14-blue)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-green)
![MediaPipe](https://img.shields.io/badge/MediaPipe-AI-orange)
![SQLite](https://img.shields.io/badge/SQLite-Database-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)
![Tests](https://img.shields.io/badge/Functional%20Tests-35%2F35-brightgreen)

## Overview

FocusGuard is an AI-powered desktop application designed to help
students maintain focus and improve productivity during study sessions.

It uses real-time computer vision, pretrained machine learning models,
facial landmark analysis and personalized calibration to identify
potential distractions and fatigue indicators.

The application combines intelligent monitoring, voice feedback,
productivity management and historical performance analytics into
a unified desktop system.

## Key Features

### AI-Powered Monitoring

- Real-time facial landmark detection
- Eye closure monitoring
- Face visibility detection
- Left and right head rotation detection
- Mobile phone detection
- Mouth opening and potential yawn detection
- Gaze estimation
- Fatigue estimation
- Personalized user calibration
- Asynchronous voice alerts

### Intelligent Productivity

- Pomodoro study timer
- Scheduled short and long breaks
- Smart break recommendations
- Real-time focus scoring
- Focus streak tracking
- Distraction timeline
- Personalized productivity recommendations

### Data Management and Analytics

- SQLite database integration
- CSV-based session storage
- Daily and weekly productivity statistics
- Historical study session analysis
- Focus trend visualization
- Distraction analysis
- Study duration visualization
- Development and real-session filtering

### Desktop Interface

- Interactive dashboard
- Study session management
- Session history
- Analytics and graphs
- Personalized recommendations
- Dark-themed graphical interface

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| OpenCV | Webcam processing and visualization |
| MediaPipe | Facial landmark detection |
| EfficientDet-Lite0 | Mobile phone detection |
| TensorFlow Lite | Pretrained model inference |
| NumPy | Numerical and geometric calculations |
| pyttsx3 | Text-to-speech voice feedback |
| SQLite | Persistent session storage |
| CustomTkinter | Desktop graphical interface |
| Matplotlib | Productivity visualization |
| Threading | Asynchronous voice processing |

## System Architecture

```mermaid
flowchart TD
    A[Desktop GUI] --> B[Webcam Monitoring]
    B --> C[Frame Processing]
    C --> D[Face Landmarker]
    C --> E[Object Detector]
    D --> F[Facial Landmark Analysis]
    E --> G[Phone Detection]
    F --> H[Personalized Decision Logic]
    G --> H
    H --> I[Voice Feedback]
    H --> J[Focus Scoring]
    J --> K[Productivity Controller]
    K --> L[Session Storage]
    L --> M[SQLite and CSV]
    M --> N[Analytics]
    N --> O[Graphs and Recommendations]
    O --> A
```

## Performance and Testing

The application was evaluated through 35 functional trials
on the development system.

| Feature | Successful Trials |
|---|---|
| Eye closure detection | 5/5 |
| Face covering detection | 5/5 |
| Left head rotation | 5/5 |
| Right head rotation | 5/5 |
| Mouth opening detection | 5/5 |
| Mobile phone detection | 5/5 |
| Normal studying without false warnings | 5/5 |
| Total | 35/35 |

### Observed Runtime Performance

| Metric | Observed Value |
|---|---|
| Processing speed | 10.6 FPS |
| Face inference time | 20 ms |
| Phone inference time | 70 ms |
| Functional test success rate | 100% |

These results represent functional testing under the tested
conditions and typical observed runtime measurements.
They do not represent independently validated model accuracy
or a comprehensive performance benchmark.

## Project Structure

```text
FocusGuard/
├── face.py
├── gui.py
├── calibration.py
├── gaze.py
├── fatigue.py
├── session.py
├── storage.py
├── database.py
├── migration.py
├── analytics.py
├── graphs.py
├── recommendations.py
├── productivity.py
├── pomodoro.py
├── smart_break.py
├── streak.py
├── timeline.py
├── manage_sessions.py
├── models/
├── requirements.txt
├── start_focusguard.bat
├── .gitignore
└── README.md
```

## Installation

### Prerequisites

- Windows
- Python 3.14 (development version: 3.14.2)
- Working webcam
- Git

### 1. Clone the repository

Clone this repository using its GitHub URL and open
the downloaded project directory.

### 2. Create a virtual environment

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```cmd
python -m pip install -r requirements.txt
```

### 4. Download pretrained models

Create a directory named `models`.

Download the following models:

- [MediaPipe Face Landmarker](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task)
- [EfficientDet-Lite0](https://storage.googleapis.com/mediapipe-models/object_detector/efficientdet_lite0/float32/1/efficientdet_lite0.tflite)

Save the downloaded files as:

```text
models/face_landmarker.task
models/efficientdet_lite0.tflite
```

Pretrained models are provided by their respective developers
and are not bundled with this repository.

### 5. Launch FocusGuard

```cmd
python gui.py
```

Alternatively, run `start_focusguard.bat` on Windows.

## Usage

1. Open the application.
2. Navigate to Study Session.
3. Select the appropriate session type.
4. Start monitoring.
5. Complete personal calibration while facing the camera.
6. Begin studying.
7. Press P to pause or resume monitoring.
8. Press Q to save the session and exit the monitoring window.
9. View session history, analytics and recommendations.

## Privacy

FocusGuard performs webcam processing locally.

The application stores numerical session statistics and
distraction events rather than webcam recordings.

Personal databases, session records and generated reports
are excluded from the public repository.

## Limitations

- Performance depends on hardware and lighting conditions.
- Facial occlusion may affect landmark detection.
- Phone detection indicates visible phone presence,
  not necessarily active phone usage.
- Head direction and gaze are estimated indicators of attention.
- Focus and fatigue scores are heuristic estimates.
- Pretrained models are used rather than custom-trained models.
- The application is not a medical or diagnostic tool.

## Future Enhancements

- Improved cross-platform support
- Additional performance optimization
- Expanded evaluation across different users
- More advanced adaptive personalization
- Enhanced productivity visualizations

## Project Category

Applied Artificial Intelligence, Machine Learning,
Computer Vision and Intelligent Productivity Systems.

## Acknowledgements

This project uses pretrained models and open-source libraries
from MediaPipe, TensorFlow Lite, OpenCV and the Python ecosystem.

## Application Screenshots

### Productivity Dashboard

![Dashboard](screenshots/dashboard.png)

### Real-Time AI Monitoring

![Live Monitoring](screenshots/monitoring.png)

### Session History

![Session History](screenshots/session_history.png)

### Productivity Analytics

![Analytics](screenshots/analytics.png)

### Personalized Recommendations

![Recommendations](screenshots/recommendations.png)
