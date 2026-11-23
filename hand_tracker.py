"""
Hand Tracking Module
Uses MediaPipe Hands to detect and track the index finger tip in real-time.
Features:
- One Euro Filter (1€) for jitter-free stillness and zero-lag responsiveness.
- Ergonomic active play zone mapping to eliminate arm and shoulder fatigue.
- Resilient motion-blur tracking continuity.
- High-efficiency background capture thread.
Supports both MediaPipe Tasks API (v0.10.x+) and legacy solutions API.
"""

from __future__ import annotations

import math
import os
import sys
import tempfile
import threading
import time
from collections import deque
from pathlib import Path
from typing import Optional, Tuple

os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "matplotlib"))
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

import cv2
import mediapipe as mp
import numpy as np


class OneEuroFilter:
    """
    1€ Filter (Casiez et al., 2012).
    Dynamically balances heavy jitter smoothing at low speeds with instant,
    lag-free response during rapid swipes.
    """

    def __init__(
        self,
        t0: float,
        x0: float,
        dx0: float = 0.0,
        min_cutoff: float = 1.2,
        beta: float = 0.015,
        d_cutoff: float = 1.0,
    ) -> None:
        self.min_cutoff = float(min_cutoff)
        self.beta = float(beta)
        self.d_cutoff = float(d_cutoff)
        self.x_prev = float(x0)
        self.dx_prev = float(dx0)
        self.t_prev = float(t0)

    def _alpha(self, rate: float, cutoff: float) -> float:
        tau = 1.0 / (2.0 * math.pi * cutoff)
        te = 1.0 / rate if rate > 0 else 0.016
        return 1.0 / (1.0 + tau / te)

    def filter(self, t: float, x: float) -> tuple[float, float]:
        """Filters input x at time t. Returns (filtered_x, velocity_dx)."""
        dt = max(t - self.t_prev, 0.001)
        rate = 1.0 / dt

        # Estimate derivative (speed) with low-pass filter
        dx = (x - self.x_prev) / dt
        a_d = self._alpha(rate, self.d_cutoff)
        edx = self.dx_prev + a_d * (dx - self.dx_prev)

        # Dynamic cutoff frequency based on movement speed
        cutoff = self.min_cutoff + self.beta * abs(edx)
        a = self._alpha(rate, cutoff)
        x_filtered = self.x_prev + a * (x - self.x_prev)

        self.x_prev = x_filtered
        self.dx_prev = edx
        self.t_prev = t
        return x_filtered, edx


class PointFilter2D:
    """Coupled 2D One-Euro Filter for screen coordinates."""

    def __init__(self, min_cutoff: float = 1.2, beta: float = 0.018) -> None:
        self.fx: Optional[OneEuroFilter] = None
        self.fy: Optional[OneEuroFilter] = None
        self.min_cutoff = min_cutoff
        self.beta = beta

    def filter(self, t: float, x: float, y: float) -> tuple[float, float, float, float]:
        """Returns (filtered_x, filtered_y, vx, vy)."""
        if self.fx is None or self.fy is None:
            self.fx = OneEuroFilter(t, x, min_cutoff=self.min_cutoff, beta=self.beta)
            self.fy = OneEuroFilter(t, y, min_cutoff=self.min_cutoff, beta=self.beta)
            return x, y, 0.0, 0.0

        fx, vx = self.fx.filter(t, x)
        fy, vy = self.fy.filter(t, y)
        return fx, fy, vx, vy

    def reset(self) -> None:
        self.fx = None
        self.fy = None


def _resolve_model_path() -> Optional[str]:
    """Locate the hand_landmarker.task model file or download it if absent."""
    base_dir = Path(__file__).resolve().parent
    candidates = [
        base_dir / "hand_landmarker.task",
        base_dir / "assets" / "hand_landmarker.task",
        Path.cwd() / "hand_landmarker.task",
        Path.cwd() / "assets" / "hand_landmarker.task",
    ]
    for c in candidates:
        if c.is_file() and c.stat().st_size > 100000:
            return str(c)

    target = base_dir / "assets" / "hand_landmarker.task"
    try:
        import urllib.request
        target.parent.mkdir(parents=True, exist_ok=True)
        url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
        print(f"[HandTracker] Downloading MediaPipe model to {target}...")
        urllib.request.urlretrieve(url, str(target))
        if target.is_file() and target.stat().st_size > 100000:
            return str(target)
    except Exception as e:
        print(f"[HandTracker] Could not download MediaPipe hand landmarker model: {e}")

    return None


class HandTracker:
    """
    Real-time hand tracking using MediaPipe.
    Runs webcam capture in a background thread for minimal latency.
    """

    # Ergonomic active play zone inside camera frame (normalized 0.0 to 1.0)
    # Allows players to reach the entire screen with comfortable, natural arm gestures
    ZONE_LEFT = 0.08
    ZONE_RIGHT = 0.92
    ZONE_TOP = 0.08
    ZONE_BOTTOM = 0.88

    def __init__(self, screen_width: int, screen_height: int, trail_length: int = 20) -> None:
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.trail_length = trail_length

        # State
        self.finger_pos: Optional[tuple[int, int]] = None
        self.finger_trail: deque[tuple[int, int, float]] = deque(maxlen=trail_length)
        self.hand_detected = False
        self.velocity = (0.0, 0.0)
        self.confidence = 0.0
        self.camera_index: Optional[int] = None

        # Thread control
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._cap: Optional[cv2.VideoCapture] = None

        # Timing and filters
        self._last_frame_time = time.time()
        self._last_detection_time = 0.0
        self._fps = 0
        self._filter = PointFilter2D(min_cutoff=1.2, beta=0.016)

        # MediaPipe initialization
        self._use_tasks_api = not (hasattr(mp, "solutions") and hasattr(mp.solutions, "hands"))
        self.mp_hands = None
        self.hands = None
        self.landmarker = None

        if not self._use_tasks_api:
            try:
                self.mp_hands = mp.solutions.hands
                self.hands = self.mp_hands.Hands(
                    static_image_mode=False,
                    max_num_hands=1,
                    min_detection_confidence=0.55,
                    min_tracking_confidence=0.5,
                    model_complexity=0,
                )
            except Exception as e:
                print(f"[HandTracker] Legacy MediaPipe solutions init failed: {e}")
                self._use_tasks_api = True

        if self._use_tasks_api:
            model_path = _resolve_model_path()
            if model_path:
                try:
                    from mediapipe.tasks import python as mp_python
                    from mediapipe.tasks.python import vision as mp_vision

                    base_options = mp_python.BaseOptions(model_asset_path=model_path)
                    options = mp_vision.HandLandmarkerOptions(
                        base_options=base_options,
                        num_hands=1,
                        min_hand_detection_confidence=0.35,
                        min_tracking_confidence=0.35,
                        running_mode=mp_vision.RunningMode.IMAGE,
                    )
                    self.landmarker = mp_vision.HandLandmarker.create_from_options(options)
                except Exception as e:
                    print(f"[HandTracker] MediaPipe Tasks HandLandmarker init failed: {e}")

    def start(self, camera_index: int = 0) -> bool:
        """Start webcam capture and tracking thread."""
        backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY] if sys.platform.startswith("win") else [cv2.CAP_ANY]
        self._cap = None
        for backend in backends:
            try:
                cap = cv2.VideoCapture(camera_index, backend)
                if cap and cap.isOpened():
                    # Test reading one frame to ensure camera is truly delivering images
                    ret, test_frame = cap.read()
                    if ret and test_frame is not None:
                        self._cap = cap
                        break
                    cap.release()
            except Exception:
                continue

        if not self._cap or not self._cap.isOpened():
            return False
        self.camera_index = camera_index

        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self._cap.set(cv2.CAP_PROP_FPS, 60)
        self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        """Stop tracking and release resources."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        if self._cap:
            try:
                self._cap.release()
            except Exception:
                pass
        if self.hands is not None:
            try:
                self.hands.close()
            except Exception:
                pass
        if self.landmarker is not None:
            try:
                self.landmarker.close()
            except Exception:
                pass

    def _capture_loop(self) -> None:
        """Background thread: capture latest frames and run hand detection."""
        while self._running:
            if self._cap is None:
                break
            ret, frame = self._cap.read()
            if not ret or frame is None:
                time.sleep(0.005)
                continue

            # Mirror view for natural interaction
            frame = cv2.flip(frame, 1)

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            now = time.time()
            dt = max(now - self._last_frame_time, 0.001)
            self._last_frame_time = now

            landmarks_found = False
            tip_x, tip_y, tip_z = 0.0, 0.0, 0.0
            wrist_z = 0.0

            if self._use_tasks_api and self.landmarker is not None:
                try:
                    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                    results = self.landmarker.detect(mp_image)
                    if results and results.hand_landmarks and len(results.hand_landmarks) > 0:
                        hand = results.hand_landmarks[0]
                        # Landmark 8: Index finger tip, Landmark 0: Wrist
                        tip = hand[8]
                        wrist = hand[0]
                        tip_x, tip_y, tip_z = tip.x, tip.y, tip.z
                        wrist_z = wrist.z
                        landmarks_found = True
                except Exception:
                    pass
            elif not self._use_tasks_api and self.hands is not None:
                try:
                    rgb.flags.writeable = False
                    results = self.hands.process(rgb)
                    if results and results.multi_hand_landmarks and len(results.multi_hand_landmarks) > 0:
                        hand = results.multi_hand_landmarks[0]
                        tip = hand.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
                        wrist = hand.landmark[self.mp_hands.HandLandmark.WRIST]
                        tip_x, tip_y, tip_z = tip.x, tip.y, tip.z
                        wrist_z = wrist.z
                        landmarks_found = True
                except Exception:
                    pass

            with self._lock:
                if landmarks_found:
                    self.hand_detected = True
                    self._last_detection_time = now
                    self.confidence = max(0.0, min(1.0, 1.0 - abs(tip_z - wrist_z) * 0.5))

                    # Map comfortable central interaction zone to screen dimensions
                    span_x = self.ZONE_RIGHT - self.ZONE_LEFT
                    span_y = self.ZONE_BOTTOM - self.ZONE_TOP
                    norm_x = (tip_x - self.ZONE_LEFT) / span_x
                    norm_y = (tip_y - self.ZONE_TOP) / span_y
                    norm_x = max(0.0, min(1.0, norm_x))
                    norm_y = max(0.0, min(1.0, norm_y))

                    raw_x = norm_x * self.screen_width
                    raw_y = norm_y * self.screen_height

                    # 1€ Filter for silky smooth, jitter-free and lag-free position & velocity
                    screen_x, screen_y, vx, vy = self._filter.filter(now, raw_x, raw_y)
                    ix = int(max(0, min(self.screen_width, round(screen_x))))
                    iy = int(max(0, min(self.screen_height, round(screen_y))))

                    self.finger_pos = (ix, iy)
                    self.velocity = (vx, vy)
                    self.finger_trail.append((ix, iy, now))
                    self._fps = int(0.9 * self._fps + 0.1 * (1.0 / dt)) if self._fps else int(1.0 / dt)

                else:
                    # Grace period: coast with decaying velocity instead of freezing in place
                    if now - self._last_detection_time <= 0.25:
                        if self.finger_pos is not None and (abs(self.velocity[0]) > 20 or abs(self.velocity[1]) > 20):
                            decay = 0.88
                            vx = self.velocity[0] * decay
                            vy = self.velocity[1] * decay
                            cx = int(max(0, min(self.screen_width, self.finger_pos[0] + vx * dt)))
                            cy = int(max(0, min(self.screen_height, self.finger_pos[1] + vy * dt)))
                            self.finger_pos = (cx, cy)
                            self.velocity = (vx, vy)
                            self.finger_trail.append((cx, cy, now))
                    else:
                        self.hand_detected = False
                        self.finger_pos = None
                        self.velocity = (0.0, 0.0)
                        self.confidence = 0.0
                        self._filter.reset()
                        self.finger_trail.clear()

    def get_state(self) -> dict:
        """Thread-safe snapshot of current tracking state."""
        with self._lock:
            return {
                "pos": self.finger_pos,
                "trail": list(self.finger_trail),
                "detected": self.hand_detected,
                "velocity": self.velocity,
                "confidence": self.confidence,
                "fps": self._fps,
                "camera_index": self.camera_index,
            }

    def get_blade_segment(self) -> Optional[tuple[tuple[int, int], tuple[int, int]]]:
        """Returns the most recent blade movement as a line segment (p1, p2)."""
        with self._lock:
            trail = list(self.finger_trail)

        if len(trail) < 2:
            return None

        recent = trail[-min(4, len(trail)):]
        p1 = (recent[0][0], recent[0][1])
        p2 = (recent[-1][0], recent[-1][1])
        return p1, p2

    def get_blade_segments(self) -> list[tuple[tuple[int, int], tuple[int, int]]]:
        """Returns recent consecutive line segments for seamless slice coverage."""
        with self._lock:
            trail = list(self.finger_trail)

        if len(trail) < 2:
            return []

        recent = trail[-min(5, len(trail)):]
        segments = []
        for i in range(len(recent) - 1):
            segments.append(((recent[i][0], recent[i][1]), (recent[i + 1][0], recent[i + 1][1])))
        return segments
