"""Shared configuration and game-mode definitions."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


SCREEN_W = 1280
SCREEN_H = 720
FPS_TARGET = 144
MAX_LIVES = 3
SAVE_PATH = "save/player_stats.json"


class GameState(str, Enum):
    SPLASH = "splash"
    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    SETTINGS = "settings"
    LEADERBOARD = "leaderboard"
    STATISTICS = "statistics"
    CONTROLS = "controls"
    ABOUT = "about"
    GAME_OVER = "game_over"


class GameMode(str, Enum):
    CLASSIC = "Classic"
    ARCADE = "Arcade"
    ZEN = "Zen"
    TIME_ATTACK = "Time Attack"
    TRAINING = "Training"
    SURVIVAL = "Survival"


@dataclass(frozen=True)
class ModeRules:
    lives: int
    duration: float | None
    bombs: bool
    misses_cost_lives: bool
    spawn_scale: float
    score_scale: float


MODE_RULES: dict[GameMode, ModeRules] = {
    GameMode.CLASSIC: ModeRules(MAX_LIVES, None, True, True, 1.0, 1.0),
    GameMode.ARCADE: ModeRules(MAX_LIVES, 90.0, True, False, 1.3, 1.2),
    GameMode.ZEN: ModeRules(99, 120.0, False, False, 0.85, 0.8),
    GameMode.TIME_ATTACK: ModeRules(1, 60.0, True, False, 1.45, 1.4),
    GameMode.TRAINING: ModeRules(99, None, False, False, 0.65, 0.5),
    GameMode.SURVIVAL: ModeRules(1, None, True, True, 1.65, 1.8),
}


MENU_ITEMS = (
    "Play",
    "Settings",
    "Leaderboard",
    "Statistics",
    "Controls",
    "About",
    "Exit",
)
