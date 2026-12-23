#!/bin/sh
# Fotogrammi di prova: sh tools/video/prova.sh promo 1.5 8 20 → out/promo/prova/*.png   (inglese: promo-en)
cd "$(dirname "$0")"; V="$1"; shift; S=out/schermate; LINGUA=it
case "$V" in *-en) S=out/schermate-en; LINGUA=en;; esac
QUERY="&video=${V%-en}&lang=$LINGUA" DATI="tempi=out/$V/tempi.json,riquadri=$S/riquadri.json" node render.cjs "$S" "out/$V/prova" 30 "$@"
