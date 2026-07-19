# Fruit Ninja CV - Neon Hand Gesture Edition

A futuristic computer-vision arcade game controlled with your webcam. Slice fruit with your index finger, avoid bombs, build combos, and chase persistent high scores across multiple game modes.

## Features

- Threaded MediaPipe hand tracking with adaptive smoothing, prediction, confidence reporting, mirrored camera input, and low-latency capture settings.
- Animated cyberpunk background with holographic grid lines, neural particles, data streams, light rings, and a glassmorphism HUD.
- Neon blade trail with glow layers, sparks, motion energy, combo flashes, screen shake, juice bursts, fruit halves, and cinematic bomb explosions.
- Six modes: Classic, Arcade, Zen, Time Attack, Training, and Survival.
- Bonus fruits: golden, frozen, and rainbow variants with different scoring and gameplay effects.
- Persistent JSON save data for high scores, total stats, best combo, achievements, and screenshot count.
- Procedural audio generated with NumPy for slice, combo, bomb, miss, game-over, and spawn sounds.
- Modern menu, settings, leaderboard, statistics, controls, about, pause, game-over, and splash screens.

## Requirements

- Python 3.11+
- `pygame`
- `mediapipe`
- `opencv-python`
- `numpy`

Install dependencies:

```bash
pip install pygame mediapipe opencv-python numpy
```

## Run

```bash
python game_engine.py
```

## Controls

- Move your index finger quickly across the camera view to slice.
- Show your hand on the menu to auto-start after a short lock.
- `Arrow Up/Down`: choose menu item.
- `Arrow Left/Right`: choose game mode.
- `Enter` or `Space`: activate menu item, start, retry, pause, or resume.
- `R`: retry after game over.
- `F12`: save a screenshot to `screenshots/`.
- `Esc`: pause, go back, or quit.

## Project Structure

- `game_engine.py` - main loop, state management, modes, HUD, menu, scoring, and persistence integration.
- `game_objects.py` - fruit, bonus fruit rendering, fruit halves, bombs, and explosions.
- `effects.py` - cyber background, glass UI helper, blade trail, particles, screen shake, and score popups.
- `hand_tracker.py` - threaded webcam and MediaPipe tracker.
- `audio.py` - procedural sound generation and playback.
- `config.py` - screen constants, states, modes, and mode rules.
- `save_manager.py` - JSON save/high-score/statistics manager.
- `save/player_stats.json` - created automatically when stats are saved.

## Notes

The game still works without a detected camera for menu navigation, but hand slicing requires a webcam. If no camera is found, use the keyboard to explore menus and settings.
