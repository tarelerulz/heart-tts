# heart-tts on FreeBSD (amd64)

Prebuilt packages are on the Releases page as `freebsd-v*` pre-releases. For 0.1.5:

```sh
doas pkg install mpv py312-numpy
doas pkg add -f ./heart-tts-0.1.5.pkg   # -f also upgrades 0.1.4
read-aloud
```

Sound goes to `/dev/dsp3` by default (a USB headset on the build PC). For the system's
default device run `HEART_DSP=/dev/dsp read-aloud`.

New in 0.1.5: clearer Heart Nano sound (noise gate, consonant lift, presence EQ,
compressor and limiter, played through mpv). `heart-say` now works sentence by sentence,
like the **Read Aloud** button. The voice runs on the CPU with the same engine as 0.1.4.

- `read_worker.sh`, `split_sentences.py`, `heart_playback.py`, `read_gui.py`: installed to `/usr/local/share/heart-tts/`
- `heart-say`, `read-aloud`: installed to `/usr/local/bin/`
- `build.sh`, `+MANIFEST`, `pkg-plist`, `+POST_INSTALL`: packaging files

Tested on FreeBSD 15.1, i5-2500, without sound output: the audio matched the desktop reader
it was copied from and did not clip. The 0.1.5 package itself has not been installed or listened to.
