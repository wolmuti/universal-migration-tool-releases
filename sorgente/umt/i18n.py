"""Lingua dell'interfaccia: le cinque lingue del sito wolmuti.com (italiano, inglese, francese,
portoghese, spagnolo). Si parte nella lingua del computer, in inglese se non è tra queste.

* La lingua si sceglie in Impostazioni o in fondo alla finestra e
  viene ricordata nelle impostazioni dell'utente.
* Il testo di riferimento nel codice è l'italiano, avvolto in _("…"). Le traduzioni
  sono in dati/<lingua>.json (chiave = testo italiano).
* Per i testi con valori variabili (f-string) la chiave contiene {} al posto dei valori:
  _(f"{n} file copiati") trova la voce "{} file copiati" e produce "{} files copied".

Per aggiungere una lingua basta creare dati/<codice>.json con le stesse chiavi e
aggiungerla a LINGUE.
"""
from __future__ import annotations

import json
import locale
import os
import platform
import re
import sys
from functools import lru_cache
from pathlib import Path

LINGUE = {"it": "Italiano", "en": "English", "fr": "Français", "pt": "Português", "es": "Español"}
PREDEFINITA_ESTERO = "en"
DATI = Path(__file__).resolve().parent / "dati"


# ---------------------------------------------------------------------------
# Impostazioni dell'utente
# ---------------------------------------------------------------------------
def cartella_impostazioni() -> Path:
    s = platform.system()
    if s == "Windows":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        return base / "UniversalMigrationTool"
    if s == "Darwin":
        return Path.home() / "Library" / "Application Support" / "Universal Migration Tool"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "universal-migration-tool"


def leggi_impostazioni() -> dict:
    try:
        return json.loads((cartella_impostazioni() / "impostazioni.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def salva_impostazione(chiave: str, valore) -> None:
    imp = leggi_impostazioni()
    imp[chiave] = valore
    d = cartella_impostazioni()
    d.mkdir(parents=True, exist_ok=True)
    (d / "impostazioni.json").write_text(json.dumps(imp, indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# Lingua del sistema
# ---------------------------------------------------------------------------
def lingua_sistema() -> str:
    """Codice a 2 lettere della lingua dell'interfaccia del sistema operativo."""
    try:
        if platform.system() == "Windows":
            import ctypes
            langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return "it" if (langid & 0x3FF) == 0x10 else _codice(locale.windows_locale.get(langid, "en"))
    except Exception:
        pass
    try:   # macOS e Linux con desktop: Qt legge le preferenze del sistema
        from PySide6.QtCore import QLocale
        ui = QLocale.system().uiLanguages()
        if ui:
            return _codice(ui[0])
    except Exception:
        pass
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        if os.environ.get(var):
            return _codice(os.environ[var])
    try:
        return _codice(locale.getlocale()[0] or "en")
    except Exception:
        return "en"


def _codice(s: str) -> str:
    return re.split(r"[-_.:]", s.strip().lower() or "en")[0]


def scelta_utente() -> str:
    """'auto' o uno dei codici di LINGUE."""
    v = leggi_impostazioni().get("lingua", "auto")
    return v if v in LINGUE or v == "auto" else "auto"


def risolvi() -> str:
    forzata = os.environ.get("UMT_LINGUA")
    if forzata in LINGUE:
        return forzata
    s = scelta_utente()
    if s != "auto":
        return s
    sis = lingua_sistema()
    return sis if sis in LINGUE else PREDEFINITA_ESTERO


LINGUA = risolvi()


# ---------------------------------------------------------------------------
# Traduzione
# ---------------------------------------------------------------------------
@lru_cache(maxsize=4)
def _tabelle(lingua: str):
    if lingua == "it":
        return {}, []
    try:
        testi = json.loads((DATI / f"{lingua}.json").read_text(encoding="utf-8"))["testi"]
    except Exception:
        return {}, []
    modelli = []
    for it, tr in testi.items():
        if "{}" in it:
            parti = it.split("{}")
            rx = "^" + "(.*?)".join(re.escape(p) for p in parti) + "$"
            modelli.append((re.compile(rx, re.S), tr, sum(len(p) for p in parti)))
    modelli.sort(key=lambda m: -m[2])                 # i modelli più specifici prima
    return testi, modelli


def traduci(testo, lingua: str | None = None):
    if not isinstance(testo, str):
        return testo
    lingua = lingua or LINGUA
    if lingua == "it" or not testo:
        return testo
    esatte, modelli = _tabelle(lingua)
    t = esatte.get(testo)
    if t is not None:
        return t
    for rx, tr, _peso in modelli:
        m = rx.match(testo)
        if m:
            valori = [esatte.get(g, g) for g in m.groups()]
            try:
                return tr.format(*valori)
            except (IndexError, KeyError, ValueError):
                return testo
    return testo


_ = traduci


def N_(testo: str) -> str:
    """Segna un testo da tradurre più tardi (liste costanti): il controllo delle traduzioni lo trova."""
    return testo


def imposta(lingua: str) -> None:
    """Cambia lingua per i testi generati da qui in poi (usato dai test)."""
    global LINGUA
    LINGUA = lingua if lingua in LINGUE else PREDEFINITA_ESTERO


def riavvia_programma() -> None:
    """Riavvia l'applicazione (serve dopo il cambio di lingua)."""
    from PySide6.QtCore import QProcess
    if getattr(sys, "frozen", False):
        QProcess.startDetached(sys.executable, [])
    else:
        QProcess.startDetached(sys.executable, ["-m", "umt"])
