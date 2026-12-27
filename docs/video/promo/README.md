# Filmato promozionale (Blender)

41,5 secondi, 1920×1080 (immagine 2,39:1), 24 fps, voce e sottotitoli in italiano o in inglese. Le scene sono costruite e animate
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
python audio.py it /tmp/promo/audio.wav
python montaggio.py /tmp/promo/fotogrammi /tmp/promo/audio.wav promo_it.mp4
```

- Su 4 CPU senza scheda grafica servono circa due ore; se si interrompe, rilanciando riprende dai fotogrammi mancanti.
- Provino veloce: aggiungere `--res 480x200 --campioni 6 --passo 8`.
- Per aprire e ritoccare una scena in Blender: `--blend scena3.blend` (animazione e immagini incluse).
- Versione inglese: schermate con `UMT_LINGUA=en`, poi `texture.py … en`, `film.py --lingua en`, `audio.py en`,
  `montaggio.py … --lingua en`. Cambiano le scene 1 e 2, la 5 dal fotogramma 82 e la 6 dal 45: gli altri si copiano.
- Musica ed effetti sono originali, sintetizzati da `audio.py`. La voce è **CoachD** (ElevenLabs, modello `eleven_v4` con le indicazioni di recitazione):
  tracce in `voce/it.mp3` e `voce/en.mp3`, testi e tempi di ogni frase in `parlato.py`.
