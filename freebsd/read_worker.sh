#!/bin/sh
# Sentence-by-sentence Read Aloud: the next sentence is made while the current one plays.
# One "play" process gets all the sound, so the sound device is not reopened between sentences.
export OMP_WAIT_POLICY="${OMP_WAIT_POLICY:-PASSIVE}"
SRC=/usr/local/share/heart-tts
# split_sentences.py sits beside this file in the package
CLI="$SRC/audiocpp_cli"; MODEL="$SRC/models/heart-nano-f32.gguf"
. "$SRC/heart-effects.sh" 2>/dev/null   # that file also runs itself once; hide its complaint
ELIB=/usr/local/lib/libespeak-ng.so; EDATA=/usr/local/share/espeak-ng/espeak-ng-data
DSP="${HEART_DSP:-/dev/dsp3}"; THREADS="${HEART_THREADS:-2}"; SPEED="${2:-1.0}"
get_sel(){ for c in "xsel -p" "xsel -b" "xclip -o -selection primary" "xclip -o -selection clipboard"; do
    t=$($c 2>/dev/null) || continue; [ -n "$t" ] && { printf '%s' "$t"; return 0; }; done; return 1; }
if [ -n "${HEART_TEXT:-}" ]; then TXT=$HEART_TEXT; else TXT=$(get_sel) || TXT=""; fi
[ -n "$TXT" ] || { echo NOTEXT; exit 0; }
echo GEN; WORKDIR=$(mktemp -d /tmp/readaloud.XXXXXX) || exit 1
trap 'rm -rf "$WORKDIR"' EXIT
trap 'exit 1' INT TERM
printf '%s\n' "$TXT" | python3 "$SRC/split_sentences.py" > "$WORKDIR/sentences"

produce(){
    trap "exit 1" INT TERM    # Stop must end this half of the pipeline too
    n=0
    while IFS= read -r line; do
        [ -d "$WORKDIR" ] || return 0
        [ -n "$line" ] || continue
        n=$((n+1)); w="$WORKDIR/$n.wav"; fx="$WORKDIR/$n-fx.wav"
        "$CLI" --task tts --family sanotts --model "$MODEL" --backend cpu --threads "$THREADS" \
            --session-option "sanotts.espeak_library_path=$ELIB" \
            --session-option "sanotts.espeak_data_path=$EDATA" \
            --text "$line" --out "$w" </dev/null >/dev/null 2>&1 && heart_effects "$w" "$fx" || { : > "$WORKDIR/failed"; continue; }
        [ $n -gt 1 ] || echo PLAY >&3
        sox -D "$fx" -t raw -e signed -b 16 -c 1 -r 24000 - || return 0
        rm -f "$w" "$fx"
    done < "$WORKDIR/sentences"
}
exec 3>&1
if [ -n "${HEART_RAW_OUT:-}" ]; then produce > "$HEART_RAW_OUT"
else produce | AUDIODEV="$DSP" play -q -t raw -e signed -b 16 -c 1 -r 24000 - tempo "$SPEED" 2>/dev/null || { echo ERR; exit 1; }
fi
[ ! -e "$WORKDIR/failed" ] || { echo ERR; exit 1; }
echo DONE
