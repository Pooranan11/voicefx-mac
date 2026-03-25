# audio/gate.py — Noise gate with attack, hold, and release stages

import numpy as np
import config


class NoiseGate:
    """
    Noise gate with three states: CLOSED → OPENING → OPEN → HOLD → CLOSING.
    Uses a per-sample envelope follower for smooth operation.
    """

    _CLOSED = 0
    _OPENING = 1
    _OPEN = 2
    _HOLD = 3
    _CLOSING = 4

    def __init__(self, sr: int = config.SAMPLE_RATE):
        self.sr = sr
        self.threshold_lin = 10 ** (config.GATE_THRESHOLD_DB / 20.0)

        self._attack_coef = self._ms_to_coef(config.GATE_ATTACK_MS)
        self._release_coef = self._ms_to_coef(config.GATE_RELEASE_MS)
        self._hold_samples = int((config.GATE_HOLD_MS / 1000.0) * sr)

        self._env = 0.0
        self._gain = 0.0          # current gate gain (0.0 = closed, 1.0 = open)
        self._state = self._CLOSED
        self._hold_counter = 0

    def _ms_to_coef(self, ms: float) -> float:
        tau_samples = (ms / 1000.0) * self.sr
        return np.exp(-1.0 / (tau_samples + 1e-9))

    def process(self, block: np.ndarray) -> np.ndarray:
        """Process one block of mono float32 audio. Returns same shape."""
        out = np.empty_like(block)
        env = self._env
        gain = self._gain
        state = self._state
        hold_counter = self._hold_counter
        threshold = self.threshold_lin

        for i, sample in enumerate(block):
            level = abs(sample)

            # Envelope follower (peak detector with release)
            if level > env:
                env = level  # instant attack on envelope
            else:
                env = self._release_coef * env + (1.0 - self._release_coef) * level

            above = env >= threshold

            if state == self._CLOSED:
                if above:
                    state = self._OPENING
                # gain stays at 0

            elif state == self._OPENING:
                gain = self._attack_coef * gain + (1.0 - self._attack_coef) * 1.0
                if gain >= 0.99:
                    gain = 1.0
                    state = self._OPEN
                if not above:
                    state = self._CLOSING

            elif state == self._OPEN:
                gain = 1.0
                if not above:
                    hold_counter = self._hold_samples
                    state = self._HOLD

            elif state == self._HOLD:
                gain = 1.0
                hold_counter -= 1
                if above:
                    state = self._OPEN
                elif hold_counter <= 0:
                    state = self._CLOSING

            elif state == self._CLOSING:
                gain = self._release_coef * gain + (1.0 - self._release_coef) * 0.0
                if gain <= 0.001:
                    gain = 0.0
                    state = self._CLOSED
                if above:
                    state = self._OPENING

            out[i] = sample * gain

        self._env = env
        self._gain = gain
        self._state = state
        self._hold_counter = hold_counter
        return out

    def set_threshold_db(self, db: float):
        self.threshold_lin = 10 ** (db / 20.0)
