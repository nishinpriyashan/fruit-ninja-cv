"""
Effects System
==============
Handles all visual effects: blade trail, particles, juice splatter,
screen shake, and score popups.

Typical usage::

    # In your game loop:
    particles = ParticleSystem()
    trail     = BladeTrail()
    shake     = ScreenShake()
    popups    = ScorePopupSystem()
    popups.set_font(pygame.font.SysFont("Arial", 28, bold=True))

    # On each frame:
    dt = clock.tick(60) / 1000.0
    trail.add_point(*pygame.mouse.get_pos())
    particles.update(dt)
    shake.update(dt)
    popups.update(dt)

    # Draw order: particles → trail → popups
    particles.draw(surface)
    trail.draw(surface)
    popups.draw(surface)
"""

from __future__ import annotations

import math
import random
import time
from collections import deque
from dataclasses import dataclass
from typing import Optional

import pygame


# ─── Constants ────────────────────────────────────────────────────────────────

# Physics
GRAVITY: float = 600.0      # px / s²
PARTICLE_DRAG: float = 0.96  # velocity multiplier per frame

# Blade trail
TRAIL_MAX_POINTS: int   = 14
TRAIL_FADE_SECS: float  = 0.085  # seconds until a trail segment is fully transparent
TRAIL_TIP_MAX_AGE: float = 0.045  # seconds the bright tip dot is visible

# Screen shake
SHAKE_DEFAULT_INTENSITY: float = 8.0   # pixels
SHAKE_DEFAULT_DURATION: float  = 0.15  # seconds


# ─── Data Structures ──────────────────────────────────────────────────────────

Color = tuple[int, int, int]


@dataclass(frozen=True)
class FruitPalette:
    """Color entries for a single fruit type."""

    body:  Color
    flesh: Color
    juice: Color


@dataclass(frozen=True)
class TrailLayer:
    """One glow layer of the blade trail."""

    width:    int
    base_rgb: Color
    max_alpha: int


# ─── Color Palettes ───────────────────────────────────────────────────────────

FRUIT_COLORS: dict[str, FruitPalette] = {
    "watermelon": FruitPalette((34, 180, 80),   (220, 50, 80),   (255, 80, 100)),
    "orange":     FruitPalette((255, 140, 20),  (255, 180, 60),  (255, 160, 30)),
    "apple":      FruitPalette((200, 30, 30),   (255, 220, 200), (255, 80, 80)),
    "lemon":      FruitPalette((255, 230, 30),  (255, 245, 100), (255, 250, 80)),
    "grape":      FruitPalette((130, 50, 200),  (180, 120, 230), (160, 80, 220)),
    "kiwi":       FruitPalette((80, 150, 40),   (140, 200, 60),  (100, 220, 60)),
    "strawberry": FruitPalette((220, 30, 60),   (255, 120, 120), (255, 60, 90)),
    "pineapple":  FruitPalette((200, 160, 20),  (255, 210, 80),  (255, 230, 60)),
}

BLADE_COLORS: tuple[Color, ...] = (
    (255, 255, 255),
    (200, 230, 255),
    (150, 200, 255),
    (100, 170, 255),
    (60,  130, 220),
)

# Ordered from outermost (widest, most transparent) to innermost (brightest core)
TRAIL_LAYERS: tuple[TrailLayer, ...] = (
    TrailLayer(width=22, base_rgb=(40,  240, 255), max_alpha=42),
    TrailLayer(width=14, base_rgb=(120, 80,  255), max_alpha=80),
    TrailLayer(width=8,  base_rgb=(80,  220, 255), max_alpha=135),
    TrailLayer(width=4,  base_rgb=(220, 250, 255), max_alpha=210),
    TrailLayer(width=2,  base_rgb=(255, 255, 255), max_alpha=255),
)


def lerp_color(a: Color, b: Color, t: float) -> Color:
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


def draw_glass_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    border_color: Color = (90, 220, 255),
    fill: tuple[int, int, int, int] = (8, 18, 34, 138),
    radius: int = 18,
) -> None:
    """Draw a frosted-glass style panel with soft borders and highlights."""
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, fill, panel.get_rect(), border_radius=radius)
    pygame.draw.rect(panel, (*border_color, 120), panel.get_rect(), 2, border_radius=radius)
    pygame.draw.line(panel, (255, 255, 255, 70), (16, 8), (rect.width - 16, 8), 1)
    surface.blit(panel, rect)


class CyberBackground:
    """Animated holographic grid, particles, data lines, and aurora glow."""

    def __init__(self, width: int, height: int, node_count: int = 86) -> None:
        self.width = width
        self.height = height
        self.nodes = [
            [
                random.uniform(0, width),
                random.uniform(0, height),
                random.uniform(-18, 18),
                random.uniform(-10, 10),
                random.uniform(1.5, 4.0),
            ]
            for _ in range(node_count)
        ]
        self.streams = [
            [random.randrange(0, width), random.uniform(-height, height), random.uniform(80, 180)]
            for _ in range(34)
        ]
        self.time = 0.0

    def update(self, dt: float) -> None:
        self.time += dt
        for node in self.nodes:
            node[0] = (node[0] + node[2] * dt) % self.width
            node[1] = (node[1] + node[3] * dt) % self.height
        for stream in self.streams:
            stream[1] += stream[2] * dt
            if stream[1] > self.height + 80:
                stream[0] = random.randrange(0, self.width)
                stream[1] = random.uniform(-240, -20)
                stream[2] = random.uniform(80, 180)

    def draw(self, surface: pygame.Surface) -> None:
        for y in range(self.height):
            t = y / self.height
            wave = 0.5 + 0.5 * math.sin(self.time * 0.7 + t * 5.0)
            color = (
                int(7 + 18 * t + 10 * wave),
                int(10 + 18 * t),
                int(28 + 54 * t + 24 * wave),
            )
            pygame.draw.line(surface, color, (0, y), (self.width, y))

        grid = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        horizon = int(self.height * 0.62)
        for x in range(0, self.width, 80):
            drift = int(math.sin(self.time + x * 0.01) * 14)
            pygame.draw.line(grid, (35, 210, 255, 38), (x + drift, horizon), (x - 220, self.height), 1)
            pygame.draw.line(grid, (150, 80, 255, 28), (x + drift, horizon), (x + 220, self.height), 1)
        for i in range(8):
            y = horizon + i * i * 7
            pygame.draw.line(grid, (60, 220, 255, max(18, 70 - i * 6)), (0, y), (self.width, y), 1)

        for x, y, speed in self.streams:
            alpha = int(50 + 40 * math.sin(self.time * 3 + x))
            pygame.draw.line(grid, (80, 245, 255, alpha), (x, int(y)), (x, int(y + 54)), 2)

        for i, a in enumerate(self.nodes):
            ax, ay = a[0], a[1]
            pygame.draw.circle(grid, (100, 230, 255, 110), (int(ax), int(ay)), int(a[4]))
            for b in self.nodes[i + 1:i + 7]:
                bx, by = b[0], b[1]
                d2 = (ax - bx) ** 2 + (ay - by) ** 2
                if d2 < 14500:
                    alpha = int(80 * (1 - d2 / 14500))
                    pygame.draw.line(grid, (130, 90, 255, alpha), (int(ax), int(ay)), (int(bx), int(by)), 1)

        pulse_r = int(130 + 35 * math.sin(self.time * 1.8))
        pygame.draw.circle(grid, (70, 200, 255, 24), (self.width // 2, horizon + 12), pulse_r, 2)
        pygame.draw.circle(grid, (180, 80, 255, 18), (self.width // 2, horizon + 12), pulse_r + 58, 2)
        surface.blit(grid, (0, 0))


# ─── Particle ─────────────────────────────────────────────────────────────────

class Particle:
    """A single juice or sparkle particle with basic physics.

    Args:
        x: Initial x position in pixels.
        y: Initial y position in pixels.
        color: RGB color tuple.
        vx: Horizontal velocity (px/s). Randomised if *None*.
        vy: Vertical velocity (px/s). Randomised if *None*.
        size: Radius in pixels. Randomised if *None*.
        lifetime: Duration in seconds. Randomised if *None*.
    """

    __slots__ = ("x", "y", "color", "vx", "vy", "size", "lifetime", "age")

    def __init__(
        self,
        x: float,
        y: float,
        color: Color,
        vx: Optional[float] = None,
        vy: Optional[float] = None,
        size: Optional[float] = None,
        lifetime: Optional[float] = None,
    ) -> None:
        self.x = x
        self.y = y
        self.color = color
        self.vx = vx if vx is not None else random.uniform(-400.0, 400.0)
        self.vy = vy if vy is not None else random.uniform(-500.0, -100.0)
        self.size = size if size is not None else random.uniform(3.0, 10.0)
        self.lifetime = lifetime if lifetime is not None else random.uniform(0.3, 0.8)
        self.age = 0.0

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def alive(self) -> bool:
        """True while the particle is still within its lifetime."""
        return self.age < self.lifetime

    @property
    def alpha_fraction(self) -> float:
        """Linear fade from 1.0 (new) to 0.0 (expired)."""
        return max(0.0, 1.0 - self.age / self.lifetime)

    # ------------------------------------------------------------------
    # Update / Draw
    # ------------------------------------------------------------------

    def update(self, dt: float) -> None:
        """Advance physics by *dt* seconds."""
        self.age += dt
        self.vy += GRAVITY * dt
        self.vx *= PARTICLE_DRAG
        self.x  += self.vx * dt
        self.y  += self.vy * dt

    def draw(self, surface: pygame.Surface) -> None:
        """Render the particle onto *surface*."""
        alpha = self.alpha_fraction
        radius = max(1, int(self.size * alpha))
        r, g, b = self.color
        pygame.draw.circle(
            surface,
            (min(255, r), min(255, g), min(255, b)),
            (int(self.x), int(self.y)),
            radius,
        )


# ─── Blade Trail ──────────────────────────────────────────────────────────────

class BladeTrail:
    """Multi-layer glowing neon trail that follows pointer/finger movement.

    Call :meth:`add_point` each frame the input device is active, then
    call :meth:`draw` to render the trail onto the game surface.

    Args:
        max_points: Maximum number of trail samples kept in the ring buffer.
    """

    def __init__(self, max_points: int = TRAIL_MAX_POINTS) -> None:
        self._points: deque[tuple[float, float, float]] = deque(maxlen=max_points)
        self._min_sample_distance = 5.0
        self._max_segment_distance = 92.0

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def add_point(self, x: float, y: float) -> None:
        """Append a new sample at *(x, y)* with the current timestamp."""
        if self._points:
            last_x, last_y, _ = self._points[-1]
            distance = math.hypot(x - last_x, y - last_y)
            if distance < self._min_sample_distance:
                return
            if distance > self._max_segment_distance:
                self._points.clear()
        self._points.append((x, y, time.monotonic()))

    def clear(self) -> None:
        """Remove all stored trail samples."""
        self._points.clear()

    def draw(self, surface: pygame.Surface) -> None:
        """Render the trail onto *surface*.

        Segments older than :data:`TRAIL_FADE_SECS` are skipped.
        """
        pts = list(self._points)
        if len(pts) < 2:
            return

        now = time.monotonic()
        count = len(pts)

        for i in range(1, count):
            p_prev = pts[i - 1]
            p_curr = pts[i]

            age = now - p_curr[2]
            trail_alpha = max(0.0, 1.0 - age / TRAIL_FADE_SECS)
            if trail_alpha <= 0.0:
                continue

            # Segments near the tip are more opaque than those near the tail.
            position_frac = i / count
            alpha = trail_alpha * position_frac

            x1, y1 = int(p_prev[0]), int(p_prev[1])
            x2, y2 = int(p_curr[0]), int(p_curr[1])

            for layer in TRAIL_LAYERS:
                r, g, b = layer.base_rgb
                color_shift = 0.5 + 0.5 * math.sin(now * 8.0 + i * 0.8)
                nr, ng, nb = lerp_color((r, g, b), (255, 70, 220), color_shift * 0.35)
                pygame.draw.line(surface, (nr, ng, nb), (x1, y1), (x2, y2), layer.width)

            if random.random() < 0.12:
                spark = random.uniform(-math.pi, math.pi)
                sx = x2 + math.cos(spark) * random.uniform(8, 24)
                sy = y2 + math.sin(spark) * random.uniform(8, 24)
                pygame.draw.line(surface, (160, 245, 255), (x2, y2), (int(sx), int(sy)), 1)

        # Bright tip dot — visible only for the most recent sample
        if pts:
            tip_x, tip_y, tip_ts = pts[-1]
            if now - tip_ts < TRAIL_TIP_MAX_AGE:
                cx, cy = int(tip_x), int(tip_y)
                pygame.draw.circle(surface, (80, 220, 255), (cx, cy), 18, 2)
                pygame.draw.circle(surface, (255, 255, 255), (cx, cy), 6)
                pygame.draw.circle(surface, (150, 210, 255), (cx, cy), 10, 2)


# ─── Screen Shake ─────────────────────────────────────────────────────────────

class ScreenShake:
    """Applies a brief randomised camera offset on successful slices.

    Example::

        shake = ScreenShake()
        shake.trigger(intensity=10.0, duration=0.2)

        # In your render loop:
        ox, oy = shake.offset
        surface.blit(game_layer, (ox, oy))
    """

    def __init__(self) -> None:
        self._intensity: float = 0.0
        self._duration:  float = 0.0
        self._elapsed:   float = 0.0

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def trigger(
        self,
        intensity: float = SHAKE_DEFAULT_INTENSITY,
        duration:  float = SHAKE_DEFAULT_DURATION,
    ) -> None:
        """Start a new shake event, replacing any current shake.

        Args:
            intensity: Maximum pixel offset at the start of the shake.
            duration:  Total duration of the shake in seconds.
        """
        self._intensity = intensity
        self._duration  = duration
        self._elapsed   = 0.0

    def update(self, dt: float) -> None:
        """Advance the shake timer by *dt* seconds."""
        if self._elapsed < self._duration:
            self._elapsed += dt

    @property
    def offset(self) -> tuple[int, int]:
        """Current (dx, dy) screen offset; ``(0, 0)`` when shake has ended."""
        if self._elapsed >= self._duration:
            return (0, 0)
        remaining = 1.0 - self._elapsed / self._duration
        intensity = self._intensity * remaining
        return (
            int(random.uniform(-intensity, intensity)),
            int(random.uniform(-intensity, intensity)),
        )


# ─── Particle System ──────────────────────────────────────────────────────────

class ParticleSystem:
    """Pool that manages all active :class:`Particle` instances.

    Emitters add particles; :meth:`update` advances and culls them;
    :meth:`draw` renders survivors each frame.
    """

    def __init__(self) -> None:
        self._particles: list[Particle] = []

    # ------------------------------------------------------------------
    # Emitters
    # ------------------------------------------------------------------

    def emit_juice(
        self,
        x: float,
        y: float,
        color: Color,
        count: int = 18,
        finger_vx: float = 0.0,
        finger_vy: float = 0.0,
    ) -> None:
        """Burst of juice droplets biased along the finger's velocity.

        Args:
            x: Slice x coordinate.
            y: Slice y coordinate.
            color: Juice color (RGB).
            count: Number of droplets to emit.
            finger_vx: Horizontal finger velocity in px/s (used for directional bias).
            finger_vy: Vertical finger velocity in px/s (used for directional bias).
        """
        for _ in range(count):
            vx = random.uniform(-300.0, 300.0) + finger_vx * 0.3
            vy = random.uniform(-400.0, -50.0) + finger_vy * 0.3
            self._particles.append(
                Particle(
                    x, y, color,
                    vx=vx,
                    vy=vy,
                    size=random.uniform(4.0, 14.0),
                    lifetime=random.uniform(0.3, 0.9),
                )
            )

    def emit_stars(self, x: float, y: float, count: int = 8) -> None:
        """Ring of white sparkle particles radiating from a slice point.

        Args:
            x: Origin x coordinate.
            y: Origin y coordinate.
            count: Number of sparkles to emit.
        """
        for _ in range(count):
            angle = random.uniform(0.0, 2.0 * math.pi)
            speed = random.uniform(100.0, 350.0)
            self._particles.append(
                Particle(
                    x, y,
                    color=(255, 255, 200),
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    size=3.0,
                    lifetime=0.4,
                )
            )

    def emit_sparks(self, x: float, y: float, count: int = 18) -> None:
        for _ in range(count):
            angle = random.uniform(0.0, 2.0 * math.pi)
            speed = random.uniform(220.0, 620.0)
            self._particles.append(
                Particle(
                    x,
                    y,
                    random.choice(((80, 240, 255), (255, 80, 220), (255, 220, 80))),
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    size=random.uniform(1.5, 4.5),
                    lifetime=random.uniform(0.18, 0.45),
                )
            )

    def emit_explosion(self, x: float, y: float, count: int = 64) -> None:
        for _ in range(count):
            angle = random.uniform(0.0, 2.0 * math.pi)
            speed = random.uniform(120.0, 760.0)
            self._particles.append(
                Particle(
                    x,
                    y,
                    random.choice(((255, 90, 20), (255, 180, 40), (95, 95, 110), (255, 240, 160))),
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    size=random.uniform(3.0, 16.0),
                    lifetime=random.uniform(0.35, 1.05),
                )
            )

    # ------------------------------------------------------------------
    # Update / Draw
    # ------------------------------------------------------------------

    def update(self, dt: float) -> None:
        """Advance and cull all particles."""
        self._particles = [p for p in self._particles if p.alive]
        for p in self._particles:
            p.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Render all live particles onto *surface*."""
        for p in self._particles:
            p.draw(surface)

    # ------------------------------------------------------------------
    # Diagnostics
    # ------------------------------------------------------------------

    @property
    def active_count(self) -> int:
        """Number of particles currently alive (useful for debug overlays)."""
        return len(self._particles)


# ─── Score Popup ──────────────────────────────────────────────────────────────

class ScorePopup:
    """A single floating score label that rises and fades out.

    Args:
        x: Initial centre x coordinate.
        y: Initial centre y coordinate.
        text: Text string to display (e.g. ``"+100"``).
        color: RGB text color.
        font: :class:`pygame.font.Font` used to render the label.
    """

    __slots__ = ("x", "y", "text", "color", "font", "age", "lifetime", "_vy")

    _LIFETIME: float = 1.0
    _INITIAL_VY: float = -120.0
    _VY_DECAY: float = 0.95

    def __init__(
        self,
        x: float,
        y: float,
        text: str,
        color: Color = (255, 255, 100),
        font: Optional[pygame.font.Font] = None,
    ) -> None:
        self.x        = x
        self.y        = y
        self.text     = text
        self.color    = color
        self.font     = font
        self.age      = 0.0
        self.lifetime = self._LIFETIME
        self._vy      = self._INITIAL_VY

    @property
    def alive(self) -> bool:
        return self.age < self.lifetime

    def update(self, dt: float) -> None:
        """Advance position and age."""
        self.age  += dt
        self.y    += self._vy * dt
        self._vy  *= self._VY_DECAY

    def draw(self, surface: pygame.Surface) -> None:
        """Render the label with alpha fade onto *surface*."""
        if self.font is None:
            return

        alpha_int = max(0, int((1.0 - self.age / self.lifetime) * 255))
        text_surf = self.font.render(self.text, True, self.color)
        text_surf.set_alpha(alpha_int)
        rect = text_surf.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(text_surf, rect)


# ─── Score Popup System ───────────────────────────────────────────────────────

class ScorePopupSystem:
    """Manages all active :class:`ScorePopup` instances.

    Example::

        hud = ScorePopupSystem()
        hud.set_font(pygame.font.SysFont("Arial", 32, bold=True))

        # On slice:
        hud.add(slice_x, slice_y, "+100", color=(255, 220, 50))

        # Each frame:
        hud.update(dt)
        hud.draw(surface)
    """

    def __init__(self) -> None:
        self._popups: list[ScorePopup] = []
        self._font: Optional[pygame.font.Font] = None

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    def set_font(self, font: pygame.font.Font) -> None:
        """Assign the font used by all subsequently created popups."""
        self._font = font

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def add(
        self,
        x: float,
        y: float,
        text: str,
        color: Color = (255, 255, 100),
    ) -> None:
        """Spawn a new floating score label at *(x, y)*."""
        self._popups.append(ScorePopup(x, y, text, color, self._font))

    def update(self, dt: float) -> None:
        """Advance and cull all popups."""
        self._popups = [p for p in self._popups if p.alive]
        for p in self._popups:
            p.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Render all live popups onto *surface*."""
        for p in self._popups:
            p.draw(surface)
