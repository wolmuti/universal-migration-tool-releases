"""Collegamento ai servizi di wolmuti.com (modulo WordPress «Software wolmuti», lo stesso
usato da Gestionale Base):

    POST   /installazione   evento anonimo a ogni installazione o aggiornamento (disattivabile)
    POST   /ping            statistiche d'uso giornaliere, solo con il consenso dell'utente
    DELETE /ping?id=        cancellazione dei dati d'uso quando l'utente revoca il consenso
    GET    /versione?app=   ultima versione pubblicata (avviso nuove versioni)
    POST   /feedback        segnalazione a support@wolmuti.com

Nessun dato migrato, nome o percorso viene mai inviato. Gli errori di rete sono ignorati:
il programma funziona anche senza Internet.
"""
from __future__ import annotations

import datetime as dt
import json
import locale
import platform
import re
import threading
import urllib.parse
import urllib.request
import uuid
from functools import lru_cache
from pathlib import Path

from . import __version__, NOME_APP, i18n, registro

VERSIONE_CONDIZIONI = 2          # 2: titolare Fly System di Toto Alex, foro di Padova
CONFIG = Path(__file__).resolve().parent / "dati" / "wolmuti.json"


@lru_cache(maxsize=1)
def config() -> dict:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return {}


def pagina() -> str:
    c = config()
    return c.get(f"pagina_{i18n.LINGUA}") or c.get("pagina_en") or c.get("pagina_it", "https://wolmuti.com")


def video() -> str:
    """Video «Come iniziare» nella lingua del programma (si apre solo con un clic)."""
    c = config()
    return c.get(f"video_{i18n.LINGUA}") or c.get("video_en") or "https://www.youtube.com/@wolmuti"


MANUALI = {"it": "Manuale-Wolmuti-Migration-Tool-{v}-ITA.pdf", "en": "User-Guide-Wolmuti-Migration-Tool-{v}-ENG.pdf",
           "fr": "Guide-Wolmuti-Migration-Tool-{v}-FRA.pdf", "pt": "Manual-Wolmuti-Migration-Tool-{v}-POR.pdf",
           "es": "Manual-Wolmuti-Migration-Tool-{v}-ESP.pdf"}


def manuale() -> str:
    nome = MANUALI.get(i18n.LINGUA, MANUALI["en"]).format(v=__version__)
    return "https://wolmuti.com/scarica/" + nome


def privacy() -> str:
    c = config()
    return c.get(f"privacy_{i18n.LINGUA}") or c.get("privacy", "https://wolmuti.com")


# ---------------------------------------------------------------------------
# Impostazioni locali
# ---------------------------------------------------------------------------
def imp(chiave: str, predefinito=None):
    return i18n.leggi_impostazioni().get(chiave, predefinito)


def salva(chiave: str, valore) -> None:
    try:
        i18n.salva_impostazione(chiave, valore)
    except OSError:
        pass


def condizioni_accettate() -> bool:
    return int(imp("condizioni_versione", 0) or 0) >= VERSIONE_CONDIZIONI


def accetta_condizioni(statistiche_uso: bool) -> None:
    salva("condizioni_versione", VERSIONE_CONDIZIONI)
    imposta_statistiche_uso(statistiche_uso)
    registro.info("Condizioni beta accettate")


FILE_CONDIZIONI = {"it": "CONDIZIONI-IT.txt", "en": "CONDITIONS-EN.txt", "fr": "CONDITIONS-FR.txt",
                   "pt": "CONDICOES-PT.txt", "es": "CONDICIONES-ES.txt"}


def testo_condizioni(lingua: str | None = None) -> str:
    nome = FILE_CONDIZIONI.get(lingua or i18n.LINGUA, FILE_CONDIZIONI["en"])
    try:
        return (Path(__file__).resolve().parent / "dati" / "legale" / nome).read_text(encoding="utf-8")
    except OSError:
        return ""


# ---------------------------------------------------------------------------
# Dati tecnici (anonimi)
# ---------------------------------------------------------------------------
def sistema() -> str:
    s = platform.system()
    return {"Windows": "windows", "Darwin": "macos"}.get(s, "linux")


def arch() -> str:
    a = platform.machine().lower()
    return {"amd64": "x86_64", "x64": "x86_64", "aarch64": "arm64"}.get(a, a)[:20]


def paese() -> str:
    """Dalle impostazioni internazionali del computer, non dall'indirizzo IP."""
    codice = ""
    try:
        from PySide6.QtCore import QLocale
        codice = QLocale.system().name()
    except Exception:
        codice = locale.getlocale()[0] or ""
    m = re.search(r"[_-]([A-Za-z]{2})\b", codice or "")
    return m.group(1).upper() if m else ""


def descrizione_sistema() -> str:
    s = platform.system()
    if s == "Windows":
        try:
            build = int(platform.version().split(".")[2])
            return f"Windows {'11' if build >= 22000 else platform.release()} ({build})"
        except (IndexError, ValueError):
            return f"Windows {platform.release()}"
    if s == "Darwin":
        return f"macOS {platform.mac_ver()[0]}"
    try:
        return platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
    except (OSError, AttributeError):
        return "Linux"


# ---------------------------------------------------------------------------
# Rete
# ---------------------------------------------------------------------------
def _richiesta(metodo: str, percorso: str, dati: dict | None = None, timeout: int = 8) -> dict | None:
    base = config().get("api", "").rstrip("/")
    if not base:
        return None
    corpo = json.dumps(dati).encode("utf-8") if dati is not None else None
    req = urllib.request.Request(base + percorso, data=corpo, method=metodo, headers={
        "Content-Type": "application/json", "User-Agent": f"{config().get('app', 'umt')}/{__version__}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        testo = r.read().decode("utf-8", errors="replace")
    return json.loads(testo) if testo.strip().startswith("{") else {}


def _in_background(fn, *args):
    def corri():
        try:
            fn(*args)
        except Exception as e:                     # rete assente, sito non raggiungibile…
            registro.info(f"wolmuti.com non raggiungibile: {e}")
    t = threading.Thread(target=corri, daemon=True)
    t.start()
    return t


# ---- statistiche ---------------------------------------------------------------
def statistiche_installazione_attive() -> bool:
    return bool(imp("statistiche_installazione", True))


def statistiche_uso_attive() -> bool:
    return bool(imp("statistiche_uso", False))


def imposta_statistiche_installazione(si: bool) -> None:
    salva("statistiche_installazione", bool(si))


def imposta_statistiche_uso(si: bool) -> None:
    vecchio_id = imp("id_uso")
    salva("statistiche_uso", bool(si))
    if not si and vecchio_id:
        salva("id_uso", None)
        _in_background(_richiesta, "DELETE", "/ping?" + urllib.parse.urlencode({"id": vecchio_id}))


def all_avvio(attendi: bool = False):
    """Evento di installazione/aggiornamento (una volta per versione) e ping giornaliero."""
    app = config().get("app", "universal-migration-tool")
    precedente = imp("ultima_versione")
    lavori = []
    if precedente != __version__:
        salva("ultima_versione", __version__)
        if statistiche_installazione_attive():
            dati = {"app": app, "evento": "aggiornamento" if precedente else "installazione",
                    "versione": __version__, "versione_precedente": precedente or "",
                    "os": sistema(), "arch": arch(), "lingua": i18n.LINGUA, "paese": paese()}
            lavori.append(_in_background(_richiesta, "POST", "/installazione", dati))
    oggi = dt.date.today().isoformat()
    if statistiche_uso_attive() and imp("ultimo_ping") != oggi:
        if not imp("id_uso"):
            salva("id_uso", str(uuid.uuid4()))
        salva("ultimo_ping", oggi)
        dati = {"id": imp("id_uso"), "app": app, "versione": __version__, "os": sistema(),
                "arch": arch(), "modalita": "", "paese": paese()}
        lavori.append(_in_background(_richiesta, "POST", "/ping", dati))
    if attendi:
        for t in lavori:
            t.join(10)
    return lavori


def _num(v: str) -> tuple:
    """'0.5.0-beta.2' → confrontabile; una beta viene prima della versione definitiva."""
    base, _, pre = v.lstrip("v").partition("-")
    n = tuple(int(x) for x in re.findall(r"\d+", base)[:3])
    p = tuple(int(x) for x in re.findall(r"\d+", pre)) if pre else (10 ** 6,)
    return n + p


def nuova_versione(timeout: int = 6) -> dict | None:
    """{'versione':…, 'pagina':…} se sul sito c'è una versione più recente."""
    try:
        r = _richiesta("GET", "/versione?" + urllib.parse.urlencode({"app": config().get("app", "")}),
                       timeout=timeout)
    except Exception:
        return None
    if r and r.get("versione") and _num(r["versione"]) > _num(__version__):
        return r
    return None


# ---- segnalazioni ---------------------------------------------------------------
TIPI = ("problema", "feedback", "idea")


def componi_segnalazione(tipo: str, messaggio: str, nome: str = "", email: str = "",
                         includi_log: bool = False) -> dict:
    oggetto = f"[{NOME_APP} {__version__} BETA] {tipo}"
    righe = [f"Tipo: {tipo}", f"Programma: {NOME_APP} {__version__}", f"Sistema: {descrizione_sistema()} ({arch()})",
             f"Lingua: {i18n.LINGUA}"]
    if nome:
        righe.append(f"Nome: {nome}")
    if email:
        righe.append(f"Email: {email}")
    testo = "\n".join(righe) + "\n\n" + messaggio.strip() + "\n"
    if includi_log:
        log = registro.coda()
        testo += "\n--- registro (log) ---\n" + (log or "(vuoto)")
    return {"oggetto": oggetto, "testo": testo}


def invia_segnalazione(tipo: str, messaggio: str, nome: str = "", email: str = "",
                       includi_log: bool = False) -> int | None:
    """Restituisce il numero della segnalazione. Solleva un'eccezione se l'invio non riesce."""
    if tipo not in TIPI or len(messaggio.strip()) < 5:
        raise ValueError(i18n._("Scrivi almeno qualche parola."))
    r = componi_segnalazione(tipo, messaggio, nome, email, includi_log)
    dati = {"app": config().get("app"), "tipo": tipo, "messaggio": messaggio.strip(), "testo": r["testo"],
            "nome": nome, "email": email, "versione": __version__, "os": sistema(), "lingua": i18n.LINGUA}
    risposta = _richiesta("POST", "/feedback", dati, timeout=20)
    if not risposta or not risposta.get("ok"):
        raise OSError(str(risposta))
    registro.info(f"Segnalazione inviata #{risposta.get('id')}")
    return risposta.get("id")


def mailto_segnalazione(tipo: str, messaggio: str, nome: str = "", email: str = "") -> str:
    r = componi_segnalazione(tipo, messaggio, nome, email, False)
    return "mailto:{}?{}".format(config().get("email", "support@wolmuti.com"),
                                 urllib.parse.urlencode({"subject": r["oggetto"], "body": r["testo"][:1800]},
                                                        quote_via=urllib.parse.quote))
