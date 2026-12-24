# heart-tts — fast "Read Aloud" text-to-speech for the Raspberry Pi

**[All speed and accuracy numbers, every build, on one page](https://github.com/tarelerulz/SpeechVoice/blob/main/SPEED.md)**

A small Wayland **Read Aloud** window and a `heart-say` command that speak text
aloud on-device with the native [audio.cpp](https://github.com/0xShug0/audio.cpp) sanoTTS
engine and the **heart** / **heart-nano** voices. Both run many times faster than
real time on a Pi 4 / 400, so speech starts almost immediately. The DSP is tuned
for clarity (gain, noise gate, consonant lift, loudness leveler).

> Download the `.deb` and `SHA256SUMS` from the Releases page, verify with
> `sha256sum -c SHA256SUMS`, then `sudo apt install ./heart-tts_<ver>_arm64.deb`.

## Speed on FreeBSD and Windows

Both were measured on the same PC (Intel Core i5-2500). All times are in milliseconds (ms); lower is better.

| Heart Nano on FreeBSD 15 (engine in packages 0.1.3 to 0.1.5) | Audio made | 4 threads | 1 thread |
|---|---:|---:|---:|
| Short sentence | 3.3 s | **29 ms** | 34 ms |
| Sentence | 6.9 s | **41 ms** | 49 ms |
| Paragraph | 15.5 s | **74 ms** | 84 ms |
| Long text | 42.6 s | **166 ms** | 196 ms |

| Heart Nano on Windows 10 (SpeechVoice 1.2.0) | Time |
|---|---:|
| Audio made ready to play (voice, clarity filters, speed) | **139 ms** |

The Windows and FreeBSD Heart Nano times are **not comparable**: they time different steps and different text. [All speed numbers](https://github.com/tarelerulz/SpeechVoice/blob/main/SPEED.md).

## What you get

- **`read-aloud`** — a floating, always-on-top window. Highlight (or copy) text
  in any app, click **READ**, and it is spoken through your current audio output.
  Pick the voice (`heart` / `heart-nano`) and playback speed.
- **`heart-say`** — speak from a terminal: `heart-say Hello there`, or with no
  words it speaks the clipboard/selection. `HEART_VOICE=heart-nano HEART_SPEED=1.5`.
- **`heart-tts-doctor`** — checks the engine, models, runtime deps, and runs a
  synthesis self-test.

Playback goes through **PipeWire** (`pw-play`) so it follows your default output
and mixes with other audio (e.g. a browser), falling back to ALSA `aplay`.

## Install / use

```sh
sudo apt install ./heart-tts_0.1.1_arm64.deb
read-aloud                 # or the "Read Aloud" app icon
heart-say "hello world"    # or highlight text and run read-aloud
heart-tts-doctor           # check the install
```

Needs a wlroots Wayland session (Raspberry Pi OS default: labwc / Wayfire) to
read the highlighted selection.

## Build

```sh
cd ~/heart-tts-deb
./assemble-upstream.sh     # pulls engine + driver + voice models from ~/audio.cpp and ~/read.py
dpkg-buildpackage -us -uc -b
```

Build host needs: `dpkg-dev debhelper` (`sudo apt install build-essential debhelper`).
The payload is prebuilt (a native aarch64 engine binary + GGUF model data), so
there is nothing to compile.

## Speed (auto-selected per voice + hardware)

The driver picks the fastest engine it can for each voice:

- **heart-nano** → **`hn-fast`**, a hand-written CPU engine (~2× faster than the
  stock path, byte-identical audio). If a `hn-fast-gpu` binary and a V3D GPU are
  present it uses that instead; otherwise plain CPU. No GPU binary is shipped (it
  needs a custom V3D Vulkan driver), but the hook is there.
- **heart** → the audio.cpp engine.

`heart-tts-doctor` prints which engine each voice will use.

### On a Raspberry Pi 400

Whole-synthesis time measured on a Pi 400 (4× Cortex-A72 @ 1.8 GHz, engine
already loaded), with the real-time factor (RTF = synthesis time ÷ length of the
audio produced; lower is faster):

| voice | short sentence | RTF | vs. real time |
|---|---|---|---|
| **heart** | ~111 ms | 0.012 | ~83× faster |
| **heart-nano** (`hn-fast`) | ~22 ms | 0.008 | ~125× faster |

- In the **Read Aloud** window the first word is heard about **150 ms** after you
  click READ (heart ≈151 ms, heart-nano ≈161 ms).
- Longer text stays far under real time: heart-nano renders a 42.6 s email in
  about **0.16 s** (`hn-fast`; see [tts-bench](https://github.com/tarelerulz/tts-bench)),
  and heart scales similarly, so playback starts almost immediately.

Measured late Nov – early Dec 2026. audio.cpp lands speed-ups often, so treat the
exact figures as a snapshot.

## Voices / models

The **heart** (preferred, fuller sound) and **heart-nano** (smaller, faster)
voice models are bundled. They come from the sanoTTS project
([ampixa/sanoTTS](https://huggingface.co/ampixa/sanoTTS)).

## Licensing

Distributed under **GPL-3**. The bundled voice models are GPL-3 (sanoTTS,
© Ampixa). The `audio.cpp` engine binary is **Apache-2.0** (© ShugoAI LLC),
which is redistributable under GPL-3 as part of this package. See
`debian/copyright`.

## Dependencies

`python3`, `python3-numpy`, `python3-tk`, `libespeak-ng1`, `espeak-ng-data`,
`ffmpeg`, `wl-clipboard`, `alsa-utils`, `pipewire-bin` (for `pw-play`),
`libgomp1`, `libstdc++6` — all declared in `debian/control`.


## Engines: auto / gpu / cpu-neon

Choose where heart-nano runs with the **engine** menu in the Read Aloud window (remembered in
`~/.config/heart-tts/engine`), `HEART_ENGINE=...`, or `heart-say --engine gpu "Hello"`.

| name | what it is | when to use |
|---|---|---|
| `auto` | whatever is fastest on this machine (today: `cpu-neon`) | default |
| `cpu-neon` | the CPU's ARM NEON vector code, works on every Pi | always available |
| `gpu` | heart-nano's decoder on the Pi's graphics chip (V3D, via Vulkan + hand-written QPU kernels) | to keep the CPU free; not faster |

The full "heart" voice only has the CPU engine. If the GPU files, driver or `/dev/dri/renderD*`
access (group `render`) are missing, or the GPU fails to start, `gpu` quietly falls back to `cpu-neon`.
`heart-tts-doctor` shows what is available and why.

### Opt-in faster CPU tiers (0.1.3, Pi 5 and newer phones only)

These use ARMv8.2 half-precision (`fp16`) and int8 dot-product (`dotprod`) instructions. The Pi 400
(Cortex-A72) has neither, so there they are not offered and everything runs on `cpu-neon`. They are **not
bit-identical** to `cpu-neon` (a small accuracy trade for speed) and are never the default.

| name | needs | heart | heart-nano |
|---|---|---|---|
| `cpu-fp16-pw` | fp16 | 1.17x | 1.13x |
| `cpu-fp16` | fp16 | 1.26x | 1.15x |
| `cpu-dotprod16` | dotprod | - (heart-nano only) | 1.09x (near-lossless) |
| `cpu-dotprod` | dotprod | 1.43x | 1.23x |
| `cpu-dotprod-fp16` | both | 1.58x | 1.28x |

Whole-sentence speed-up over `cpu-neon`, medians of interleaved runs, medium sentence, one Cortex-A720 core of a
Pixel 9 (standing in for the Pi 5; **not measured on a real Pi 5**). Listening so far: one blind test on
heart-nano, medium sentence, found every tier the same as `cpu-neon`; heart and other sentences are not yet
listened to. The tiers were written by Google's Antigravity agent and re-checked (output and speed) by Claude.

## Related projects

More from [tarelerulz](https://github.com/tarelerulz) (offline speech and AI on the Raspberry Pi 400):

- [hn-fast](https://github.com/tarelerulz/hn-fast): fast CPU build of the sanoTTS heart-nano voice for the Pi 4/400
- [tts-bench](https://github.com/tarelerulz/tts-bench): repeatable speed test for command-line text-to-speech engines
- [oido-dictate-deb](https://github.com/tarelerulz/oido-dictate-deb): Debian packages for oido dictation on Raspberry Pi OS
- [pi400-ai-notes](https://github.com/tarelerulz/pi400-ai-notes): measured results for local speech, text-to-speech and LLMs on a Pi 400
