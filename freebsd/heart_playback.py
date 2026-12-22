"""Heart Nano mono PCM processing and continuous OSS playback."""
import os
import subprocess
import sys
import wave

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HEART_RATE = 24000
HEART_GAIN = 5.0

# Presence EQ, treble shaping, loudness control and peak protection.
_LEVELER_DEFAULT = (
    "lavfi=[equalizer=f=900:t=q:w=0.8:g=2.5,highshelf=f=5000:g=-3,"
    "highshelf=f=3000:g=3,acompressor=threshold=-26dB:ratio=2.5:attack=2:"
    "release=30:knee=6:makeup=14dB,alimiter=limit=0.89:attack=5:"
    "release=50:level=false:latency=true]"
)
HEART_LEVELER = os.environ.get("READ_ALOUD_LEVELER", _LEVELER_DEFAULT)
if HEART_LEVELER.strip().lower() in ("", "off", "none", "0"):
    HEART_LEVELER = None
_GATE = os.environ.get("READ_ALOUD_GATE", "-40").strip().lower()
HEART_GATE_DB = None if _GATE in ("", "off", "none") else float(_GATE)
_CONS = os.environ.get("READ_ALOUD_CONSONANT", "6").strip().lower()
HEART_CONSONANT_DB = None if _CONS in ("", "off", "none", "0") else float(_CONS)
CONSONANT_HF_HZ = 3500.0      # above this = fricative/stop-burst energy
CONSONANT_HF_SHARE = 0.30     # frame counts as consonant at this share of energy
QUICK_MPV = ["--load-scripts=no", "--ytdl=no", "--no-osc", "--load-stats-overlay=no", "--load-osd-console=no",
             "--load-auto-profiles=no", "--no-input-default-bindings"]

def heart_finish(pcm: bytes) -> bytes:
    import numpy as np
    samples = np.frombuffer(pcm, dtype=np.int16).astype(np.float32)
    if samples.size == 0:
        raise RuntimeError("heart produced no audio")
    gain = min(HEART_GAIN, 32000.0 / max(float(np.abs(samples).max()), 1.0))
    samples = samples * gain
    if HEART_GATE_DB is not None:
        samples = gate_noise(samples, HEART_GATE_DB)
    if HEART_CONSONANT_DB is not None:
        samples = lift_consonants(samples, HEART_CONSONANT_DB)
    return samples.astype(np.int16).tobytes()


def _speech_rms(samples) -> float:
    """RMS of the speech only, ignoring pauses (they would drag the average down)."""
    import numpy as np
    loud = np.abs(samples) > 0.03 * max(float(np.abs(samples).max()), 1.0)
    values = samples[loud] if loud.any() else samples
    return float(np.sqrt(np.mean(values.astype(np.float64) ** 2)))


def box_sum(values, width: int):
    """Centered, zero-padded window sums, always the input length.

    Match convolution's alignment for even windows too. Unlike mode='same',
    this keeps short clips short when the window is longer than the input.
    Accumulate in float64 so long envelopes do not lose small gain changes.
    """
    import numpy as np
    width = max(1, int(width))
    padded = np.pad(values, (width // 2, (width - 1) // 2))
    sums = np.empty(padded.size + 1, dtype=np.float64)
    sums[0] = 0
    np.cumsum(padded, dtype=np.float64, out=sums[1:])
    return sums[width:] - sums[:-width]


def smooth_envelope(values, width: int):
    """Moving average without a full convolution for every audio sample."""
    import numpy as np
    width = max(1, int(width))
    return (box_sum(values, width) / width).astype(np.float32)


def lift_consonants(samples, boost_db: float, frame: float = 0.01, smooth: float = 0.015):
    """Raise fricative/stop frames by boost_db, then restore the chunk's speech
    level so the consonant-to-vowel balance changes but the loudness does not."""
    import numpy as np
    hop = int(frame * HEART_RATE)
    n = samples.size // hop
    if n == 0:
        return samples
    fr = samples[:n * hop].reshape(n, hop)
    rms = np.sqrt(np.mean(fr.astype(np.float64) ** 2, axis=1))
    power = np.abs(np.fft.rfft(fr * np.hanning(hop), axis=1)) ** 2
    freqs = np.fft.rfftfreq(hop, 1 / HEART_RATE)
    share = power[:, freqs >= CONSONANT_HF_HZ].sum(axis=1) / np.maximum(power.sum(axis=1), 1e-9)
    consonant = (share >= CONSONANT_HF_SHARE) & (rms > rms.max() * 10 ** (-40 / 20))
    env = np.repeat(np.where(consonant, 10 ** (boost_db / 20), 1.0).astype(np.float32), hop)
    env = np.concatenate([env, np.full(samples.size - env.size, env[-1], dtype=np.float32)])
    width = max(1, int(smooth * HEART_RATE))
    env = smooth_envelope(env, width)
    lifted = samples * env
    lifted *= _speech_rms(samples) / max(_speech_rms(lifted), 1.0)
    peak = float(np.abs(lifted).max())
    return lifted * (32000 / peak) if peak > 32000 else lifted


def gate_noise(samples, threshold_db: float, hold: float = 0.06, frame: float = 0.01):
    """Fade 10 ms frames quieter than threshold_db below the loudest frame to
    silence, keeping `hold` seconds around speech, with 5 ms fades (no clicks)."""
    import numpy as np
    hop = int(frame * HEART_RATE)
    n = samples.size // hop
    if n == 0:
        return samples
    rms = np.sqrt(np.mean(samples[:n * hop].reshape(n, hop).astype(np.float64) ** 2, axis=1))
    keep = rms > rms.max() * 10 ** (threshold_db / 20)
    h = int(round(hold / frame))
    keep = box_sum(keep, 2 * h + 1) > 0
    env = np.repeat(keep.astype(np.float32), hop)
    env = np.concatenate([env, np.full(samples.size - env.size, env[-1], dtype=np.float32)])
    fade = int(0.005 * HEART_RATE)
    env = smooth_envelope(env, fade)
    return samples * env

def start(speed):
    device = os.environ.get("HEART_DSP", "/dev/dsp3")
    cmd = ["mpv", "--no-config", "--no-terminal", "--no-video",
           "--speed=" + speed, "--audio-pitch-correction=yes", *QUICK_MPV,
           "--demuxer=rawaudio", "--demuxer-rawaudio-rate=24000",
           "--demuxer-rawaudio-channels=1", "--demuxer-rawaudio-format=s16le"]
    if HEART_LEVELER:
        cmd.append("--af=" + HEART_LEVELER)
    raw = os.environ.get("HEART_RAW_OUT")
    if raw:
        cmd.extend(["--ao=pcm", "--ao-pcm-waveheader=no", "--ao-pcm-file=" + raw,
                    "--audio-format=s16", "--audio-channels=mono", "--audio-samplerate=24000"])
    else:
        cmd.extend(["--ao=oss", "--audio-device=oss/" + device])
    cmd.append("-")
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)

def send(player, path):
    with wave.open(path) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (24000, 1, 2):
            raise ValueError("Expected 24 kHz mono PCM16")
        player.stdin.write(heart_finish(w.readframes(w.getnframes())))

if __name__ == "__main__":
    with start(sys.argv[1]) as player:
        for line in sys.stdin:
            path = line.rstrip(chr(10))
            send(player, path)
            os.unlink(path)
    sys.exit(player.returncode)
