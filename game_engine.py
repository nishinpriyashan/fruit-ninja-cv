"""Premium Pygame loop for Fruit Ninja CV: Hand Gesture Edition."""

from __future__ import annotations

import math
import random
import time
from pathlib import Path
from typing import Optional

import pygame

from audio import AudioSystem
from config import FPS_TARGET, MENU_ITEMS, MODE_RULES, SCREEN_H, SCREEN_W, GameMode, GameState
from effects import BladeTrail, CyberBackground, ParticleSystem, ScorePopupSystem, ScreenShake, draw_glass_panel
from game_objects import Bomb, BombExplosion, Fruit, FruitHalf
from hand_tracker import HandTracker
from save_manager import SaveManager


BOMB_CHANCE = 0.08
MIN_SPAWN_INTERVAL = 0.48
MAX_FRUITS_PER_WAVE = 5
SLICE_SPEED_THRESHOLD = 50
MISS_GRACE_SECONDS = 8.0


class FruitNinjaGame:
    """Main game application."""

    def __init__(self) -> None:
        import os
        os.environ["SDL_VIDEO_CENTERED"] = "1"
        pygame.init()
        pygame.display.set_caption("Fruit Ninja CV - Neon Hand Gesture Edition")
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.DOUBLEBUF)
        self.clock = pygame.time.Clock()
        self.background = CyberBackground(SCREEN_W, SCREEN_H)
        self.save = SaveManager()

        self._load_fonts()
        self.hand_tracker = HandTracker(SCREEN_W, SCREEN_H, trail_length=16)
        self.blade_trail = BladeTrail(max_points=14)
        self.screen_shake = ScreenShake()
        self.particles = ParticleSystem()
        self.score_popups = ScorePopupSystem()
        self.score_popups.set_font(self.font_combo)
        self.audio = AudioSystem()
        self.audio.init()

        self.fruits: list[Fruit] = []
        self.fruit_halves: list[FruitHalf] = []
        self.bombs: list[Bomb] = []
        self.explosions: list[BombExplosion] = []

        self.state = GameState.SPLASH
        self.previous_state = GameState.MENU
        self.mode = GameMode.CLASSIC
        self.menu_index = 0
        self.mode_index = 0
        self.splash_timer = 0.0
        self.transition = 0.0

        self.score = 0
        self.lives = MODE_RULES[self.mode].lives
        self.combo = 0
        self.best_combo = 0
        self.combo_timer = 0.0
        self.combo_window = 0.85
        self.sliced_count = 0
        self.missed_count = 0
        self.bombs_hit = 0
        self.critical_slices = 0
        self.bonus_fruits = 0
        self._recorded_game = False
        self._new_record = False

        self._spawn_timer = 0.0
        self._spawn_interval = 1.15
        self._difficulty = 1.0
        self._elapsed_time = 0.0
        self._slowmo_timer = 0.0
        self._flash_color: tuple[int, int, int, int] | None = None
        self._flash_timer = 0.0
        self._flash_duration = 0.0
        self._cam_ready = False
        self._cam_init_msg = "Starting camera..."
        self._auto_start_at: Optional[float] = None
        self._prev_mouse_pos: tuple[int, int] | None = None

    def _load_fonts(self) -> None:
        def font(name: str, size: int, bold: bool = False) -> pygame.font.Font:
            return pygame.font.SysFont(name, size, bold=bold)

        try:
            self.font_huge = font("Segoe UI Black", 82, True)
            self.font_big = font("Segoe UI Semibold", 54, True)
            self.font_med = font("Segoe UI Semibold", 34, True)
            self.font_combo = font("Segoe UI Semibold", 30, True)
            self.font_small = font("Segoe UI", 22)
            self.font_tiny = font("Consolas", 16)
        except Exception:
            self.font_huge = pygame.font.Font(None, 82)
            self.font_big = pygame.font.Font(None, 54)
            self.font_med = pygame.font.Font(None, 34)
            self.font_combo = pygame.font.Font(None, 30)
            self.font_small = pygame.font.Font(None, 22)
            self.font_tiny = pygame.font.Font(None, 16)

    def start_camera(self) -> bool:
        for idx in range(4):
            if self.hand_tracker.start(idx):
                self._cam_ready = True
                self._cam_init_msg = f"Camera {idx} online"
                return True
        self._cam_init_msg = "No camera found. Keyboard controls still work."
        return False

    def start_game(self) -> None:
        self.fruits.clear()
        self.fruit_halves.clear()
        self.bombs.clear()
        self.explosions.clear()
        self.particles._particles.clear()
        self.score_popups._popups.clear()
        self.blade_trail.clear()

        rules = MODE_RULES[self.mode]
        self.score = 0
        self.lives = rules.lives
        if self.mode == GameMode.CLASSIC:
            self.lives += 2
        self.combo = 0
        self.best_combo = 0
        self.combo_timer = 0.0
        self.sliced_count = 0
        self.missed_count = 0
        self.bombs_hit = 0
        self.critical_slices = 0
        self.bonus_fruits = 0
        self._recorded_game = False
        self._new_record = False
        self._spawn_timer = 0.0
        self._spawn_interval = 1.05
        self._difficulty = 1.0
        self._elapsed_time = 0.0
        self._slowmo_timer = 0.0
        self.state = GameState.PLAYING
        self.audio.play("spawn", 0.7)

    def game_over(self) -> None:
        if not self._recorded_game:
            self._new_record = self.save.record_game(
                self.mode,
                self.score,
                self.sliced_count,
                self.missed_count,
                self.bombs_hit,
                self.best_combo,
                self.critical_slices,
                self.bonus_fruits,
            )
            self._recorded_game = True
        self.audio.play("game_over")
        self.state = GameState.GAME_OVER

    def _spawn_wave(self) -> None:
        rules = MODE_RULES[self.mode]
        n = random.randint(1, min(MAX_FRUITS_PER_WAVE, 1 + int(max(0.0, self._difficulty - 0.5))))
        n = max(1, int(n * rules.spawn_scale))

        for _ in range(n):
            x = random.uniform(SCREEN_W * 0.12, SCREEN_W * 0.88)
            y = SCREEN_H + 40
            vx = random.uniform(-310, 310)
            vy = random.uniform(-820, -500) * (1 + self._difficulty * 0.045)
            can_bomb = rules.bombs and self._elapsed_time > 18

            if can_bomb and random.random() < BOMB_CHANCE + self._difficulty * 0.006:
                self.bombs.append(Bomb(x, y, vx, vy))
            else:
                bonus_roll = random.random()
                bonus = "normal"
                if bonus_roll < 0.035:
                    bonus = "rainbow"
                elif bonus_roll < 0.08:
                    bonus = "golden"
                elif bonus_roll < 0.13:
                    bonus = "frozen"
                self.fruits.append(Fruit(x, y, vx, vy, bonus_type=bonus))

        self.audio.play("spawn", 0.25)
        self._spawn_interval = max(MIN_SPAWN_INTERVAL, 1.35 - self._difficulty * 0.038) / max(1.0, rules.spawn_scale)

    def _check_slices(self, blade_p1, blade_p2, finger_vx, finger_vy) -> None:
        if not blade_p1 or not blade_p2:
            return
        blade_length = math.dist(blade_p1, blade_p2)
        speed = math.hypot(finger_vx, finger_vy)
        if blade_length > 34:
            speed = max(speed, blade_length * 8)
        if speed < SLICE_SPEED_THRESHOLD:
            return

        sliced_this_frame = 0
        for fruit in self.fruits:
            if fruit.alive and not fruit.sliced:
                hit, ipoint = fruit.intersects_blade(blade_p1, blade_p2)
                if hit and ipoint:
                    self._slice_fruit(fruit, ipoint, finger_vx, finger_vy, speed)
                    sliced_this_frame += 1

        for bomb in self.bombs:
            if bomb.alive and not bomb.sliced:
                hit, ipoint = bomb.intersects_blade(blade_p1, blade_p2)
                if hit and ipoint:
                    self._hit_bomb(bomb, ipoint)

        if sliced_this_frame:
            self.combo += sliced_this_frame
            self.best_combo = max(self.best_combo, self.combo)
            self.combo_timer = self.combo_window
            if self.combo >= 2:
                bonus = int(self.combo * 5 * MODE_RULES[self.mode].score_scale)
                self.score += bonus
                self.audio.play_combo(self.combo)
                self._trigger_flash((255, 210, 80, 45), 0.13)
            if self.combo >= 5:
                self._slowmo_timer = 0.12

    def _slice_fruit(self, fruit: Fruit, ipoint, finger_vx, finger_vy, speed: float) -> None:
        fruit.sliced = True
        fruit.alive = False
        ix, iy = ipoint

        self.sliced_count += 1
        juice_color = fruit.colors.juice
        self.particles.emit_juice(ix, iy, juice_color, 30, finger_vx * 0.55, finger_vy * 0.55)
        self.particles.emit_stars(ix, iy, 10)
        self.particles.emit_sparks(ix, iy, 10)

        self.fruit_halves.append(FruitHalf(fruit.x, fruit.y, fruit.vx + finger_vx * 0.18 - 105, fruit.vy, fruit.kind, +1))
        self.fruit_halves.append(FruitHalf(fruit.x, fruit.y, fruit.vx + finger_vx * 0.18 + 105, fruit.vy, fruit.kind, -1))

        rules = MODE_RULES[self.mode]
        points = 10
        if speed > 600:
            points += 10
            self.critical_slices += 1
            self.score_popups.add(ix, iy - 56, "CRITICAL", (100, 245, 255))
        if fruit.bonus_type == "golden":
            points += 40
            self.bonus_fruits += 1
        elif fruit.bonus_type == "frozen":
            points += 15
            self._slowmo_timer = 0.45
            self.bonus_fruits += 1
        elif fruit.bonus_type == "rainbow":
            points += 75
            self.lives = min(self._max_lives(), self.lives + 1)
            self.bonus_fruits += 1

        points = int(points * rules.score_scale)
        self.score += points
        self.score_popups.add(ix, iy - 30, f"+{points}", (255, 245, 130))
        self.screen_shake.trigger(6.0 + min(7.0, speed / 240), 0.1)
        self.audio.play_slice()

    def _hit_bomb(self, bomb: Bomb, ipoint) -> None:
        bomb.sliced = True
        bomb.alive = False
        self.bombs_hit += 1
        self.explosions.append(BombExplosion(bomb.x, bomb.y))
        self.particles.emit_explosion(ipoint[0], ipoint[1], 70)
        self.lives -= 1
        self.combo = 0
        self.screen_shake.trigger(25.0, 0.34)
        self._trigger_flash((255, 40, 0, 115), 0.42)
        self.audio.play("bomb")
        self.score_popups.add(ipoint[0], ipoint[1] - 34, "BOMB -1", (255, 80, 70))
        if self.lives <= 0:
            self.game_over()

    def _trigger_flash(self, color: tuple[int, int, int, int], duration: float) -> None:
        self._flash_color = color
        self._flash_timer = 0.0
        self._flash_duration = duration

    def _check_missed(self) -> None:
        rules = MODE_RULES[self.mode]
        for fruit in self.fruits:
            if not fruit.alive and not fruit.sliced:
                self.missed_count += 1
                self.combo = 0
                self.audio.play("miss", 0.5)
                if rules.misses_cost_lives and self._elapsed_time > MISS_GRACE_SECONDS:
                    self.lives -= 1
                    self._trigger_flash((70, 140, 255, 58), 0.2)
                    self.score_popups.add(random.randint(300, 900), SCREEN_H - 86, "MISS -1", (170, 190, 255))
                    if self.lives <= 0:
                        self.game_over()
                        return

    def update(self, dt: float) -> None:
        self.background.update(dt)
        self.transition = min(1.0, self.transition + dt * 3)

        if self.state == GameState.SPLASH:
            self.splash_timer += dt
            if self.splash_timer > 1.7:
                self.state = GameState.MENU
            return

        if self.state != GameState.PLAYING:
            return

        sim_dt = dt * (0.42 if self._slowmo_timer > 0 else 1.0)
        self._slowmo_timer = max(0.0, self._slowmo_timer - dt)
        self._elapsed_time += dt
        rules = MODE_RULES[self.mode]
        self._difficulty = 1.0 + self._elapsed_time / (44.0 if self.mode == GameMode.SURVIVAL else 58.0)

        if rules.duration is not None and self._elapsed_time >= rules.duration:
            self.game_over()
            return

        if self.combo_timer > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0:
                self.combo = 0

        self._spawn_timer += dt
        if self._spawn_timer >= self._spawn_interval:
            self._spawn_timer = 0.0
            self._spawn_wave()

        for obj in self.fruits:
            obj.update(sim_dt, SCREEN_H)
        for obj in self.fruit_halves:
            obj.update(sim_dt, SCREEN_H)
        for obj in self.bombs:
            obj.update(sim_dt, SCREEN_H)
        for obj in self.explosions:
            obj.update(dt)

        self._check_missed()
        self.fruits = [f for f in self.fruits if f.alive]
        self.fruit_halves = [h for h in self.fruit_halves if h.alive]
        self.bombs = [b for b in self.bombs if b.alive]
        self.explosions = [e for e in self.explosions if e.alive]

        self.screen_shake.update(dt)
        self.particles.update(dt)
        self.score_popups.update(dt)
        if self._flash_timer < self._flash_duration:
            self._flash_timer += dt

        state = self.hand_tracker.get_state()
        if state["pos"]:
            self.blade_trail.add_point(*state["pos"])
            segments = self.hand_tracker.get_blade_segments()
            if segments:
                for b1, b2 in segments:
                    self._check_slices(b1, b2, *state["velocity"])
        else:
            mouse_pos = pygame.mouse.get_pos()
            mouse_pressed = pygame.mouse.get_pressed()[0]
            if mouse_pressed:
                self.blade_trail.add_point(*mouse_pos)
                if self._prev_mouse_pos is not None:
                    p1 = self._prev_mouse_pos
                    p2 = mouse_pos
                    vx = (p2[0] - p1[0]) / max(dt, 0.001)
                    vy = (p2[1] - p1[1]) / max(dt, 0.001)
                    self._check_slices(p1, p2, vx, vy)
                self._prev_mouse_pos = mouse_pos
            else:
                self._prev_mouse_pos = None

    def render(self) -> None:
        ox, oy = self.screen_shake.offset
        self.background.draw(self.screen)
        if self.state == GameState.SPLASH:
            self._render_splash()
        elif self.state == GameState.MENU:
            self._render_menu()
        elif self.state == GameState.PLAYING:
            self._render_game(ox, oy)
        elif self.state == GameState.PAUSED:
            self._render_game(ox, oy)
            self._render_center_panel("PAUSED", ["Space: resume", "Esc: menu"])
        elif self.state in (GameState.SETTINGS, GameState.LEADERBOARD, GameState.STATISTICS, GameState.CONTROLS, GameState.ABOUT):
            self._render_info_screen()
        elif self.state == GameState.GAME_OVER:
            self._render_game(ox, oy)
            self._render_game_over()
        pygame.display.flip()

    def _render_game(self, ox: int, oy: int) -> None:
        layer = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        for h in self.fruit_halves:
            h.draw(layer)
        for f in self.fruits:
            f.draw(layer)
        for b in self.bombs:
            b.draw(layer)
        for e in self.explosions:
            e.draw(layer)
        self.particles.draw(layer)
        self.blade_trail.draw(layer)
        self.score_popups.draw(layer)
        self.screen.blit(layer, (ox, oy))

        if self._flash_timer < self._flash_duration and self._flash_color:
            t = 1.0 - self._flash_timer / self._flash_duration
            r, g, b, a = self._flash_color
            flash = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            flash.fill((r, g, b, int(a * t)))
            self.screen.blit(flash, (0, 0))
        self._render_hud()

    def _render_hud(self) -> None:
        draw_glass_panel(self.screen, pygame.Rect(20, 16, 280, 96))
        draw_glass_panel(self.screen, pygame.Rect(SCREEN_W // 2 - 155, 12, 310, 110), (255, 90, 220))
        draw_glass_panel(self.screen, pygame.Rect(SCREEN_W - 326, 16, 306, 126), (120, 245, 255))

        self._blit_text(f"{self.score:,}", self.font_big, (255, 255, 255), (SCREEN_W // 2, 33), center=True)
        if self.combo >= 2:
            self._blit_text(f"COMBO x{self.combo}", self.font_combo, (255, 220, 90), (SCREEN_W // 2, 86), center=True)

        for i in range(self._max_lives() if self.mode != GameMode.ZEN else 3):
            color = (255, 76, 118) if i < self.lives else (75, 48, 70)
            self._blit_text("♥", self.font_med, color, (42 + i * 42, 24))
        self._blit_text(self.mode.value.upper(), self.font_tiny, (118, 235, 255), (32, 78))
        self._blit_text(f"BEST {self.save.high_score(self.mode):,}", self.font_tiny, (255, 220, 110), (154, 78))

        state = self.hand_tracker.get_state()
        if state["detected"]:
            status = "TRACKING"
            status_color = (80, 245, 145)
        elif self._cam_ready:
            status = "NO HAND (MOUSE OK)"
            status_color = (255, 200, 90)
        else:
            status = "MOUSE MODE"
            status_color = (120, 220, 255)
        self._blit_text(status, self.font_small, status_color, (SCREEN_W - 304, 28))
        self._blit_text(f"CV {state['fps']:03d} FPS  CONF {int(state['confidence'] * 100):02d}%", self.font_tiny, (175, 220, 240), (SCREEN_W - 304, 62))
        self._blit_text(f"GAME {int(self.clock.get_fps()):03d} FPS", self.font_tiny, (175, 220, 240), (SCREEN_W - 304, 86))
        self._blit_text(f"ACC {self._accuracy():.0f}%  DIFF {self._difficulty:.1f}", self.font_tiny, (175, 220, 240), (SCREEN_W - 304, 110))

        remaining = self._remaining_time()
        if remaining is not None:
            self._blit_text(f"{remaining:02d}s", self.font_med, (255, 245, 150), (SCREEN_W // 2 + 206, 40), center=True)

        if state["pos"]:
            px, py = state["pos"]
            pygame.draw.circle(self.screen, (80, 225, 255), (px, py), 15, 2)
            pygame.draw.circle(self.screen, (255, 255, 255), (px, py), 4)

    def _render_splash(self) -> None:
        self._blit_text("NEON SLICE SYSTEM", self.font_huge, (120, 245, 255), (SCREEN_W // 2, 260), center=True)
        self._blit_text("Computer Vision Hand Gesture Edition", self.font_med, (240, 245, 255), (SCREEN_W // 2, 348), center=True)
        w = int(420 * min(1, self.splash_timer / 1.5))
        pygame.draw.rect(self.screen, (70, 235, 255), (SCREEN_W // 2 - 210, 430, w, 4), border_radius=2)

    def _render_menu(self) -> None:
        t = time.time()
        title_y = 86 + math.sin(t * 1.8) * 8
        self._blit_text("FRUIT NINJA CV", self.font_huge, (255, 255, 255), (SCREEN_W // 2, title_y), center=True)
        self._blit_text("NEON HAND GESTURE EDITION", self.font_combo, (95, 235, 255), (SCREEN_W // 2, title_y + 88), center=True)

        left = pygame.Rect(84, 208, 380, 396)
        right = pygame.Rect(SCREEN_W - 488, 208, 404, 396)
        draw_glass_panel(self.screen, left, (255, 90, 220))
        draw_glass_panel(self.screen, right, (80, 235, 255))

        for i, item in enumerate(MENU_ITEMS):
            y = left.y + 28 + i * 51
            selected = i == self.menu_index
            color = (255, 255, 255) if selected else (164, 198, 225)
            if selected:
                pygame.draw.rect(self.screen, (70, 220, 255, 48), (left.x + 22, y - 6, left.width - 44, 40), border_radius=12)
                pygame.draw.rect(self.screen, (90, 245, 255), (left.x + 22, y - 6, 4, 40), border_radius=2)
            self._blit_text(item, self.font_small, color, (left.x + 48, y))

        self._blit_text("MODE", self.font_tiny, (130, 230, 255), (right.x + 32, right.y + 28))
        modes = list(GameMode)
        for i, mode in enumerate(modes):
            y = right.y + 62 + i * 42
            selected = i == self.mode_index
            color = (255, 236, 126) if selected else (178, 205, 232)
            self._blit_text(("> " if selected else "  ") + mode.value, self.font_small, color, (right.x + 34, y))

        rules = MODE_RULES[self.mode]
        self._blit_text("SESSION", self.font_tiny, (130, 230, 255), (right.x + 32, right.y + 336))
        details = f"High {self.save.high_score(self.mode):,}  Duration {int(rules.duration) if rules.duration else '∞'}  Bombs {'ON' if rules.bombs else 'OFF'}"
        self._blit_text(details, self.font_tiny, (226, 234, 244), (right.x + 32, right.y + 365))

        prompt = self._cam_init_msg if not self._cam_ready else "Show hand, click, or press Space/Enter to start (Mouse drag also slices!)"
        self._blit_text(prompt, self.font_small, (210, 245, 255), (SCREEN_W // 2, 650), center=True)
        if self._cam_ready and self.hand_tracker.get_state()["detected"]:
            now = time.time()
            self._auto_start_at = self._auto_start_at or now
            self._blit_text("HAND LOCKED", self.font_tiny, (95, 255, 150), (SCREEN_W // 2, 682), center=True)
            if now - self._auto_start_at > 1.0:
                self.start_game()
        else:
            self._auto_start_at = None

    def _render_game_over(self) -> None:
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 132))
        self.screen.blit(overlay, (0, 0))
        lines = [
            f"Score {self.score:,}",
            f"Best Combo {self.best_combo}",
            f"Accuracy {self._accuracy():.0f}%",
            "New High Score" if self._new_record else f"High Score {self.save.high_score(self.mode):,}",
            "Show hand or press R to retry",
        ]
        self._render_center_panel("GAME OVER", lines)

    def _render_info_screen(self) -> None:
        title = self.state.value.replace("_", " ").title()
        if self.state == GameState.SETTINGS:
            lines = [
                "Graphics: Neon Ultra",
                f"FPS Limit: {FPS_TARGET}",
                "Camera: Auto select, mirrored, low-latency buffer",
                "Resolution: 1280 x 720",
                "Hand sensitivity: Adaptive",
                "Theme: Cyber glass",
            ]
        elif self.state == GameState.LEADERBOARD:
            lines = [f"{mode.value}: {self.save.high_score(mode):,}" for mode in GameMode]
        elif self.state == GameState.STATISTICS:
            stats = self.save.stats
            lines = [
                f"Games Played: {stats['games_played']}",
                f"Total Score: {stats['total_score']:,}",
                f"Fruits Sliced: {stats['fruits_sliced']:,}",
                f"Best Combo: {stats['best_combo']}",
                f"Critical Slices: {stats['critical_slices']}",
                "Achievements: " + (", ".join(stats["achievements"]) or "None yet"),
            ]
        elif self.state == GameState.CONTROLS:
            lines = ["Index finger: slice", "Arrow keys: menu/mode", "Space: play or pause", "R: retry", "F12: screenshot", "Esc: back or quit"]
        else:
            lines = ["A computer vision arcade game built with Pygame, MediaPipe, OpenCV, and NumPy.", "Modernized with animated UI, persistent stats, multiple modes, and neon effects."]
        lines.append("Esc: back")
        self._render_center_panel(title.upper(), lines)

    def _render_center_panel(self, title: str, lines: list[str]) -> None:
        rect = pygame.Rect(SCREEN_W // 2 - 360, 150, 720, 420)
        draw_glass_panel(self.screen, rect, (90, 235, 255), (6, 12, 28, 176), 22)
        self._blit_text(title, self.font_big, (255, 255, 255), (SCREEN_W // 2, rect.y + 36), center=True)
        for i, line in enumerate(lines):
            self._blit_text(line, self.font_small, (218, 235, 248), (SCREEN_W // 2, rect.y + 126 + i * 42), center=True)

    def _blit_text(self, text: str, font: pygame.font.Font, color, pos, center: bool = False) -> None:
        surf = font.render(str(text), True, color)
        rect = surf.get_rect()
        rect.center = pos if center else rect.center
        if not center:
            rect.topleft = pos
        self.screen.blit(surf, rect)

    def _remaining_time(self) -> Optional[int]:
        duration = MODE_RULES[self.mode].duration
        if duration is None:
            return None
        return max(0, int(math.ceil(duration - self._elapsed_time)))

    def _max_lives(self) -> int:
        base = MODE_RULES[self.mode].lives
        return base + 2 if self.mode == GameMode.CLASSIC else base

    def _accuracy(self) -> float:
        total = self.sliced_count + self.missed_count
        return 100.0 if total == 0 else (self.sliced_count / total) * 100.0

    def _take_screenshot(self) -> None:
        Path("screenshots").mkdir(exist_ok=True)
        path = Path("screenshots") / f"fruit_ninja_cv_{time.strftime('%Y%m%d_%H%M%S')}.png"
        pygame.image.save(self.screen, path)
        self.save.increment_screenshots()
        self.score_popups.add(SCREEN_W - 190, SCREEN_H - 80, "SCREENSHOT", (120, 240, 255))

    def handle_keydown(self, key: int) -> bool:
        if self.state == GameState.SPLASH:
            self.state = GameState.MENU
            return True

        modes = list(GameMode)
        if key == pygame.K_ESCAPE:
            if self.state == GameState.PLAYING:
                self.state = GameState.PAUSED
                return True
            elif self.state == GameState.PAUSED:
                self.state = GameState.MENU
                return True
            elif self.state in (GameState.SETTINGS, GameState.LEADERBOARD, GameState.STATISTICS, GameState.CONTROLS, GameState.ABOUT):
                self.state = GameState.MENU
                return True
            elif self.state == GameState.GAME_OVER:
                self.state = GameState.MENU
                return True
            elif self.state == GameState.MENU:
                return True
        elif key == pygame.K_F12:
            self._take_screenshot()
        elif key in (pygame.K_SPACE, pygame.K_RETURN):
            if self.state in (GameState.MENU, GameState.GAME_OVER):
                if self.state == GameState.MENU:
                    self._activate_menu_item()
                else:
                    self.start_game()
            elif self.state == GameState.PLAYING:
                self.state = GameState.PAUSED
            elif self.state == GameState.PAUSED:
                self.state = GameState.PLAYING
        elif key == pygame.K_r and self.state == GameState.GAME_OVER:
            self.start_game()
        elif self.state == GameState.MENU:
            if key == pygame.K_DOWN:
                self.menu_index = (self.menu_index + 1) % len(MENU_ITEMS)
            elif key == pygame.K_UP:
                self.menu_index = (self.menu_index - 1) % len(MENU_ITEMS)
            elif key == pygame.K_RIGHT:
                self.mode_index = (self.mode_index + 1) % len(modes)
                self.mode = modes[self.mode_index]
            elif key == pygame.K_LEFT:
                self.mode_index = (self.mode_index - 1) % len(modes)
                self.mode = modes[self.mode_index]
        return True

    def _activate_menu_item(self) -> None:
        item = MENU_ITEMS[self.menu_index]
        if item == "Play":
            self.start_game()
        elif item == "Exit":
            pygame.event.post(pygame.event.Event(pygame.QUIT))
        else:
            self.state = GameState(item.lower())

    def run(self) -> None:
        print("[Game] Starting Fruit Ninja CV...")
        self.start_camera()
        print(f"[Game] Status: {self._cam_init_msg}")
        print("[Game] Controls: Swipe index finger in front of camera, or Click & Drag with mouse!")
        print("[Game] Menu: Press Space / Enter or Click 'Play' to start.")
        running = True
        while running:
            dt = min(self.clock.tick(FPS_TARGET) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    running = self.handle_keydown(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.state == GameState.SPLASH:
                        self.state = GameState.MENU
                    elif self.state == GameState.MENU:
                        mx, my = event.pos
                        left = pygame.Rect(84, 208, 380, 396)
                        if left.collidepoint(mx, my):
                            idx = (my - (left.y + 28)) // 51
                            if 0 <= idx < len(MENU_ITEMS):
                                self.menu_index = idx
                                self._activate_menu_item()
                    elif self.state == GameState.GAME_OVER:
                        self.start_game()
                    elif self.state in (GameState.SETTINGS, GameState.LEADERBOARD, GameState.STATISTICS, GameState.CONTROLS, GameState.ABOUT):
                        self.state = GameState.MENU
            self.update(dt)
            self.render()

        self.hand_tracker.stop()
        pygame.quit()
        print("[Game] Bye!")


if __name__ == "__main__":
    FruitNinjaGame().run()
