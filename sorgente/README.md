# Wolmuti Migration Tool

*(già Universal Migration Tool · formerly Universal Migration Tool)*

Migrazione guidata tra Windows, macOS e Linux · *Guided user migration between Windows, macOS and Linux*

Software libero e gratuito, licenza **GPL v3** · *Free and open-source software, licensed under the **GPL v3***

Wolmuti Migration Tool porta i dati di una persona dal vecchio computer al nuovo, anche quando
cambia il sistema operativo: tutte le combinazioni Windows ⇄ Mac ⇄ Linux.
Lo usano sia il tecnico sia l'utente finale.

**Download:** https://wolmuti.com/it/universal-migration-tool/ · © 2026 Fly System di Toto Alex – wolmuti (versioni pubbliche in *wolmuti/universal-migration-tool-releases*)

## Novità 0.6.0-beta.1

- 🇮🇹 Nuovo nome **Wolmuti Migration Tool** · nuova finestra con menu a sinistra, tema chiaro e scuro, pagine Registro, Guida e video, Impostazioni e Assistenza · programma, condizioni e manuale in **italiano, inglese, francese, portoghese e spagnolo** · versioni per **Windows x64 e ARM64, macOS universale (Apple Silicon e Intel), Linux x64 e ARM64** · condizioni d'uso aggiornate (titolare Fly System di Toto Alex, foro di Padova): vanno riaccettate · nelle segnalazioni il registro non è più allegato in automatico e puoi vedere che cosa invii · elenco dei componenti con le loro licenze · licenza e impronte SHA-256 accanto ai file.
- 🇬🇧 New name **Wolmuti Migration Tool** · new window with a left menu, light and dark theme, Log, Guide and videos, Settings and Support pages · program, terms and guide in **Italian, English, French, Portuguese and Spanish** · builds for **Windows x64 and ARM64, universal macOS (Apple Silicon and Intel), Linux x64 and ARM64** · updated terms of use (owner Fly System di Toto Alex, court of Padua): they must be accepted again · reports no longer attach the log automatically and you can see what you send · list of components with their licenses · license and SHA-256 checksums next to the files.
- 🇫🇷 Nouveau nom **Wolmuti Migration Tool** · nouvelle fenêtre avec menu à gauche, thème clair et sombre, pages Journal, Guide et vidéos, Paramètres et Assistance · programme, conditions et guide en **italien, anglais, français, portugais et espagnol** · versions pour **Windows x64 et ARM64, macOS universel (Apple Silicon et Intel), Linux x64 et ARM64** · conditions d'utilisation mises à jour (titulaire Fly System di Toto Alex, tribunal de Padoue) : elles doivent être acceptées à nouveau · le journal n'est plus joint automatiquement aux signalements et tu peux voir ce que tu envoies · liste des composants avec leurs licences · licence et empreintes SHA-256 à côté des fichiers.
- 🇵🇹 Novo nome **Wolmuti Migration Tool** · nova janela com menu à esquerda, tema claro e escuro, páginas Registo, Guia e vídeos, Definições e Assistência · programa, condições e manual em **italiano, inglês, francês, português e espanhol** · versões para **Windows x64 e ARM64, macOS universal (Apple Silicon e Intel), Linux x64 e ARM64** · condições de utilização atualizadas (titular Fly System di Toto Alex, foro de Pádua): têm de ser aceites de novo · o registo já não é anexado automaticamente às comunicações e podes ver o que envias · lista dos componentes com as respetivas licenças · licença e impressões SHA-256 junto aos ficheiros.
- 🇪🇸 Nuevo nombre **Wolmuti Migration Tool** · nueva ventana con menú a la izquierda, tema claro y oscuro, páginas Registro, Guía y vídeos, Ajustes y Asistencia · programa, condiciones y manual en **italiano, inglés, francés, portugués y español** · versiones para **Windows x64 y ARM64, macOS universal (Apple Silicon e Intel), Linux x64 y ARM64** · condiciones de uso actualizadas (titular Fly System di Toto Alex, tribunal de Padua): hay que volver a aceptarlas · los avisos ya no adjuntan el registro automáticamente y puedes ver qué envías · lista de componentes con sus licencias · licencia y huellas SHA-256 junto a los archivos.

**Novità 0.5.0-beta.2 (BETA):** versione Linux ricompilata su un sistema Ubuntu pulito con GitHub Actions; nessuna modifica alle funzioni.

**Novità 0.5.0-beta.1 (BETA):** copia dell'**intero profilo utente Windows** (C:\Users\nome con AppData, NTUSER.DAT, SID) da associare sul nuovo PC a un account locale, di dominio o Entra ID · migrazione **dal disco di un PC che non si avvia più** (Windows, macOS, Linux; registro di Windows letto dai file) · condizioni d'uso della beta ed esclusione di responsabilità da accettare al primo avvio · **Assistenza e feedback** verso support@wolmuti.com · contatore di installazioni e uso, avviso di nuove versioni e download diretto tramite wolmuti.com · manuali IT/EN (`docs/manuale`) e video (`docs/video`). Gli eseguibili della beta **non sono ancora firmati**: la firma per Windows e la firma con notarizzazione per macOS arriveranno con la versione definitiva. Prove automatiche su macchine vere Windows/macOS/Linux in `.github/workflows/prove.yml`.

**Novità 0.4:** statistiche d'uso anonime (con consenso al primo avvio, disattivabili dal menu «?»): installazioni, sistema operativo, versione e paese. Per attivarle compila `umt/dati/statistiche.json` con l'indirizzo del tuo `ping.php`: il server e il pannello sono in un repository separato (*StatisticheSoftware*). Menu «?» con informazioni sul programma.

**Novità 0.3.2:** caselle di spunta ben visibili (✓ blu) su tutti i sistemi, anche dove lo stile di Windows non le mostrava.

**Novità 0.3.1:** nella pagina «Cosa vuoi portare» ogni programma ha la sua casella (con l'equivalente per Windows/Mac/Linux) e c'è una casella di ricerca; preselezionati solo quelli reinstallabili in automatico.

**Novità 0.3:** nuovo nome *Universal Migration Tool*; interfaccia **in italiano sui PC in italiano e in inglese nel resto del mondo**, con il menu «Lingua / Language» per sceglierla a mano.

**Novità 0.2.1:** se un file non si copia compare una finestra *Riprova / Ignora / Ignora tutti / Annulla* (prima la procedura si fermava); procedura Active Directory semplificata: basta il nome del dominio (proposto in automatico dalla rete), profilo e nome utente si compilano da soli e la password dell'amministratore viene chiesta e verificata solo al momento di procedere.

**Novità 0.2:** pacchetto cifrato con password · anteprima di tutto prima di partire ·
migrazione dei programmi (installazione automatica + loro impostazioni) ·
**account e dominio Windows** (join AD / Entra ID e trasferimento del profilo, stile User Profile Wizard).

## Come funziona

1. **Vecchio computer** → «Questo è il computer VECCHIO»: Wolmuti Migration Tool analizza il PC,
   mostra cosa trova (con le dimensioni) e chi fa la migrazione sceglie cosa portare.
   Crea poi un *pacchetto* su un disco esterno o in una cartella di rete.
2. **Nuovo computer** → «Questo è il computer NUOVO»: scegli il pacchetto e cosa
   importare. Alla fine trovi sulla Scrivania un **report HTML** stampabile, con la
   lista delle cose da fare e dei programmi da installare.

I dati originali non vengono mai modificati e sul nuovo computer nessun file
viene sovrascritto: se c'è già un file con lo stesso nome, la copia migrata
viene rinominata, per esempio `Preventivo (migrato).docx`.

## Cosa trasferisce

| Modulo | Contenuto | Note |
|---|---|---|
| File personali | Scrivania, Documenti, Download, Immagini, Musica, Video + cartelle aggiunte a mano | Riconosce le cartelle reindirizzate su OneDrive e quelle con nome localizzato di Linux (`~/Scrivania`, `~/Documenti`…) |
| Browser | Preferiti di Chrome, Edge, Brave, Vivaldi, Opera, Chromium, Safari | Convertiti in HTML standard, importabile in qualsiasi browser |
| | **Firefox: profilo completo** | Preferiti, password, cronologia, estensioni. Diventa il profilo predefinito |
| Posta | **Thunderbird: profilo completo**, archivi PST di Outlook | Spiega come aprire i PST su ogni sistema |
| Sfondo e font | Sfondo della scrivania, font installati dall'utente | Sfondo applicato in automatico (Windows, macOS, GNOME, KDE) |
| Programmi | Inventario dei programmi e alternative per il nuovo sistema | Installati **durante l'importazione** (winget, Homebrew, Flatpak); da Windows a Windows propone tutto ciò che `winget export` riconosce |
| Impostazioni dei programmi | VS Code (+ estensioni), LibreOffice, modelli Office, firme Outlook, dizionario Office, FileZilla, Notepad++, KeePassXC, PuTTY (→ `~/.ssh/config` su Mac/Linux), chiavi SSH, Git | Le configurazioni già presenti restano come `.bak-umt`; ciò che non si applica al nuovo sistema finisce in Documenti con istruzioni |

### Pacchetto cifrato
Spuntando «Proteggi con password», ogni file viene cifrato con AES-256-GCM (chiave da password con scrypt), anche i **nomi** dei file sono nascosti e il manifest è cifrato. File manomessi o troncati vengono riconosciuti. All'importazione Wolmuti Migration Tool chiede la password, decifra in una cartella temporanea sullo stesso disco (i file poi vengono spostati, non duplicati) e la cancella alla fine. Senza password i dati non sono recuperabili.

### Anteprima
Prima di esportare e prima di importare Wolmuti Migration Tool mostra cosa farà: destinazione di ogni cartella, quanti file con lo stesso nome verranno rinominati, quale profilo Firefox/Thunderbird diventa predefinito, quali configurazioni vengono sostituite, quali programmi installare (con le caselle).

### Account e dominio (Windows)
Terzo pulsante nella schermata iniziale (serve l'avvio come amministratore; il pulsante «Riavvia come amministratore» apre la finestra UAC):

| Caso | Come |
|---|---|
| Locale → dominio AD | Ricerca del SID via LDAP con le credenziali fornite, `Add-Computer`, riassegnazione del profilo |
| Dominio → altro dominio | Come sopra, con le credenziali del vecchio dominio per uscirne in modo pulito |
| Locale/AD → Entra ID | Join con pacchetto `.ppkg` (silenzioso) o dalle Impostazioni di Windows; SID calcolato dall'Object ID dell'utente, oppure preso dal profilo se l'utente ha già fatto accesso |
| Dominio → locale | Crea l'account locale, riassegna il profilo, poi esce dal dominio |
| Solo profilo | Riassegna un profilo a qualunque altro account |

Riassegnazione: backup di `ProfileList` → permessi sulla cartella (icacls) → permessi su NTUSER.DAT/UsrClass.dat (anche chiavi con ereditarietà bloccata) → associazione del SID → disattivazione del vecchio account → utente proposto all'accesso. Prima c'è un punto di ripristino, e ogni migrazione si annulla con «Annulla una migrazione precedente». Le password passano a PowerShell via standard input, mai sulla riga di comando.

**Da provare prima su una macchina virtuale con snapshot**: la logica è testata con PowerShell simulato, non ancora su un dominio reale.

### Problemi tra sistemi gestiti in automatico
- **Nomi non validi su Windows** (`: ? * " < > |`, `CON`, `NUL`, punti finali): vengono adattati.
- **Maiuscole e minuscole**: `Foto.jpg` e `foto.jpg` da Linux non si sovrascrivono su Windows o Mac; la seconda diventa `foto (2).jpg`.
- **Pacchetto su exFAT/NTFS**: i nomi vengono resi sicuri dentro il pacchetto e quelli originali ricostruiti all'importazione.
- **Collegamenti Internet**: `.url` (Windows), `.webloc` (Mac) e `.desktop` (Linux) vengono convertiti nel formato del nuovo sistema.
- **Collegamenti a programmi** (`.lnk` su Mac/Linux, lanciatori Linux su Windows): vengono saltati e segnalati nel report.
- **File di sistema** (Thumbs.db, desktop.ini, .DS_Store, `~$` di Office): vengono ignorati.
- **Firefox/Thunderbird**: i percorsi assoluti del vecchio sistema vengono tolti da `prefs.js`; `profiles.ini`/`installs.ini` vengono aggiornati, con un backup `.bak-umt`.
- **Spazio**: viene controllato prima di iniziare. Se il disco è FAT32 e c'è un file oltre i 4 GB, compare un messaggio chiaro.
- **Percorsi oltre 260 caratteri** su Windows: vengono segnalati.

### Limiti da conoscere (spiegati anche nel report)
- Le **password di Chrome/Edge** sono cifrate dal sistema operativo e non si possono copiare: vanno esportate in CSV dal browser oppure si usa la sincronizzazione dell'account.
- I **programmi** non si copiano: si reinstallano, e licenze e attivazioni vanno gestite a parte.
- La **libreria di Foto di macOS** va esportata da Foto prima della migrazione.
- Il pacchetto **non è cifrato**: va cancellato dopo la verifica.

## Lingua / Language

La lingua si sceglie da sola in base a quella del sistema operativo: italiano se Windows/macOS/Linux è in italiano, inglese altrimenti. Dal menu **Lingua / Language** si può forzare *Italiano* o *English* (o tornare ad *Automatica*); la scelta viene ricordata e il programma si riavvia nella nuova lingua. Anche il report, il LEGGIMI/README del pacchetto e i messaggi di errore seguono la lingua.

Per aggiungere una lingua: copia `umt/dati/en.json` in `umt/dati/<codice>.json`, traduci i valori (le chiavi sono i testi italiani; `{}` è il valore inserito dal programma) e aggiungi il codice a `LINGUE` in `umt/i18n.py`.

*The interface is in Italian on Italian systems and in English everywhere else; use the **Lingua / Language** menu to choose manually.*

## Avvio rapido

| | Provarlo subito (serve Python) | Creare l'eseguibile da distribuire |
|---|---|---|
| **Windows** | doppio clic su `AVVIA (Windows).bat` | doppio clic su `CREA EXE (Windows).bat` → `dist\WolmutiMigrationTool.exe` |
| **Mac / Linux** | `./avvia.sh` | `./crea-eseguibile.sh` |

`WolmutiMigrationTool.exe` è un **unico file portatile**: copialo sulla stessa chiavetta del pacchetto e lancialo su qualsiasi PC Windows 10/11, senza installare niente.
Con GitHub, il file `.github/workflows/compila.yml` compila in automatico le versioni per Windows, Mac e Linux.

## Avvio in sviluppo

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m umt                 # interfaccia grafica
python -m umt scansiona       # riga di comando: cosa c'è da migrare
python -m umt esporta /media/usb --cifra
python -m umt --dominio       # apre subito «Account e dominio» (Windows)
python -m umt importa /media/usb/Wolmuti Migration Tool-PC-UFFICIO-2026-12-10_2215
python -m pytest                    # test con home simulate Windows/Mac/Linux
```

## Creare gli eseguibili

Ogni eseguibile va compilato **sul sistema di destinazione**, perché PyInstaller non fa compilazione incrociata:

```bash
pip install pyinstaller
pyinstaller build/umt.spec
```

- **Windows** → `dist/WolmutiMigrationTool.exe`. Per evitare gli avvisi di SmartScreen serve una firma digitale (certificato di firma del codice).
- **macOS** → `dist/WolmutiMigrationTool.app`. Per distribuirla serve firmarla e notarizzarla con un Apple Developer ID. Per leggere i preferiti di Safari l'utente deve concedere «Accesso completo al disco».
- **Linux** → `dist/Wolmuti Migration Tool/Wolmuti Migration Tool`. In alternativa si può distribuire come AppImage.

## Personalizzazione

- `umt/dati/marchio.json`: nome e contatti della tua attività, che compaiono nel report consegnato al cliente.
- `umt/dati/equivalenti.json`: catalogo dei programmi e delle loro alternative (46 voci). Puoi aggiungere i software usati dai tuoi clienti. **Prima di distribuire verifica gli ID winget/brew/flatpak.**

## Struttura

```
umt/
  sistema.py      OS, cartelle utente (XDG, OneDrive, Known Folders)
  compat.py       nomi file, collegamenti, file di sistema
  pacchetto.py    formato del pacchetto (manifest.json + dati/)
  motore.py       scansione / esportazione / importazione
  report.py       report HTML finale
  cifratura.py    AES-256-GCM a blocchi + scrypt
  i18n.py         lingua (automatica / menu) e traduzioni (dati/en.json)
  gui.py          procedura guidata PySide6
  gui_dominio.py  pagine «Account e dominio»
  windows/dominio.py  join AD/Entra, riassegnazione profilo, ripristino
  moduli/         cartelle, browser, mozilla, email, aspetto, app, impostazioni_app
tests/            test end-to-end
```

Per aggiungere un modulo si crea una sottoclasse di `Modulo`, con i metodi `rileva`, `esporta` e `importa`, e la si registra in `moduli/__init__.py`.

## Idee per le prossime versioni
- Trasferimento diretto in rete tra i due PC, senza disco esterno.
- Reti Wi-Fi e stampanti.
- Firme email e account di posta di Outlook/Mail.
- Traduzione in inglese.

## Licenza / License

Copyright © 2026 wolmuti.

Questo programma è software libero: puoi ridistribuirlo e/o modificarlo secondo i termini della GNU General Public License, versione 3 o (a tua scelta) successiva. È distribuito senza alcuna garanzia. Il testo completo è nel file [LICENSE](LICENSE).

*This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License, version 3 or later. It comes with no warranty. See [LICENSE](LICENSE).*
