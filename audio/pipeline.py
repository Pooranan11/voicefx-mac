# audio/pipeline.py — DSP chain: Gate → EQ → Compressor

import numpy as np

from audio.gate import NoiseGate
from audio.eq import EQProcessor
from audio.compressor import Compressor
import config


class AudioPipeline:
    """
    Full DSP chain applied in order:
      1. Noise Gate   — silence background noise
      2. EQ           — shape frequency content
      3. Compressor   — control dynamics

    All processors operate on mono float32 blocks.
    """

    def __init__(self, sr: int = config.SAMPLE_RATE):
        self.sr = sr
        self.gate = NoiseGate(sr)
        self.eq = EQProcessor(sr)
        self.compressor = Compressor(sr)

        # Output gain (linear) — master level trim
        self.output_gain: float = 1.0

        # Metering (updated each block, read from main thread)
        self.input_rms_db: float = -96.0
        self.output_rms_db: float = -96.0

    def process(self, block: np.ndarray) -> np.ndarray:
        """
        Process one block of audio.

        Parameters
        ----------
        block : np.ndarray, shape (N,) or (N, 1), dtype float32
            Raw microphone samples.

        Returns
        -------
        np.ndarray, shape (N,) dtype float32
            Processed samples, ready to be written to output device.
        """
        mono = block.flatten().astype(np.float32)

        # Input metering
        rms_in = float(np.sqrt(np.mean(mono ** 2))) if len(mono) > 0 else 0.0
        self.input_rms_db = 20.0 * np.log10(rms_in + 1e-9)

        # DSP chain
        processed = self.gate.process(mono)
        processed = self.eq.process(processed)
        processed = self.compressor.process(processed)

        # Master output gain
        processed *= self.output_gain

        # Hard clip to prevent clipping on output device
        np.clip(processed, -1.0, 1.0, out=processed)

        # Output metering
        rms_out = float(np.sqrt(np.mean(processed ** 2)))
        self.output_rms_db = 20.0 * np.log10(rms_out + 1e-9)

        return processed

    def set_output_gain_db(self, db: float):
        self.output_gain = 10 ** (db / 20.0)
