# audio/eq.py — EQ chain: low-cut, voice presence boost, dynamic de-esser

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi, iirpeak

import config


def _highpass_sos(cutoff_hz: float, sr: int, order: int = 2):
    """Butterworth high-pass filter as second-order sections."""
    nyq = sr / 2.0
    return butter(order, cutoff_hz / nyq, btype="high", output="sos")


def _bell_sos(center_hz: float, q: float, gain_db: float, sr: int):
    """Peaking (bell) EQ as second-order sections via iirpeak."""
    nyq = sr / 2.0
    w0 = center_hz / nyq
    w0 = np.clip(w0, 1e-6, 1.0 - 1e-6)
    b, a = iirpeak(w0, q)
    # Scale b to apply gain
    lin_gain = 10 ** (gain_db / 20.0)
    b_boosted = b * lin_gain
    # Convert to SOS manually (single biquad → one SOS row)
    sos = np.array([[b_boosted[0], b_boosted[1], b_boosted[2], 1.0, a[1], a[2]]])
    return sos


class EQProcessor:
    """Three-stage EQ: high-pass → voice boost → de-esser."""

    def __init__(self, sr: int = config.SAMPLE_RATE):
        self.sr = sr

        # 1. High-pass (low-cut) filter
        self._hp_sos = _highpass_sos(config.EQ_LOW_CUT_FREQ, sr)
        self._hp_zi = sosfilt_zi(self._hp_sos)

        # 2. Voice presence bell boost
        self._bell_sos = _bell_sos(
            config.EQ_VOICE_BOOST_FREQ,
            config.EQ_VOICE_BOOST_Q,
            config.EQ_VOICE_BOOST_GAIN_DB,
            sr,
        )
        self._bell_zi = sosfilt_zi(self._bell_sos)

        # 3. De-esser band-pass detector + gain reduction
        self._de_ess_threshold = 10 ** (config.EQ_DE_ESSER_THRESHOLD_DB / 20.0)
        self._de_ess_reduction = 10 ** (-config.EQ_DE_ESSER_REDUCTION_DB / 20.0)

        # Band-pass around sibilance for detection
        nyq = sr / 2.0
        w0 = np.clip(config.EQ_DE_ESSER_FREQ / nyq, 1e-6, 1.0 - 1e-6)
        b_bp, a_bp = iirpeak(w0, config.EQ_DE_ESSER_Q)
        self._de_ess_sos = np.array([[b_bp[0], b_bp[1], b_bp[2], 1.0, a_bp[1], a_bp[2]]])
        self._de_ess_zi = sosfilt_zi(self._de_ess_sos)

        # Notch SOS for actual de-essing (same freq, negative gain)
        self._notch_sos = _bell_sos(
            config.EQ_DE_ESSER_FREQ,
            config.EQ_DE_ESSER_Q,
            -config.EQ_DE_ESSER_REDUCTION_DB,
            sr,
        )
        self._notch_zi = sosfilt_zi(self._notch_sos)

    def process(self, block: np.ndarray) -> np.ndarray:
        """Process one block of mono float32 audio. Returns same shape."""
        # 1. High-pass
        out, self._hp_zi = sosfilt(self._hp_sos, block, zi=self._hp_zi)

        # 2. Voice boost
        out, self._bell_zi = sosfilt(self._bell_sos, out, zi=self._bell_zi)

        # 3. De-esser: detect sibilance energy, apply notch proportionally
        band, self._de_ess_zi = sosfilt(self._de_ess_sos, out, zi=self._de_ess_zi)
        band_rms = float(np.sqrt(np.mean(band ** 2))) if len(band) > 0 else 0.0

        if band_rms > self._de_ess_threshold:
            # Apply notch only when sibilance exceeds threshold
            notched, self._notch_zi = sosfilt(self._notch_sos, out, zi=self._notch_zi)
            # Blend proportionally based on how much above threshold
            alpha = min(1.0, (band_rms - self._de_ess_threshold) / (self._de_ess_threshold + 1e-9))
            out = (1.0 - alpha) * out + alpha * notched
        else:
            # Still advance notch filter state without applying output
            _, self._notch_zi = sosfilt(self._notch_sos, out, zi=self._notch_zi)

        return out
