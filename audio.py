"""
Audio System
Generates all sound effects procedurally using NumPy + pygame mixer.
No external audio files required.
"""

import pygame
import numpy as np


def _make_sine(freq, duration, volume=0.5, sample_rate=44100, fade_out=True):
    """Generate a simple sine wave buffer."""
    n = int(sample_rate * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    wave = np.sin(2 * np.pi * freq * t)
    if fade_out:
        fade = np.linspace(1.0, 0.0, n)
        wave *= fade
    wave = (wave * volume * 32767).astype(np.int16)
    stereo = np.column_stack([wave, wave])
    return pygame.sndarray.make_sound(stereo)


def _make_noise_burst(duration, volume=0.4, sample_rate=44100, freq_lo=200, freq_hi=2000):
    """Band-pass filtered noise burst for 'woosh' / slice effect."""
    n = int(sample_rate * duration)
    noise = np.random.randn(n)

    # Simple bandpass via sine modulation
    t = np.linspace(0, duration, n, endpoint=False)
    carrier = np.sin(2 * np.pi * ((freq_lo + freq_hi) / 2) * t)
    wave = noise * carrier

    # Envelope: sharp attack, quick decay
    attack = int(n * 0.05)
    decay = n - attack
    env = np.concatenate([np.linspace(0, 1, attack), np.linspace(1, 0, decay)])
    wave *= env * volume

    wave = np.clip(wave, -1, 1)
    wave = (wave * 32767).astype(np.int16)
    stereo = np.column_stack([wave, wave])
    return pygame.sndarray.make_sound(stereo)


def _make_combo_chord(base_freq, duration=0.4, volume=0.45, sample_rate=44100):
    """Musical chord arpeggio for combo."""
    n = int(sample_rate * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    # Major triad
    freqs = [base_freq, base_freq * 1.26, base_freq * 1.5]
    wave = sum(np.sin(2 * np.pi * f * t) for f in freqs) / len(freqs)
    fade = np.linspace(1.0, 0.0, n) ** 0.5
    wave *= fade * volume
    wave = (wave * 32767).astype(np.int16)
    stereo = np.column_stack([wave, wave])
    return pygame.sndarray.make_sound(stereo)


def _make_bomb_explosion(duration=0.5, volume=0.6, sample_rate=44100):
    """Low thud + noise burst for bomb hit."""
    n = int(sample_rate * duration)
    t = np.linspace(0, duration, n, endpoint=False)

    # Low frequency thud
    thud_freq = 60
    thud = np.sin(2 * np.pi * thud_freq * t * (1 - t * 2))  # Pitch drop

    # Noise burst
    noise = np.random.randn(n) * 0.5

    wave = (thud + noise)
    env = np.exp(-t * 8)
    wave *= env * volume
    wave = np.clip(wave, -1, 1)
    wave = (wave * 32767).astype(np.int16)
    stereo = np.column_stack([wave, wave])
    return pygame.sndarray.make_sound(stereo)


class AudioSystem:
    """Manages all game audio."""

    def __init__(self):
        self._initialized = False
        self.sounds = {}

    def init(self):
        try:
            pygame.mixer.pre_init(44100, -16, 2, 512)
            pygame.mixer.init()
            self._build_sounds()
            self._initialized = True
        except Exception as e:
            print(f"[Audio] Init failed: {e}. Running silently.")

    def _build_sounds(self):
        # Slice sounds (multiple variants for variety)
        for i, freq in enumerate([800, 950, 700]):
            self.sounds[f"slice_{i}"] = _make_noise_burst(0.08, 0.5, freq_lo=freq - 200, freq_hi=freq + 400)

        # Combo sounds
        for i, freq in enumerate([400, 500, 630, 800]):
            self.sounds[f"combo_{i}"] = _make_combo_chord(freq, 0.35)

        # Bomb
        self.sounds["bomb"] = _make_bomb_explosion()

        # Miss (low thud)
        self.sounds["miss"] = _make_sine(120, 0.2, 0.3)

        # Game over
        self.sounds["game_over"] = _make_sine(200, 0.6, 0.5)

        # Spawn whoosh (quiet)
        self.sounds["spawn"] = _make_noise_burst(0.05, 0.15, freq_lo=300, freq_hi=1000)

    def play(self, name: str, volume: float = 1.0):
        if not self._initialized:
            return
        sound = self.sounds.get(name)
        if sound:
            try:
                sound.set_volume(volume)
                sound.play()
            except Exception:
                pass

    def play_slice(self):
        """Play random slice variant."""
        import random
        idx = random.randint(0, 2)
        self.play(f"slice_{idx}")

    def play_combo(self, level: int):
        """Play combo sound based on combo level."""
        idx = min(level - 2, 3)
        self.play(f"combo_{idx}", 0.8)

    def stop_all(self):
        if self._initialized:
            pygame.mixer.stop()