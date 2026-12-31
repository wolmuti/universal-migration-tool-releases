# Wolmuti Migration Tool (già Universal Migration Tool) – note per chi ci lavora (persone e Claude)

## Policy Wolmuti
Prima di ogni lavoro leggi le policy Wolmuti, scheda «Regole per i progetti»: https://claude.ai/artifact/8S5HisVaovg9Sp9y5Gu7rC

Applicale da solo a tutto ciò che crei o modifichi in questo progetto, senza chiedermi conferma per ognuna. Quello che esiste già e non le rispetta si corregge con la prossima versione. Prima di consegnare controlla l'elenco «Prima di pubblicare» e dimmi solo che cosa manca e perché.

Pubblica, cancella o cambia qualcosa sul sito vero solo dopo il mio sì. Le policy si modificano solo nel progetto POLICY WOLMUTI.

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
- `umt/i18n.py` + `umt/dati/{en,fr,pt,es}.json`: cinque lingue del sito, si parte in quella del computer
  (inglese se manca). **Tutti i testi visibili vanno scritti in italiano dentro `_()`** (o `N_()` nelle liste)
  e tradotti in tutti i file di lingua (chiave = testo italiano, `{}` = valore). `python tools/traduzioni.py`
  elenca quelli che mancano; il test `tests/test_policy.py` blocca la pubblicazione se ne manca uno.
- `umt/gui_tema.py`: colori, caratteri (Montserrat/Inter in `dati/caratteri`) e tema chiaro/scuro
  delle policy 11-12; la finestra (policy 16) ha il menu a sinistra e il piede con versione e lingua.
- Condizioni d'uso: `umt/dati/legale/` in 5 lingue, titolare Fly System di Toto Alex (policy 5);
  `VERSIONE_CONDIZIONI` in `wolmuti.py` va aumentata a ogni modifica. Componenti: `THIRD-PARTY.txt`.
- `umt/wolmuti.py` + `umt/dati/wolmuti.json`: servizi di wolmuti.com (API `wolmuti/v1` del modulo
  WordPress «Software wolmuti»): installazioni, uso giornaliero con consenso, nuove versioni, feedback.
  `umt/gui_beta.py`: condizioni della beta (`umt/dati/legale/`) e finestra Assistenza e feedback.
- `umt/offline.py`: lettura di un disco esterno (utenti, registro di Windows con regipy).
- `umt/moduli/profilo_completo.py`: intero profilo Windows, poi associato in «Account e dominio».
- `umt/dati/equivalenti.json`: catalogo dei programmi e degli equivalenti per ogni sistema.

- Video (`docs/video/`): `genera_video.py` crea presentazione e «Come iniziare» in 5 lingue da `testi/*.json` e dalle
  schermate vere, con il personaggio Wolmuti (`wolmuti/`, non si ridisegna), sottotitoli, miniature e testi per YouTube.
  I file `.mp4` non vanno nel repository; `video/` contiene miniature, sottotitoli e `youtube.md`. Per ora senza voce.
  Dopo il caricamento su YouTube si aggiornano i `video_*` di `umt/dati/wolmuti.json` («Come iniziare») e il sito.

## Regole
- Mai sovrascrivere i file dell'utente: in caso di conflitto si rinomina «(migrato)»; le
  configurazioni sostituite restano come `.bak-umt-…`.
- Errori di copia: si chiede all'operatore (Riprova / Ignora / Ignora tutti / Annulla), non si
  interrompe tutto.
- Prima di ogni operazione si mostra un'anteprima.
- Le password non vanno mai sulla riga di comando né nei log.

## Comandi
```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m umt                  # interfaccia grafica
python -m umt scansiona        # riga di comando
python -m pytest -q            # test (i test usano home simulate, UMT_LINGUA=it)
pyinstaller build/umt.spec     # eseguibile (si compila su ogni sistema)
```
Il codice vive ora in `wolmuti/wolmuti-migration-tool-releases` (cartella `sorgente/`, repository
pubblico): `.github/workflows/compila.yml` lì esegue test e controlli di sicurezza, compila Windows x64/ARM64,
macOS universale e Linux x64/ARM64 e mette i file in `v<versione>/` con licenza e SHA256 (`tools/file_versione.py`).
Una pull request compila e prova tutto senza pubblicare; si pubblica solo da `main`.
macOS: cryptography dalla 49 non esce più per Intel, quindi `build/macos-universale.sh` compila quella parte dal
codice ufficiale. Se cambia l'OpenSSL dei file ufficiali (note di versione di cryptography), aggiornarlo anche lì.

## Stato (dicembre 2026) e da fare
- Versione 0.6.0-beta.1 (nome Wolmuti Migration Tool, 5 lingue, nuova grafica). Prima: 0.5.0-beta.2. Test verdi su Windows/macOS/Linux; `prove.yml` (macchine vere): migrazioni
  incrociate cifrate verdi sui 3 sistemi. La prova del profilo Windows (`tests/e2e/profilo_windows.ps1`)
  ha trovato e fatto correggere 3 problemi; l'ultima correzione (permessi espliciti su NTUSER.DAT) va
  ancora verificata quando Actions riparte (minuti GitHub esauriti il 22/12).
- Pubblicazione: `compila.yml` su `main` mette i file in `v<versione>/` una sola volta per versione (wolmuti.com li
  scarica da lì, secondo la sua configurazione). Per pubblicare una modifica si aumenta il numero di versione.
- Sito: voce «universal-migration-tool» in Bacheca › Software wolmuti › Impostazioni; pagine
  /it/wolmuti-migration-tool/ e /en/wolmuti-migration-tool-en/ (e -fr, -pt, -es) (shortcode `wolmuti_download`).
- **Da provare su macchine reali**: parte dominio (su VM con dominio di prova), installazione
  programmi, migrazione completa Windows ↔ Mac ↔ Linux.
- Idee: trasferimento diretto in rete senza disco, Wi-Fi e stampanti, firma digitale degli
  eseguibili (Windows SmartScreen, notarizzazione Apple), revisione madrelingua dell'inglese.
- Versione: aggiornarla in `umt/__init__.py` e `pyproject.toml`, con una riga «Novità» nel README.
