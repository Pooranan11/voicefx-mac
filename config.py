# config.py — Global parameters for the VoiceFX audio pipeline

SAMPLE_RATE = 48000       # Hz — standard for professional audio
BUFFER_SIZE = 512         # frames per buffer (~10ms latency at 48kHz)
CHANNELS = 1              # mono input (microphone)
DTYPE = "float32"

# Device name substrings for auto-detection (case-insensitive)
INPUT_DEVICE_KEYWORDS = ["pro x 2", "micro macbook pro", "macbook pro microphone", "built-in microphone", "built-in"]
OUTPUT_DEVICE_KEYWORD = "blackhole 2ch"

# ─── EQ — optimisé Logitech PRO X 2 ──────────────────────────────────────────
EQ_LOW_CUT_FREQ = 120.0         # Hz  — coupe le proximity effect du casque
EQ_VOICE_BOOST_FREQ = 3000.0    # Hz  — clarté voix (le micro est déjà chaud, boost léger)
EQ_VOICE_BOOST_Q = 1.2          # Q plus serré pour ne pas trop colorer
EQ_VOICE_BOOST_GAIN_DB = 1.5    # dB  — léger, le PRO X2 booste déjà cette zone
EQ_DE_ESSER_FREQ = 6500.0       # Hz  — sibilance typique du PRO X2
EQ_DE_ESSER_Q = 1.0
EQ_DE_ESSER_THRESHOLD_DB = -22.0  # dB
EQ_DE_ESSER_REDUCTION_DB = 5.0   # dB

# ─── Compressor — close-mic = signal stable, compression légère ───────────────
COMP_THRESHOLD_DB = -20.0  # dB  — signal fort du casque, seuil un peu plus haut
COMP_RATIO = 2.0           # 2:1 — doux, juste pour lisser les pics
COMP_ATTACK_MS = 10.0      # ms
COMP_RELEASE_MS = 120.0    # ms
COMP_MAKEUP_GAIN_DB = 3.0  # dB  — moins de makeup car signal déjà fort

# ─── Noise Gate — casque close-mic = excellent SNR, gate très discret ─────────
GATE_THRESHOLD_DB = -60.0  # dB  — micro proche = bon SNR, seuil très bas
GATE_ATTACK_MS = 8.0       # ms
GATE_RELEASE_MS = 250.0    # ms  — fermeture très douce
GATE_HOLD_MS = 200.0       # ms  — tient bien ouvert entre les mots
