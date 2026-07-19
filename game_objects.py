"""
Game Objects
Fruits, FruitHalves, Bombs — all with physics-based movement and rendering.
"""

import pygame
import math
import random
from effects import FRUIT_COLORS


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _draw_circle_aa(surface, color, center, radius):
    """Draw anti-aliased filled circle."""
    pygame.draw.circle(surface, color, center, radius)


def segments_intersect(p1, p2, p3, p4):
    """
    Test whether line segment p1→p2 intersects p3→p4.
    Returns (True, intersection_point) or (False, None).
    """
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    x4, y4 = p4

    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 1e-10:
        return False, None

    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom

    if 0 <= t <= 1 and 0 <= u <= 1:
        ix = x1 + t * (x2 - x1)
        iy = y1 + t * (y2 - y1)
        return True, (ix, iy)
    return False, None


# ─── Fruit ────────────────────────────────────────────────────────────────────

class Fruit:
    """A spawnable fruit with physics and collision."""

    RADIUS = 38
    BONUS_TYPES = ("normal", "golden", "frozen", "rainbow")

    def __init__(self, x: float, y: float, vx: float, vy: float, kind: str = None, bonus_type: str = "normal"):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.kind = kind or random.choice(list(FRUIT_COLORS.keys()))
        self.bonus_type = bonus_type if bonus_type in self.BONUS_TYPES else "normal"
        self.colors = FRUIT_COLORS[self.kind]

        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-180, 180)   # deg/sec
        self.alive = True
        self.sliced = False
        self.radius = self.RADIUS
        self.gravity = 500.0

        # Pre-render surface
        self._surf = None
        self._build_surface()

    def _build_surface(self):
        size = self.radius * 2 + 4
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx, cy = size // 2, size // 2

        body = self.colors.body
        flesh = self.colors.flesh
        if self.bonus_type == "golden":
            body, flesh = (255, 194, 45), (255, 242, 128)
        elif self.bonus_type == "frozen":
            body, flesh = (100, 225, 255), (225, 250, 255)
        elif self.bonus_type == "rainbow":
            body, flesh = (245, 80, 210), (90, 245, 255)

        # Body
        if self.bonus_type != "normal":
            pygame.draw.circle(surf, (*body, 60), (cx, cy), self.radius + 2)
            pygame.draw.circle(surf, (255, 255, 255, 90), (cx, cy), self.radius + 1, 2)
        pygame.draw.circle(surf, body, (cx, cy), self.radius)

        # Flesh accent (inner lighter circle)
        inner_r = int(self.radius * 0.65)
        pygame.draw.circle(surf, flesh, (cx, cy), inner_r)
        if self.bonus_type == "rainbow":
            for i, col in enumerate(((255, 80, 90), (255, 220, 60), (80, 240, 140), (80, 180, 255))):
                pygame.draw.arc(surf, col, (cx - 26, cy - 26, 52, 52), i * 1.4, i * 1.4 + 1.0, 4)

        # Highlight glint
        glint_r = max(4, int(self.radius * 0.18))
        gx = cx - self.radius // 3
        gy = cy - self.radius // 3
        pygame.draw.circle(surf, (255, 255, 255, 180), (gx, gy), glint_r)

        # Outline
        pygame.draw.circle(surf, (0, 0, 0, 80), (cx, cy), self.radius, 2)

        self._surf = surf

    def update(self, dt: float, screen_height: int):
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt

        # Off-screen → dead
        if self.y > screen_height + self.radius * 2:
            self.alive = False

    def draw(self, surface: pygame.Surface):
        if not self.alive or self._surf is None:
            return

        if self.bonus_type != "normal":
            pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() * 0.012)
            glow_color = {
                "golden": (255, 210, 70),
                "frozen": (90, 230, 255),
                "rainbow": (255, 90, 230),
            }.get(self.bonus_type, (255, 255, 255))
            pygame.draw.circle(
                surface,
                glow_color,
                (int(self.x), int(self.y)),
                int(self.radius + 8 + pulse * 6),
                2,
            )
        rotated = pygame.transform.rotate(self._surf, self.angle)
        rect = rotated.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(rotated, rect)

    def get_hitbox_segments(self):
        """Return 4 line segments forming a bounding square for intersection tests."""
        r = self.radius
        cx, cy = self.x, self.y
        corners = [
            (cx - r, cy - r), (cx + r, cy - r),
            (cx + r, cy + r), (cx - r, cy + r),
        ]
        segs = [(corners[i], corners[(i + 1) % 4]) for i in range(4)]
        return segs

    def contains_point(self, px, py):
        dx = px - self.x
        dy = py - self.y
        return dx * dx + dy * dy <= self.radius * self.radius

    def intersects_blade(self, p1, p2):
        """Check if blade segment p1→p2 intersects this fruit."""
        # Fast circle check first
        # Distance from line segment to center
        cx, cy = self.x, self.y
        lx, ly = p2[0] - p1[0], p2[1] - p1[1]
        length_sq = lx * lx + ly * ly
        if length_sq == 0:
            return self.contains_point(p1[0], p1[1]), (cx, cy)

        t = max(0, min(1, ((cx - p1[0]) * lx + (cy - p1[1]) * ly) / length_sq))
        closest_x = p1[0] + t * lx
        closest_y = p1[1] + t * ly
        dx = cx - closest_x
        dy = cy - closest_y
        dist_sq = dx * dx + dy * dy

        hit_radius = self.radius + 14
        if dist_sq <= hit_radius * hit_radius:
            return True, (closest_x, closest_y)
        return False, None


# ─── Fruit Half ───────────────────────────────────────────────────────────────

class FruitHalf:
    """One half of a sliced fruit, flies away with physics."""

    def __init__(self, x, y, vx, vy, kind, side: int):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx) + random.uniform(-80, 80)
        self.vy = float(vy) + random.uniform(-150, 50)
        self.kind = kind
        self.side = side  # +1 or -1
        self.colors = FRUIT_COLORS[kind]

        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-300, 300)
        self.alive = True
        self.gravity = 500.0
        self.alpha = 255
        self.fade_start = 0.8  # seconds before fading
        self.age = 0.0
        self.lifetime = random.uniform(1.2, 1.8)

        self.radius = Fruit.RADIUS
        self._surf = None
        self._build_surface()

    def _build_surface(self):
        r = self.radius
        size = r * 2 + 4
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx, cy = size // 2, size // 2

        # Draw semi-circle clipped to top half
        pygame.draw.circle(surf, self.colors.body, (cx, cy), r)

        # Mask out bottom or top half
        if self.side > 0:
            pygame.draw.rect(surf, (0, 0, 0, 0), (0, cy, size, size))
        else:
            pygame.draw.rect(surf, (0, 0, 0, 0), (0, 0, size, cy))

        # Flesh cross-section
        cut_color = self.colors.flesh
        if self.side > 0:
            pygame.draw.ellipse(surf, cut_color, (cx - r + 4, cy - 6, (r - 4) * 2, 12))
        else:
            pygame.draw.ellipse(surf, cut_color, (cx - r + 4, cy - 6, (r - 4) * 2, 12))

        # Outline
        pygame.draw.circle(surf, (0, 0, 0, 60), (cx, cy), r, 2)

        self._surf = surf

    def update(self, dt: float, screen_height: int):
        self.age += dt
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt
        self.spin *= 0.995

        # Fade out near end of life
        if self.age > self.fade_start:
            t = (self.age - self.fade_start) / (self.lifetime - self.fade_start)
            self.alpha = int(255 * max(0, 1.0 - t))

        if self.age >= self.lifetime or self.y > screen_height + 100:
            self.alive = False

    def draw(self, surface: pygame.Surface):
        if not self.alive or self._surf is None:
            return

        surf = self._surf.copy()
        surf.set_alpha(self.alpha)
        rotated = pygame.transform.rotate(surf, self.angle)
        rect = rotated.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(rotated, rect)


# ─── Bomb ─────────────────────────────────────────────────────────────────────

class Bomb:
    """Bomb object — slicing it costs a life and triggers explosion."""

    RADIUS = 36

    def __init__(self, x: float, y: float, vx: float, vy: float):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-150, 150)
        self.alive = True
        self.sliced = False
        self.radius = self.RADIUS
        self.gravity = 480.0
        self._fuse_timer = 0.0
        self._surf = None
        self._build_surface()

    def _build_surface(self):
        r = self.radius
        size = r * 2 + 4
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx, cy = size // 2, size // 2

        # Body — dark sphere
        pygame.draw.circle(surf, (30, 30, 30), (cx, cy), r)
        pygame.draw.circle(surf, (60, 60, 60), (cx, cy), r, 3)

        # Highlight
        pygame.draw.circle(surf, (100, 100, 100), (cx - r // 3, cy - r // 3), r // 4)

        # Skull symbol (simplified)
        skull_col = (220, 40, 40)
        pygame.draw.circle(surf, skull_col, (cx, cy - 4), 10)
        pygame.draw.rect(surf, skull_col, (cx - 8, cy + 4, 16, 8))
        pygame.draw.circle(surf, (30, 30, 30), (cx - 4, cy - 2), 3)
        pygame.draw.circle(surf, (30, 30, 30), (cx + 4, cy - 2), 3)

        # Fuse
        pygame.draw.line(surf, (180, 140, 60), (cx, cy - r), (cx + 6, cy - r - 12), 3)
        pygame.draw.circle(surf, (255, 200, 60), (cx + 6, cy - r - 14), 4)

        self._surf = surf

    def update(self, dt, screen_height):
        self._fuse_timer += dt
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt
        if self.y > screen_height + self.radius * 2:
            self.alive = False

    def draw(self, surface):
        if not self.alive or self._surf is None:
            return

        # Fuse flicker
        surf = self._surf.copy()
        t = self._fuse_timer
        fuse_col = (
            int(255 * (0.5 + 0.5 * math.sin(t * 15))),
            int(100 * (0.5 + 0.5 * math.sin(t * 15))),
            0,
        )
        r = self.radius
        size = r * 2 + 4
        cx, cy = size // 2, size // 2
        pygame.draw.circle(surf, fuse_col, (cx + 6, cy - r - 14), 5)

        rotated = pygame.transform.rotate(surf, self.angle)
        rect = rotated.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(rotated, rect)

    def intersects_blade(self, p1, p2):
        cx, cy = self.x, self.y
        lx, ly = p2[0] - p1[0], p2[1] - p1[1]
        length_sq = lx * lx + ly * ly
        if length_sq == 0:
            dx, dy = cx - p1[0], cy - p1[1]
            return dx * dx + dy * dy <= self.radius * self.radius, (cx, cy)

        t = max(0, min(1, ((cx - p1[0]) * lx + (cy - p1[1]) * ly) / length_sq))
        closest_x = p1[0] + t * lx
        closest_y = p1[1] + t * ly
        dx = cx - closest_x
        dy = cy - closest_y
        if dx * dx + dy * dy <= self.radius * self.radius:
            return True, (closest_x, closest_y)
        return False, None


# ─── Explosion ────────────────────────────────────────────────────────────────

class BombExplosion:
    """Visual explosion effect when a bomb is hit."""

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.age = 0.0
        self.lifetime = 0.6
        self.alive = True

    @property
    def progress(self):
        return self.age / self.lifetime

    def update(self, dt):
        self.age += dt
        if self.age >= self.lifetime:
            self.alive = False

    def draw(self, surface):
        t = self.progress
        r = int(t * 120)
        alpha = int(255 * (1.0 - t))
        if r <= 0:
            return

        # Outer ring
        color = (255, max(0, 200 - int(t * 200)), 0)
        if r > 2:
            try:
                pygame.draw.circle(surface, color, (int(self.x), int(self.y)), r, max(2, int(10 * (1 - t))))
                pygame.draw.circle(surface, (255, 80, 40), (int(self.x), int(self.y)), int(r * 1.45), 2)
            except Exception:
                pass

        # Inner core
        inner_r = max(1, int(r * 0.5 * (1 - t)))
        if inner_r > 0:
            pygame.draw.circle(surface, (255, 255, 200), (int(self.x), int(self.y)), inner_r)
