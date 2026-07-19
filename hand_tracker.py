"""
Hand Tracking Module
Uses MediaPipe Hands to detect and track the index finger tip in real-time.
Runs in a separate thread for non-blocking webcam capture.
"""

import cv2
import math
import mediapipe as mp
import numpy as np
import threading
import time
from collections import deque


class HandTracker:
    """
    Real-time hand tracking using MediaPipe.
    Runs webcam capture in a background thread for minimal latency.
    """

    def __init__(self, screen_width: int, screen_height: int, trail_length: int = 20):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.trail_length = trail_length

        # MediaPipe setup
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.6,
            model_complexity=0,  # 0 = fastest
        )

        # State
        self.finger_pos = None          # Current (x, y) in screen coords
        self.finger_trail = deque(maxlen=trail_length)  # Recent positions
        self.hand_detected = False
        self.velocity = (0, 0)          # Finger movement speed
        self.confidence = 0.0
        self.camera_index = None

        # Thread control
        self._lock = threading.Lock()
        self._running = False
        self._thread = None
        self._cap = None

        # Frame timing
        self._last_frame_time = time.time()
        self._fps = 0

        # Smoothing
        self._smooth_pos = None
        self._smooth_alpha = 0.34  # EMA smoothing factor
        self._last_detection_time = 0.0
        self._deadzone_px = 3.5

    def start(self, camera_index: int = 0) -> bool:
        """Start webcam capture and tracking thread."""
        self._cap = cv2.VideoCapture(camera_index)
        if not self._cap.isOpened():
            return False
        self.camera_index = camera_index

        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self._cap.set(cv2.CAP_PROP_FPS, 60)
        self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce buffer for lower latency

        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        """Stop tracking and release resources."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        if self._cap:
            self._cap.release()
        self.hands.close()

    def _capture_loop(self):
        """Background thread: capture frames and run hand detection."""
        prev_x, prev_y = 0, 0

        while self._running:
            ret, frame = self._cap.read()
            if not ret:
                time.sleep(0.005)
                continue

            # Flip horizontally for mirror effect (more intuitive)
            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]

            # Convert to RGB for MediaPipe
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            results = self.hands.process(rgb)

            now = time.time()
            dt = max(now - self._last_frame_time, 0.001)
            self._last_frame_time = now

            with self._lock:
                if results.multi_hand_landmarks:
                    self.hand_detected = True
                    self._last_detection_time = now
                    hand = results.multi_hand_landmarks[0]

                    # Index finger tip = landmark 8
                    tip = hand.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
                    wrist = hand.landmark[self.mp_hands.HandLandmark.WRIST]
                    index_mcp = hand.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_MCP]
                    self.confidence = max(0.0, min(1.0, 1.0 - abs(tip.z - wrist.z) * 0.5))

                    # Raw camera coords (0-1) → screen coords
                    raw_x = max(0.0, min(1.0, tip.x)) * self.screen_width
                    raw_y = max(0.0, min(1.0, tip.y)) * self.screen_height

                    # Adaptive smoothing: steady hand gets stabilized, fast swipes stay responsive.
                    hand_span = max(0.02, abs(tip.x - index_mcp.x) + abs(tip.y - index_mcp.y))
                    adaptive_alpha = max(0.24, min(0.58, self._smooth_alpha + hand_span * 1.15))
                    if self._smooth_pos is None:
                        self._smooth_pos = (raw_x, raw_y)
                    else:
                        if math.hypot(raw_x - self._smooth_pos[0], raw_y - self._smooth_pos[1]) < self._deadzone_px:
                            raw_x, raw_y = self._smooth_pos
                        sx = adaptive_alpha * raw_x + (1 - adaptive_alpha) * self._smooth_pos[0]
                        sy = adaptive_alpha * raw_y + (1 - adaptive_alpha) * self._smooth_pos[1]
                        self._smooth_pos = (sx, sy)

                    sx, sy = self._smooth_pos

                    # Velocity (pixels per second)
                    if self.finger_pos:
                        vx = (sx - prev_x) / dt
                        vy = (sy - prev_y) / dt
                        self.velocity = (vx, vy)
                    else:
                        vx, vy = 0.0, 0.0

                    prediction = min(0.018, max(0.0, dt * 0.85))
                    screen_x = int(max(0, min(self.screen_width, sx + self.velocity[0] * prediction)))
                    screen_y = int(max(0, min(self.screen_height, sy + self.velocity[1] * prediction)))

                    prev_x, prev_y = screen_x, screen_y
                    self.finger_pos = (screen_x, screen_y)
                    self.finger_trail.append((screen_x, screen_y, now))
                    self._fps = int(0.9 * self._fps + 0.1 * (1.0 / dt)) if self._fps else int(1.0 / dt)

                else:
                    if now - self._last_detection_time > 0.12:
                        self.hand_detected = False
                        self.finger_pos = None
                        self.velocity = (0, 0)
                        self.confidence = 0.0
                        self._smooth_pos = None
                        self.finger_trail.clear()

    def get_state(self):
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

    def get_blade_segment(self):
        """
        Returns the most recent blade movement as a line segment (p1, p2).
        Used for collision detection against fruit hitboxes.
        """
        with self._lock:
            trail = list(self.finger_trail)

        if len(trail) < 2:
            return None

        # Use a short-but-forgiving segment for collisions. The rendered trail
        # stays compact, but slicing should not miss because of one uneven frame.
        recent = trail[-min(6, len(trail)):]
        p1 = (recent[0][0], recent[0][1])
        p2 = (recent[-1][0], recent[-1][1])
        return p1, p2
