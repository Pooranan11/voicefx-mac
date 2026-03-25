# VoiceFX — Real-time Audio Pipeline for macOS

Real-time voice processing pipeline: microphone → EQ + Compressor + Noise Gate → BlackHole 2ch.

```
MacBook Pro Mic
      │
      ▼
 [Noise Gate]  ← silence background noise
      │
      ▼
    [EQ]       ← low-cut 80Hz · voice boost 2.5kHz · de-esser 7.5kHz
      │
      ▼
[Compressor]   ← 4:1 ratio, −18 dB threshold
      │
      ▼
 BlackHole 2ch ← virtual audio device (route to DAW, OBS, Zoom…)
```

---

## Prerequisites

### 1. Python 3.11+

```bash
brew install python@3.11
```

### 2. BlackHole 2ch (virtual audio driver)

Download and install from the official source:

```bash
brew install blackhole-2ch
```

Or download the installer from [existential.audio/blackhole](https://existential.audio/blackhole/).

After installation, **restart your Mac** or reload the audio HAL:

```bash
sudo launchctl kickstart -k system/com.apple.audio.coreaudiod
```

Verify BlackHole appears in System Settings → Sound.

### 3. Microphone permission

macOS requires explicit permission for microphone access. The first time you run the script, a system dialog will appear. Accept it, or grant access manually in:

**System Settings → Privacy & Security → Microphone → Terminal** (or your Python interpreter).

---

## Installation

```bash
# Clone / navigate to the project directory
cd voicefx-mac

# Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## Usage

```bash
python main.py
```

At startup the script will:
1. List all audio devices with their channel counts.
2. Auto-detect the MacBook Pro microphone as input.
3. Auto-detect **BlackHole 2ch** as output.
4. Start the processing pipeline and display a live VU meter.

Press **Ctrl+C** to stop.

### Example output

```
╔══════════════════════════════════════════╗
║   VoiceFX — Real-time Audio Pipeline     ║
║   EQ + Compressor + Noise Gate → BH2ch   ║
╚══════════════════════════════════════════╝

── Available audio devices ──────────────────────────────────────
  [ 0] MacBook Pro Microphone                in=1  out=0  [default in]
  [ 1] MacBook Pro Speakers                  in=0  out=2  [default out]
  [ 2] BlackHole 2ch                         in=2  out=2
─────────────────────────────────────────────────────────────────

[INFO] Input  → [0] MacBook Pro Microphone
[INFO] Output → [2] BlackHole 2ch

[OK] Pipeline running — 48000 Hz / 512 frames buffer
     Press Ctrl+C to stop.

  IN  [████████████··················] −12.3 dB   OUT  [██████████████············] −10.1 dB
```

---

## Routing to other apps (OBS, Zoom, Logic Pro…)

After starting the pipeline, set **BlackHole 2ch** as the **microphone input** in your target application. The processed signal will be available there in real time.

For monitoring your own voice (without feedback loop), create a **Multi-Output Device** in **Audio MIDI Setup**:
1. Open **Audio MIDI Setup** (Applications → Utilities).
2. Click **+** → **Create Multi-Output Device**.
3. Check both **MacBook Pro Speakers** and **BlackHole 2ch**.
4. Set this device as your system output.

---

## Configuration

All parameters are in `config.py`:

| Parameter | Default | Description |
|---|---|---|
| `SAMPLE_RATE` | 48000 Hz | Audio sample rate |
| `BUFFER_SIZE` | 512 frames | Buffer size (~10ms latency) |
| `EQ_LOW_CUT_FREQ` | 80 Hz | High-pass cutoff (remove rumble) |
| `EQ_VOICE_BOOST_FREQ` | 2500 Hz | Voice presence boost center |
| `EQ_VOICE_BOOST_GAIN_DB` | +3 dB | Voice boost amount |
| `EQ_DE_ESSER_FREQ` | 7500 Hz | De-esser center frequency |
| `EQ_DE_ESSER_REDUCTION_DB` | 6 dB | Max de-esser attenuation |
| `COMP_THRESHOLD_DB` | −18 dB | Compressor threshold |
| `COMP_RATIO` | 4.0 | Compression ratio |
| `COMP_ATTACK_MS` | 5 ms | Compressor attack time |
| `COMP_RELEASE_MS` | 80 ms | Compressor release time |
| `COMP_MAKEUP_GAIN_DB` | +6 dB | Post-compression makeup gain |
| `GATE_THRESHOLD_DB` | −45 dB | Noise gate threshold |
| `GATE_HOLD_MS` | 80 ms | Gate hold time after signal drops |

---

## Project structure

```
voicefx-mac/
├── main.py              # Entry point, device selection, stream management
├── config.py            # All tunable parameters
├── requirements.txt
├── audio/
│   ├── pipeline.py      # DSP chain orchestrator
│   ├── eq.py            # High-pass + voice bell boost + de-esser
│   ├── compressor.py    # Feed-forward RMS compressor
│   └── gate.py          # Noise gate (attack/hold/release state machine)
└── README.md
```

---

## Troubleshooting

**`PortAudioError: Invalid device`**
BlackHole 2ch is not installed or not visible. Re-install it and restart the audio daemon.

**No microphone detected**
Grant microphone access in System Settings → Privacy & Security → Microphone.

**High latency**
Reduce `BUFFER_SIZE` in `config.py` (e.g. `256`). Values below `128` may cause audio glitches depending on your Mac model.

**Clipping / distortion**
Lower `COMP_MAKEUP_GAIN_DB` or `EQ_VOICE_BOOST_GAIN_DB` in `config.py`.
