# Filmato promozionale (Blender)

41,5 secondi, 1920×1080 (immagine 2,39:1), 24 fps, voce italiana e sottotitoli. Le scene sono costruite e animate
interamente da codice con Blender (modulo Python `bpy`, motore Cycles); le schermate del programma sono quelle vere.

| Scena | Tempo | Cosa si vede |
|---|---|---|
| 1 | 0:00 | Il vecchio computer si accende nella penombra |
| 2 | 0:05 | Foto, documenti, posta… escono dallo schermo |
| 3 | 0:11 | Tutto entra nel pacchetto, che si chiude con il lucchetto |
| 4 | 0:19 | Il viaggio attraverso i portali Windows, macOS e Linux |
| 5 | 0:25 | Ogni cosa ritrova il suo posto sul computer nuovo |
| 6 | 0:33 | Titolo, BETA, wolmuti.com |

```bash
pip install bpy numpy scipy pillow          # bpy richiede Python 3.13; servono ffmpeg e il font Inter
QT_SCALE_FACTOR=2 UMT_LINGUA=it python tools/schermate.py /tmp/promo/schermate
cd docs/video/promo
python texture.py /tmp/promo/schermate /tmp/promo/tex
for s in 1 2 3 4 5 6; do python film.py --scena $s --tex /tmp/promo/tex --out /tmp/promo/fotogrammi; done
mkdir -p /tmp/promo/voce; for i in 1 2 3 4 5 6; do ffmpeg -y -i voce/$i.mp3 -ar 48000 -ac 1 /tmp/promo/voce/$i.wav; done
python audio.py /tmp/promo/voce /tmp/promo/audio.wav
python montaggio.py /tmp/promo/fotogrammi /tmp/promo/audio.wav promo_it.mp4
```

- Su 4 CPU senza scheda grafica servono circa due ore; se si interrompe, rilanciando riprende dai fotogrammi mancanti.
- Provino veloce: aggiungere `--res 480x200 --campioni 6 --passo 8`.
- Per aprire e ritoccare una scena in Blender: `--blend scena3.blend` (animazione e immagini incluse).
- Musica ed effetti sono originali, sintetizzati da `audio.py`. La voce (`voce/1.mp3` … `6.mp3`) è
  sintetica: ElevenLabs, voce «Luca». I testi delle battute sono in `SOTTOTITOLI` dentro `montaggio.py`.
