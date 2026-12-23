# Linee guida per i video di Wolmuti

Valgono per **ogni video del canale YouTube di wolmuti**, qualunque sia il prodotto. L'idea: chi guarda riconosce
subito che è un nostro video (stessa persona, stessa voce, stessa impaginazione) e capisce di quale programma si parla
dal colore.

## In breve

| Resta sempre uguale | Cambia con il prodotto |
|---|---|
| Wolmuti (stesso disegno, stesse quattro pose) | i colori: **quelli del programma** |
| la voce: CoachD di ElevenLabs | nome e segno del programma |
| l'impaginazione, il carattere Inter, i sottotitoli | le schermate |
| l'apertura e la chiusura con «by Wolmuti» e wolmuti.com | l'argomento |
| la musica di sottofondo, i volumi | |

## 1. Wolmuti

- È sempre lo stesso personaggio, preso dalle immagini originali (960×960, sfondo trasparente). Non si ridisegna e non
  si rigenera.
- **Sta fermo.** Niente respiro, niente ondeggiamento, niente ingrandimenti, niente bocca animata.
- **Una posa per scena.** La posa cambia solo quando comincia la scena dopo, con una dissolvenza breve (0,3 s). Mai a metà
  di una frase.
- Resta nello stesso punto: a sinistra nelle scene grandi, in basso a destra accanto alla finestra nei tutorial. Nei
  promozionali è a sinistra per tutto il video.
- Non copre mai testo, pulsanti o sottotitoli, e niente copre lui.

| Posa | Quando |
|---|---|
| `saluto` | prima presentazione e chiusura |
| `domanda` (dito alzato) | la scena parte da una domanda o da un problema |
| `indica` | spiega qualcosa che si vede. È la posa normale |
| `pollice` | conferma: è fatto, è gratis, è a posto |

## 2. La voce

- **CoachD** (ElevenLabs, voce `ZkghUkL4ZyogQtQ5KFG8`, modello `eleven_v4`). Nessun'altra voce, nemmeno per una frase.
- Si genera **tutto il copione in una volta**, con una pausa tra le scene: il tono resta uguale. Una sola versione per
  volta; si rifà solo se c'è un errore, perché ogni prova costa crediti.
- Si riascolta tutto prima di montare: sigle, nomi, numeri.
- Alla sintesi si scrive come si pronuncia; nei sottotitoli e a schermo si scrive giusto.

| Si scrive | Alla voce si dà |
|---|---|
| wolmuti.com | wolmuti punto com |
| XML | x emme elle |
| SDI | sdì |
| DDT | di-di-tì |
| FatturaPA | Fattura pi a |
| QNAP | Kiù-Nàp |
| Job | Giob |
| Wolmuti (nei video in inglese) | Wolmooti; «wolmooti dot com» |

Se una parola nuova esce male, si aggiunge qui.

**Altre lingue**: stessa voce, stesse scene e stesse pose; si traducono parlato, scritte, schermate (il programma in quella
lingua), sottotitoli e miniatura. File con la lingua in fondo (`-en`) e playlist separata.

## 3. Come si scrive il copione

- **Frasi brevi e parole semplici.** Un'idea per frase. Si dà del tu.
- Prima il problema di chi guarda, poi il programma.
- I pulsanti si chiamano come sono scritti nel programma: «premi *Avvia esportazione*».
- **Ogni video sta in piedi da solo**: niente «come abbiamo visto» o «nel prossimo video».
- Niente promesse che il programma non mantiene **oggi**. Prima di scriverlo si controlla nel programma e sul sito
  (sistemi supportati, prezzo, funzioni). Le funzioni non ancora provate si dicono come tali.
- Se è una versione beta lo dicono la voce e lo schermo, insieme a «fai un backup» quando il programma tocca i dati.
- Non si nominano i concorrenti.
- Formato: `## Scena N — Titolo`, `**Si vede**: …`, poi le righe `>` con il parlato; `/` = piccola pausa,
  `*parola*` = parola in risalto nei sottotitoli.

| Tipo | Durata | Struttura |
|---|---|---|
| Promozionale | 45–75 s | domanda → chi è e cosa fa → 3–5 cose, una per scena → gratis/beta → wolmuti.com |
| Tutorial | 1:30–3 min | di cosa si parla (3 punti) → cosa serve → un lavoro vero, passo per passo → casi particolari → chiusura |

## 4. I colori seguono il programma

Si prendono dal programma, non si scelgono a occhio. Il tema ha pochi valori: sfumatura dello sfondo (chiaro, medio,
scuro), colore principale, accento, testo.

| Prodotto | Colore principale | Accento (risalti, icone) |
|---|---|---|
| Universal Migration Tool | blu `#2F5BEA` | azzurro `#BCD0FF` |
| Rilevio | blu `#2D4FD6` | azzurro `#7D97F5` |
| Gestionale Base | verde acqua `#0F5F57` | giallo `#FFD166` |

- Il principale evidenzia i pulsanti sulle schermate chiare; l'accento evidenzia le parole sullo sfondo scuro.
- Il testo deve leggersi bene anche sul telefono: chiaro su scuro, o scuro su chiaro.
- Il simbolo di Wolmuti è quello ufficiale, nella versione per fondi scuri, e non cambia colore.
- Un prodotto nuovo si aggiunge a questa tabella prima di fare il video.

## 5. Lo schermo

- **1920×1080, 30 fotogrammi al secondo.** Carattere Inter.
- Le schermate sono **quelle vere del programma**, con dati inventati (mai nomi, indirizzi, numeri o password di persone
  vere) e percorsi puliti. Niente finestre finte e niente imitazioni di programmi altrui.
- Le scritte delle schermate devono leggersi: finestra piccola fotografata al doppio, e zoom sul punto di cui si parla.
- Si evidenzia **una cosa alla volta**, nel momento in cui la voce la nomina. Il riquadro compare e resta fermo.
- Le scritte a schermo sono poche parole, non la copia di quello che si dice.
- Movimenti lenti e con un motivo. Tra una scena e l'altra una dissolvenza, senza effetti.
- **Sottotitoli sempre**, in basso, con le parole importanti nel colore d'accento. In più si carica il file `.srt`.
- All'inizio e alla fine compare: «Presentatore animato e voce generati con l'intelligenza artificiale».
- L'ultima scena resta ferma almeno 5 secondi dopo il «Ciao», per la schermata finale di YouTube.

## 6. L'audio

- Voce a **−16 LUFS**, picchi sotto −1,5 dB. Musica a **−29 LUFS**, che si abbassa ancora quando si parla.
- Musica **originale** (la compone lo script): niente brani di altri, nemmeno «liberi».
- Niente effetti sonori.

## 7. La miniatura

- 1280×720, sotto i 2 MB, con i colori del programma.
- Wolmuti a sinistra; a destra segno e nome del programma con «by Wolmuti», poi il titolo in **2–5 parole** grandi e una
  riga che spiega.
- Tutorial: scritta «TUTORIAL» sopra il titolo. Si controlla che si legga anche rimpicciolita a 320 pixel.

## 8. Su YouTube

| Campo | Regola |
|---|---|
| Titolo | al massimo 100 caratteri; prima quello che cerca chi guarda, in fondo «\| Nome del programma» |
| Descrizione | 2 righe con il succo → link per scaricare → capitoli → cosa si vede → avvisi (beta, backup) → nota sull'IA e sui dati di fantasia → 3–5 hashtag |
| Capitoli | il primo a `0:00`, almeno 3, ognuno di almeno 10 secondi |
| Tag | 10–15: prodotto, Wolmuti, problema, sistema |
| Playlist | quella del prodotto (testi in `PLAYLIST-YOUTUBE.md`) |
| Lingua, categoria | Italiano · Scienza e tecnologia |
| Pubblico | «No, non è destinato ai bambini» |
| Contenuti alterati o sintetici | «No»: è un personaggio disegnato e le schermate sono vere. L'uso dell'IA è comunque scritto nel video e nella descrizione |
| Schermata finale | «Iscriviti» e un video o la playlist dello stesso prodotto |
| Sottotitoli | si carica il nostro `.srt` |

Nota sull'IA, da mettere in fondo a ogni descrizione:
> Presentatore animato e voce generati con l'intelligenza artificiale. I dati mostrati nel video sono di fantasia.

## 9. File e cartelle

- Nomi: `<prodotto>-promo.mp4`, `<prodotto>-tutorial-<argomento>.mp4`; stesso nome per `.srt` e miniatura (`.jpg`).
- Nel repository del prodotto stanno copioni, script e testi. **Video, voci e musica no**: si rigenerano.
- Sul Drive di wolmuti: `Progetti / <Prodotto> / Social / YouTube`, con una cartella per ogni video (video, miniatura,
  sottotitoli, testo per YouTube, copione).

## 10. Prima di pubblicare

- [ ] La voce è CoachD, si capisce tutto e le sigle sono giuste
- [ ] Wolmuti sta fermo, cambia posa solo tra una scena e l'altra e non copre niente
- [ ] I colori sono quelli del programma
- [ ] Ogni affermazione è vera per la versione che si scarica oggi
- [ ] Pulsanti nominati come nel programma; schermate della versione attuale
- [ ] Nessun dato di persone vere, nessun percorso o nome interno
- [ ] Sottotitoli giusti; si legge tutto anche dal telefono
- [ ] Avviso sull'IA all'inizio, alla fine e nella descrizione
- [ ] Beta e backup segnalati, se servono
- [ ] Capitoli e link provati
- [ ] Guardato tutto una volta, con l'audio, dall'inizio alla fine
