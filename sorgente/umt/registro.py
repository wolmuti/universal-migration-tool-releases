"""Registro degli errori del programma (umt.log nella cartella delle impostazioni).
Si allega a una segnalazione solo se l'utente lo sceglie."""
from __future__ import annotations

import logging
import logging.handlers
import sys
from pathlib import Path

_log = logging.getLogger("umt")


def file_registro() -> Path:
    from .i18n import cartella_impostazioni
    return cartella_impostazioni() / "umt.log"


def avvia() -> None:
    if _log.handlers:
        return
    try:
        f = file_registro()
        f.parent.mkdir(parents=True, exist_ok=True)
        h = logging.handlers.RotatingFileHandler(f, maxBytes=512_000, backupCount=1, encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        _log.addHandler(h)
        _log.setLevel(logging.INFO)
        vecchio = sys.excepthook

        def eccezione(t, v, tb):
            _log.error("Eccezione non gestita", exc_info=(t, v, tb))
            vecchio(t, v, tb)
        sys.excepthook = eccezione
    except OSError:
        pass


def info(msg: str) -> None:
    _log.info(msg)


def errore(msg: str) -> None:
    _log.error(msg)


def coda(max_byte: int = 60_000) -> str:
    """Ultima parte del registro (per la segnalazione)."""
    try:
        dati = file_registro().read_bytes()[-max_byte:]
        return dati.decode("utf-8", errors="replace")
    except OSError:
        return ""


# ---------------------------------------------------------------------------
# Storico delle operazioni (pagina «Registro»): solo data, tipo, esito e un riepilogo,
# mai nomi di file o contenuti.
# ---------------------------------------------------------------------------
def file_storico() -> Path:
    return file_registro().with_name("storico.json")


def operazione(tipo: str, esito: str, riepilogo: str, report: str = "") -> None:
    """tipo: raccolta | importazione | installazione | account; esito: ok | avvisi | errore."""
    import datetime as dt
    import json
    try:
        voci = storico()
        voci.insert(0, {"quando": dt.datetime.now().isoformat(timespec="minutes"), "tipo": tipo,
                        "esito": esito, "riepilogo": riepilogo, "report": report})
        f = file_storico()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(voci[:200], ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass
    info(f"Operazione {tipo}: {esito} – {riepilogo}")


def storico() -> list[dict]:
    import json
    try:
        v = json.loads(file_storico().read_text(encoding="utf-8"))
        return v if isinstance(v, list) else []
    except (OSError, ValueError):
        return []
