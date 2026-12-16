# heart-tts on FreeBSD (amd64)

Prebuilt packages are on the Releases page as `freebsd-v*` pre-releases:

```sh
sudo pkg install ./heart-tts-0.1.4.pkg   # or: su -m root -c 'pkg install ./heart-tts-0.1.4.pkg'
read-aloud
```

Since 0.1.4 **Read Aloud** works sentence by sentence: the next sentence is made while the
current one plays, so sound starts sooner on long selections.

- `read_worker.sh`: what the READ button runs (installed to `/usr/local/share/heart-tts/`)
- `split_sentences.py`: splits the selection into sentences

The voice runs on the CPU. `heart-say` still makes the whole text before playing.

Tested on FreeBSD 15.1, i5-2500, without sound output: with 8 sentences the first audio was
ready in about 87 ms, against 229 ms for 0.1.3. The 0.1.4 package has not been listened to yet.
