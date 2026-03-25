#!/usr/bin/env python3
# main.py — VoiceFX real-time audio pipeline entry point

import signal
import sys
import threading
import time

import numpy as np
import sounddevice as sd

import config
from audio.pipeline import AudioPipeline


# ─── Device detection ─────────────────────────────────────────────────────────

def list_devices() -> list[dict]:
    """Return sounddevice device list as a list of dicts."""
    return sd.query_devices()


def find_device(keyword: str, kind: str) -> int | None:
    """
    Find a device index by matching a substring (case-insensitive) in its name.

    Parameters
    ----------
    keyword : str
        Substring to match in device name.
    kind : str
        "input" or "output" — restricts to devices with at least 1 channel.
    """
    devices = sd.query_devices()
    channel_key = "max_input_channels" if kind == "input" else "max_output_channels"
    for i, dev in enumerate(devices):
        if keyword.lower() in dev["name"].lower() and dev[channel_key] > 0:
            return i
    return None


def auto_select_devices() -> tuple[int, int]:
    """
    Detect input (microphone) and output (BlackHole 2ch) devices.
    Falls back to system defaults if not found.
    """
    devices = sd.query_devices()
    default_in = sd.default.device[0]
    default_out = sd.default.device[1]

    print("\n── Available audio devices ──────────────────────────────────────")
    for i, dev in enumerate(devices):
        in_ch = dev["max_input_channels"]
        out_ch = dev["max_output_channels"]
        marker = ""
        if i == default_in:
            marker += " [default in]"
        if i == default_out:
            marker += " [default out]"
        print(f"  [{i:2d}] {dev['name']:<40s}  in={in_ch}  out={out_ch}{marker}")
    print("─────────────────────────────────────────────────────────────────\n")

    # Input: try keywords in priority order
    input_idx = None
    for kw in config.INPUT_DEVICE_KEYWORDS:
        input_idx = find_device(kw, "input")
        if input_idx is not None:
            break
    if input_idx is None:
        input_idx = default_in
        print(f"[WARN] Microphone not found by keyword, using default input [{input_idx}].")
    else:
        print(f"[INFO] Input  → [{input_idx}] {devices[input_idx]['name']}")

    # Output: BlackHole 2ch
    output_idx = find_device(config.OUTPUT_DEVICE_KEYWORD, "output")
    if output_idx is None:
        output_idx = default_out
        print(
            f"[WARN] '{config.OUTPUT_DEVICE_KEYWORD}' not found. "
            f"Using default output [{output_idx}]. Install BlackHole 2ch for routing."
        )
    else:
        print(f"[INFO] Output → [{output_idx}] {devices[output_idx]['name']}")

    return input_idx, output_idx


# ─── Stream ───────────────────────────────────────────────────────────────────

class RealtimePipeline:
    """Wraps sounddevice stream + AudioPipeline with a clean start/stop API."""

    def __init__(self, input_idx: int, output_idx: int):
        self.pipeline = AudioPipeline(sr=config.SAMPLE_RATE)
        self._input_idx = input_idx
        self._output_idx = output_idx
        self._stream: sd.Stream | None = None
        self._running = False
        self._meter_thread: threading.Thread | None = None

    def _callback(
        self,
        indata: np.ndarray,
        outdata: np.ndarray,
        frames: int,
        time_info,
        status: sd.CallbackFlags,
    ):
        if status:
            print(f"[STREAM] {status}", file=sys.stderr)

        processed = self.pipeline.process(indata[:, 0])

        # Write to all output channels (BlackHole 2ch → 2 channels)
        for ch in range(outdata.shape[1]):
            outdata[:, ch] = processed

    def _meter_loop(self):
        """Print a simple VU meter to stdout every ~100ms."""
        bar_len = 30
        while self._running:
            in_db = self.pipeline.input_rms_db
            out_db = self.pipeline.output_rms_db

            def db_bar(db: float) -> str:
                normalized = max(0.0, min(1.0, (db + 60.0) / 60.0))
                filled = int(normalized * bar_len)
                return "[" + "█" * filled + "·" * (bar_len - filled) + f"] {db:+6.1f} dB"

            print(f"\r  IN  {db_bar(in_db)}   OUT  {db_bar(out_db)}", end="", flush=True)
            time.sleep(0.1)
        print()  # newline on stop

    def start(self):
        devices = sd.query_devices()
        out_dev = devices[self._output_idx]
        out_channels = min(out_dev["max_output_channels"], 2)  # use up to 2 ch

        self._stream = sd.Stream(
            samplerate=config.SAMPLE_RATE,
            blocksize=config.BUFFER_SIZE,
            dtype=config.DTYPE,
            device=(self._input_idx, self._output_idx),
            channels=(config.CHANNELS, out_channels),
            callback=self._callback,
            latency="low",
        )
        self._running = True
        self._stream.start()

        self._meter_thread = threading.Thread(target=self._meter_loop, daemon=True)
        self._meter_thread.start()

        print(
            f"\n[OK] Pipeline running — {config.SAMPLE_RATE} Hz / "
            f"{config.BUFFER_SIZE} frames buffer\n"
            f"     Press Ctrl+C to stop.\n"
        )

    def stop(self):
        self._running = False
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        print("\n[INFO] Pipeline stopped.")


# ─── Entry point ──────────────────────────────────────────────────────────────

def main():
    print("╔══════════════════════════════════════════╗")
    print("║   VoiceFX — Real-time Audio Pipeline     ║")
    print("║   EQ + Compressor + Noise Gate → BH2ch   ║")
    print("╚══════════════════════════════════════════╝")

    input_idx, output_idx = auto_select_devices()

    pipeline = RealtimePipeline(input_idx, output_idx)

    # Graceful shutdown on Ctrl+C or SIGTERM
    def _shutdown(sig, frame):
        pipeline.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    pipeline.start()

    # Block main thread
    while True:
        time.sleep(1)


if __name__ == "__main__":
    main()
