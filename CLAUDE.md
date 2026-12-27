# Universal Migration Tool – note per chi ci lavora (persone e Claude)

Programma desktop gratuito (GPL v3) che migra i dati di un utente dal vecchio al nuovo
computer tra Windows, macOS e Linux, in tutte le direzioni. Lo usano tecnici dell'assistenza
e utenti finali. Pubblicato su wolmuti.com.

## Come è fatto
- Python 3.10+, interfaccia **PySide6 (Qt)** in stile Fusion, una procedura guidata a pagine.
- Due fasi: sul PC vecchio **esporta** un *pacchetto* (cartella con `manifest.json` + `dati/`,
  di solito cifrato AES-256-GCM con password); sul PC nuovo lo **importa**.
- `umt/moduli/`: un modulo per area, con i metodi `rileva` / `esporta` / `importa` / `anteprima`
  - `cartelle` file personali · `browser` preferiti + profilo Firefox · `email` Thunderbird + PST
  - `aspetto` sfondo e font · `app` programmi (scelta singola, installazione con winget/brew/flatpak)
  - `impostazioni_app` configurazioni (VS Code, LibreOffice, Office, FileZilla, PuTTY→ssh, SSH, Git…)
- `umt/windows/dominio.py` + `umt/gui_dominio.py`: join AD / Entra ID e riassegnazione del profilo
  (stile User Profile Wizard) tramite script PowerShell passati su stdin.
- `umt/compat.py`: nomi file tra sistemi (caratteri vietati, maiuscole/minuscole, collegamenti).
- `umt/cifratura.py`: AES-256-GCM a blocchi da 1 MB, chiave da password con scrypt, nomi opachi.
- `umt/i18n.py` + `umt/dati/en.json`: italiano automatico sui PC italiani, inglese altrove,
  menu «Lingua / Language». **Tutti i testi visibili vanno scritti in italiano dentro `_()`**
  e la traduzione inglese aggiunta in `umt/dati/en.json` (chiave = testo italiano, `{}` = valore).
- `umt/wolmuti.py` + `umt/dati/wolmuti.json`: servizi di wolmuti.com (API `wolmuti/v1` del modulo
  WordPress «Software wolmuti»): installazioni, uso giornaliero con consenso, nuove versioni, feedback.
  `umt/gui_beta.py`: condizioni della beta (`umt/dati/legale/`) e finestra Assistenza e feedback.
- `umt/offline.py`: lettura di un disco esterno (utenti, registro di Windows con regipy).
- `umt/moduli/profilo_completo.py`: intero profilo Windows, poi associato in «Account e dominio».
- `umt/dati/equivalenti.json`: catalogo dei programmi e degli equivalenti per ogni sistema.

## Regole
- Mai sovrascrivere i file dell'utente: in caso di conflitto si rinomina «(migrato)»; le
  configurazioni sostituite restano come `.bak-umt-…`.
- Errori di copia: si chiede all'operatore (Riprova / Ignora / Ignora tutti / Annulla), non si
  interrompe tutto.
- Prima di ogni operazione si mostra un'anteprima.
- Le password non vanno mai sulla riga di comando né nei log.
- Video: la voce narrante è sempre **CoachD** (ElevenLabs, voice_id `ZkghUkL4ZyogQtQ5KFG8`), in tutti i video e in tutte le lingue. Modello
  `eleven_v4` con indicazioni di recitazione (`[warmly]`, `[excited]`…): con `eleven_multilingual_v2` è piatta. In inglese
  il nome si scrive «Wolmooti» nel testo da leggere.

## Comandi
```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m umt                  # interfaccia grafica
python -m umt scansiona        # riga di comando
python -m pytest -q            # test (i test usano home simulate, UMT_LINGUA=it)
pyinstaller build/umt.spec     # eseguibile (si compila su ogni sistema)
```
GitHub Actions (`.github/workflows/compila.yml`) esegue i test e compila Windows, macOS e Linux
a ogni push: gli eseguibili sono negli «Artifacts» dell'esecuzione.

## Stato (dicembre 2026) e da fare
- Versione 0.5.0-beta.1. Test verdi su Windows/macOS/Linux; `prove.yml` (macchine vere): migrazioni
  incrociate cifrate verdi sui 3 sistemi. La prova del profilo Windows (`tests/e2e/profilo_windows.ps1`)
  ha trovato e fatto correggere 3 problemi; l'ultima correzione (permessi espliciti su NTUSER.DAT) va
  ancora verificata quando Actions riparte (minuti GitHub esauriti il 22/12).
- Release: tag `v*` → `compila.yml` crea una bozza di release con i file; vanno copiati in
  `wolmuti/universal-migration-tool-releases` nella cartella `v<versione>/` (wolmuti.com li scarica da lì).
- Sito: voce «universal-migration-tool» in Bacheca › Software wolmuti › Impostazioni; pagine
  /it/universal-migration-tool/ e /en/universal-migration-tool-en/ (shortcode `wolmuti_download`).
- **Da provare su macchine reali**: parte dominio (su VM con dominio di prova), installazione
  programmi, migrazione completa Windows ↔ Mac ↔ Linux.
- Idee: trasferimento diretto in rete senza disco, Wi-Fi e stampanti, firma digitale degli
  eseguibili (Windows SmartScreen, notarizzazione Apple), revisione madrelingua dell'inglese.
- Versione: aggiornarla in `umt/__init__.py` e `pyproject.toml`, con una riga «Novità» nel README.
