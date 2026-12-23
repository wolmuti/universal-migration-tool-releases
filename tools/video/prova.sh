#!/bin/sh
# Fotogrammi di prova: sh tools/video/prova.sh promo 1.5 8 20 → out/promo/prova/*.png
cd "$(dirname "$0")"; V="$1"; shift
QUERY="&video=$V" DATI="tempi=out/$V/tempi.json,riquadri=out/schermate/riquadri.json" node render.cjs out/schermate "out/$V/prova" 30 "$@"
