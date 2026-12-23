#!/bin/sh
# Crea un video di Universal Migration Tool (1920×1080, 30 fps): sh tools/video/crea.sh promo | 01 [en]
# Con «en» il video è in inglese: copioni/en, schermate in inglese, tutto in out/<video>-en.
# → tools/video/out/<video>/universal-migration-tool-<titolo>.mp4 e i sottotitoli .srt
# Prima serve la voce: out/<video>/voce.mp3 e out/<video>/parole.json (vedi LEGGIMI.md).
# Serve: Python con PySide6, cryptography, numpy, scipy, mido; fluidsynth con MuseScore_General; ffmpeg; Node con Playwright.
set -e
cd "$(dirname "$0")"
V="${1:-promo}"; LINGUA="${2:-it}"; PY="${PYTHON:-python3}"
if [ "$LINGUA" = en ]; then OUT="out/$V-en"; SCH=out/schermate-en; COP=copioni/en; FINE=-en; else OUT="out/$V"; SCH=out/schermate; COP=copioni; FINE=; fi
COPIONE=$(ls "$COP/$V"*.md | head -1)
TITOLO=$(basename "$COPIONE" .md | sed 's/^[0-9]*-/tutorial-/')
NOME="universal-migration-tool-$TITOLO$FINE"
if [ "$V" = promo ]; then export LEAD=0.3 TAIL=0.5; else export LEAD=0.6 TAIL=0.9; fi
[ -f $SCH/riquadri.json ] || UMT_LINGUA="$LINGUA" "$PY" schermate.py $SCH
"$PY" voce.py "$COPIONE" "$OUT/voce.mp3" "$OUT/parole.json" "$OUT/voce"
"$PY" tempi.py "$COPIONE" "$OUT/voce" "$OUT/tempi.json" "$OUT/voce.wav"
mv "$OUT/sottotitoli.srt" "$OUT/$NOME.srt"
DUR=$("$PY" -c "import json,sys; print(json.load(open(sys.argv[1]))['duration'])" "$OUT/tempi.json")
"$PY" sottofondo.py "$OUT/sottofondo.wav" "$DUR"
# i fotogrammi si fanno a pezzi, in parallelo, e poi si uniscono
N="${PARTI:-$(nproc)}"; i=0; : > "$OUT/parti.txt"; PIDS=""
while [ $i -lt "$N" ]; do
  PARTE="$i/$N" QUERY="&video=$V&lang=$LINGUA" DATI="tempi=$OUT/tempi.json,riquadri=$SCH/riquadri.json" node render.cjs $SCH "$OUT/parte-$i.mp4" 30 &
  PIDS="$PIDS $!"; echo "file 'parte-$i.mp4'" >> "$OUT/parti.txt"; i=$((i + 1))
done
for p in $PIDS; do wait "$p"; done
ffmpeg -y -hide_banner -loglevel error -f concat -i "$OUT/parti.txt" -c copy "$OUT/muto.mp4"
rm -f "$OUT"/parte-*.mp4 "$OUT/parti.txt"
# voce a -16 LUFS; musica molto più bassa, e si abbassa ancora quando si parla
ffmpeg -y -hide_banner -loglevel error -i "$OUT/muto.mp4" -i "$OUT/voce.wav" -i "$OUT/sottofondo.wav" -filter_complex \
  "[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-1.5:LRA=11,asplit=2[v1][v2];\
[2:a]aresample=48000,loudnorm=I=-29:TP=-6:LRA=11[m];\
[m][v1]sidechaincompress=threshold=0.02:ratio=4:attack=30:release=600[md];\
[md][v2]amix=inputs=2:normalize=0,alimiter=limit=0.8:level=0[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -t "$DUR" -movflags +faststart "$OUT/$NOME.mp4"
rm -f "$OUT/muto.mp4"
echo "Fatto: $OUT/$NOME.mp4"
