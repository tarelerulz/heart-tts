#!/bin/sh
# Repackage the current, tested local engine with the staged FreeBSD wrappers.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ENGINE="${HEART_ENGINE:-$HOME/ac-main-build/bin/audiocpp_cli}"
test -x "$ENGINE"
test "$(stat -f %z "$ENGINE")" -lt 50000000 || { echo "engine over 50 MB: wrong build? $ENGINE" >&2; exit 1; }
cp -p "$ENGINE" "$HERE/stage/usr/local/share/heart-tts/audiocpp_cli"
MODEL_DIR="${HEART_MODEL_DIR:-$HOME/audio.cpp/models/sanoTTS-heart-nano-GGUF}"
cp -p "$MODEL_DIR/config.json" "$HERE/stage/usr/local/share/heart-tts/models/config.json"
mkdir -p "$HERE/../out"
pkg create -m "$HERE/meta" -p "$HERE/pkg-plist" \
    -r "$HERE/stage" -o "$HERE/../out"
