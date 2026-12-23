# Video di Universal Migration Tool

Video presentati da **Wolmuti**, secondo le [linee guida](../../docs/video/LINEE-GUIDA-VIDEO-WOLMUTI.md).

```
sh tools/video/crea.sh promo    → out/promo/universal-migration-tool-promo.mp4 + .srt
sh tools/video/crea.sh 01       → out/01/universal-migration-tool-tutorial-cambiare-computer.mp4 + .srt
sh tools/video/crea.sh promo en, crea.sh 01 en   → le versioni inglesi, in out/promo-en e out/01-en
sh tools/video/prova.sh 01 12 45.5   → solo quei secondi, come immagini, in out/01/prova/
```

| File | Cosa fa |
|---|---|
| `copioni/*.md` | il parlato, scena per scena (`/` = pausa, `*parola*` = risalto) |
| `tema.js` | nome e colori del programma: l'unica parte da cambiare per un altro prodotto |
| `regia-*.js` | cosa si vede mentre Wolmuti parla, e la posa di ogni scena |
| `pezzi.js`, `video.html` | apertura, chiusura, riquadri, animazione |
| `schermate.py` | le schermate vere del programma, con dati di fantasia, e la posizione dei pulsanti |
| `voce.py`, `tempi.py` | dividono la voce per scene; tempi delle parole e sottotitoli |
| `sottofondo.py`, `musica_orchestra.py` | la musica (originale, strumenti campionati) |
| `render.cjs` | fotografa l'animazione (`PARTE=0/4`: in parallelo) |
| `miniatura.cjs` | la miniatura per YouTube |

**La voce**: ElevenLabs, voce CoachD, modello `eleven_v4`, tutto il copione in una volta con `[pause]` tra le scene e
«wolmuti punto com». Si salvano l'audio in `out/<video>/voce.mp3` e i tempi delle parole in `out/<video>/parole.json`
(`[{"text", "start", "end"}]`; se la sintesi non li dà, si ricavano con la trascrizione). Se il copione cambia,
`voce.py` si ferma e dice quale parola non corrisponde.

Se cambia l'interfaccia del programma: si cancella `out/schermate` e si rilancia `crea.sh`.
Video, voci e schermate non vanno nel repository (`out/` è ignorata).

**Miniature**
```
node miniatura.cjs out/promo/universal-migration-tool-promo.jpg domanda 'Computer<br>nuovo?' 'Porta con te i tuoi dati'
node miniatura.cjs out/01/universal-migration-tool-tutorial-cambiare-computer.jpg indica 'Cambiare<br>computer' 'Windows · Mac · Linux' TUTORIAL
```
In inglese: `LINGUA=en node miniatura.cjs …`. Copioni inglesi in `copioni/en/`; nelle regie i testi e le parole-guida
passano da `L('italiano', 'english')`. In inglese alla voce si dà «Wolmooti» e «wolmooti dot com».
Testi per YouTube: `docs/video/youtube-*.md` e `docs/video/PLAYLIST-YOUTUBE.md`.
