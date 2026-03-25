# audio/compressor.py — Feed-forward RMS compressor with makeup gain

import numpy as np
import config


class Compressor:
    """
    Feed-forward RMS compressor.
    Attack/release are per-sample smoothing envelopes.
    """

    def __init__(self, sr: int = config.SAMPLE_RATE):
        self.sr = sr
        self.threshold_lin = 10 ** (config.COMP_THRESHOLD_DB / 20.0)
        self.ratio = config.COMP_RATIO
        self.makeup_gain = 10 ** (config.COMP_MAKEUP_GAIN_DB / 20.0)

        # Convert ms to per-sample coefficients (1st-order IIR)
        self._attack_coef = self._ms_to_coef(config.COMP_ATTACK_MS)
        self._release_coef = self._ms_to_coef(config.COMP_RELEASE_MS)

        self._env = 0.0  # running RMS envelope estimate

    def _ms_to_coef(self, ms: float) -> float:
        """Time constant → first-order IIR smoothing coefficient."""
        tau_samples = (ms / 1000.0) * self.sr
        return np.exp(-1.0 / (tau_samples + 1e-9))

    def process(self, block: np.ndarray) -> np.ndarray:
        """Process one block of mono float32 audio. Returns same shape."""
        out = np.empty_like(block)
        env = self._env

        for i, sample in enumerate(block):
            # Envelope follower on absolute value
            level = abs(sample)
            if level > env:
                env = self._attack_coef * env + (1.0 - self._attack_coef) * level
            else:
                env = self._release_coef * env + (1.0 - self._release_coef) * level

            # Gain computer: above threshold → apply ratio
            if env > self.threshold_lin:
                gain_reduction = self.threshold_lin * (env / self.threshold_lin) ** (1.0 / self.ratio) / (env + 1e-9)
            else:
                gain_reduction = 1.0

            out[i] = sample * gain_reduction * self.makeup_gain

        self._env = env
        return out

    def set_threshold_db(self, db: float):
        self.threshold_lin = 10 ** (db / 20.0)

    def set_ratio(self, ratio: float):
        self.ratio = max(1.0, ratio)

    def set_makeup_gain_db(self, db: float):
        self.makeup_gain = 10 ** (db / 20.0)
