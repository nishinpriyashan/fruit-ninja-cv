"""Persistent player statistics and high-score storage."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config import GameMode, SAVE_PATH


DEFAULT_STATS: dict[str, Any] = {
    "high_scores": {mode.value: 0 for mode in GameMode},
    "total_score": 0,
    "games_played": 0,
    "fruits_sliced": 0,
    "fruits_missed": 0,
    "bombs_hit": 0,
    "best_combo": 0,
    "critical_slices": 0,
    "bonus_fruits": 0,
    "screenshots": 0,
    "achievements": [],
}


class SaveManager:
    """Tiny JSON persistence layer with defensive loading."""

    def __init__(self, path: str = SAVE_PATH) -> None:
        self.path = Path(path)
        self.stats = self._load()

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return json.loads(json.dumps(DEFAULT_STATS))
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return json.loads(json.dumps(DEFAULT_STATS))

        merged = json.loads(json.dumps(DEFAULT_STATS))
        for key, value in loaded.items():
            if key == "high_scores" and isinstance(value, dict):
                merged[key].update(value)
            else:
                merged[key] = value
        return merged

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.stats, indent=2), encoding="utf-8")

    def high_score(self, mode: GameMode) -> int:
        return int(self.stats["high_scores"].get(mode.value, 0))

    def record_game(
        self,
        mode: GameMode,
        score: int,
        sliced: int,
        missed: int,
        bombs_hit: int,
        best_combo: int,
        critical_slices: int,
        bonus_fruits: int,
    ) -> bool:
        self.stats["games_played"] += 1
        self.stats["total_score"] += score
        self.stats["fruits_sliced"] += sliced
        self.stats["fruits_missed"] += missed
        self.stats["bombs_hit"] += bombs_hit
        self.stats["critical_slices"] += critical_slices
        self.stats["bonus_fruits"] += bonus_fruits
        self.stats["best_combo"] = max(self.stats["best_combo"], best_combo)

        previous = self.high_score(mode)
        is_record = score > previous
        if is_record:
            self.stats["high_scores"][mode.value] = score
        self._unlock_achievements()
        self.save()
        return is_record

    def increment_screenshots(self) -> None:
        self.stats["screenshots"] += 1
        self.save()

    def _unlock_achievements(self) -> None:
        earned = set(self.stats.get("achievements", []))
        checks = {
            "First Slice": self.stats["fruits_sliced"] >= 1,
            "Combo Pilot": self.stats["best_combo"] >= 5,
            "Neon Storm": self.stats["total_score"] >= 5000,
            "Bombproof": self.stats["games_played"] >= 5 and self.stats["bombs_hit"] == 0,
        }
        for name, passed in checks.items():
            if passed:
                earned.add(name)
        self.stats["achievements"] = sorted(earned)
