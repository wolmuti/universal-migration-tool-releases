"""Statistiche d'uso anonime, riutilizzabili in tutti i tuoi programmi.

Cosa viene inviato (solo con il consenso dell'utente):
    app, versione, identificativo casuale dell'installazione (UUID generato al primo
    avvio, non legato all'hardware né alla persona), sistema operativo e sua versione,
    architettura, lingua e paese impostati nel sistema, tipo di evento.
Cosa NON viene inviato: nomi, utenti, nomi dei computer, file, percorsi, indirizzi email.
Il server (ping.php) non salva l'indirizzo IP.

Uso in un altro programma:
    from statistiche import Statistiche
    s = Statistiche("mio-programma", "1.0", "https://miosito.it/stats/ping.php", cartella_impostazioni)
    if s.consenso is None: ...chiedi all'utente... s.imposta_consenso(True/False)
    s.invia("avvio")
"""
from __future__ import annotations

import json
import locale
import platform
import threading
import time
import urllib.request
import uuid
from pathlib import Path

INTERVALLO_AVVIO = 20 * 3600     # "avvio" al massimo una volta ogni 20 ore


def descrizione_sistema() -> dict:
    s = platform.system()
    if s == "Windows":
        os_, ver = "windows", platform.version()               # es. 10.0.26100
        try:
            build = int(ver.split(".")[2])
            nome = "Windows 11" if build >= 22000 else f"Windows {platform.release()}"
            os_v = f"{nome} ({build})"
        except (IndexError, ValueError):
            os_v = f"Windows {platform.release()}"
    elif s == "Darwin":
        os_, os_v = "mac", f"macOS {platform.mac_ver()[0]}"
    elif s == "Linux":
        os_ = "linux"
        try:
            os_v = platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
        except (OSError, AttributeError):
            os_v = "Linux"
    else:
        os_, os_v = "altro", s
    arch = platform.machine().lower().replace("x86_64", "amd64").replace("aarch64", "arm64")
    return {"os": os_, "os_versione": os_v[:60], "arch": arch[:16]}


def lingua_e_paese() -> tuple[str, str]:
    """Dalle impostazioni internazionali del sistema (non dall'indirizzo IP)."""
    try:
        from PySide6.QtCore import QLocale
        loc = QLocale.system()
        codice = loc.name()                                  # es. it_IT
    except Exception:
        codice = (locale.getlocale()[0] or "")
    parti = codice.replace("-", "_").split("_")
    lingua = parti[0].lower()[:2] if parti and len(parti[0]) >= 2 else ""
    paese = parti[1].upper()[:2] if len(parti) > 1 and len(parti[1]) == 2 else ""
    return lingua, paese


class Statistiche:
    def __init__(self, app: str, versione: str, url: str, cartella_impostazioni: Path):
        self.app, self.versione, self.url = app, versione, (url or "").strip()
        self._file = Path(cartella_impostazioni) / "statistiche.json"
        self._stato = self._leggi()

    # ---- stato locale ----------------------------------------------------------------
    def _leggi(self) -> dict:
        try:
            return json.loads(self._file.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _salva(self) -> None:
        try:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self._stato, indent=2), encoding="utf-8")
        except OSError:
            pass

    @property
    def configurate(self) -> bool:
        return self.url.startswith("https://") or self.url.startswith("http://127.0.0.1") \
            or self.url.startswith("http://localhost")

    @property
    def consenso(self) -> bool | None:
        """None = non ancora chiesto."""
        return self._stato.get("consenso")

    def imposta_consenso(self, si: bool) -> None:
        self._stato["consenso"] = bool(si)
        if not si:
            self._stato.pop("id", None)          # revocando si cancella anche l'identificativo
        self._salva()

    @property
    def id(self) -> str:
        if "id" not in self._stato:
            self._stato["id"] = str(uuid.uuid4())
            self._salva()
        return self._stato["id"]

    # ---- invio -----------------------------------------------------------------------
    def dati(self, evento: str) -> dict:
        lingua, paese = lingua_e_paese()
        return {"app": self.app, "versione": self.versione, "id": self.id, "evento": evento,
                **descrizione_sistema(), "lingua": lingua, "paese": paese}

    def invia(self, evento: str = "avvio", attendi: bool = False) -> bool:
        """Invia in background; non blocca mai il programma e ignora gli errori di rete."""
        if not self.configurate or self.consenso is not True:
            return False
        if evento == "avvio":
            ora = time.time()
            if ora - self._stato.get("ultimo_avvio", 0) < INTERVALLO_AVVIO:
                return False
            self._stato["ultimo_avvio"] = ora
            self._salva()
        corpo = json.dumps(self.dati(evento)).encode("utf-8")

        def manda():
            try:
                req = urllib.request.Request(self.url, data=corpo, method="POST", headers={
                    "Content-Type": "application/json", "User-Agent": f"{self.app}/{self.versione}"})
                urllib.request.urlopen(req, timeout=5).close()
            except Exception:
                pass
        t = threading.Thread(target=manda, daemon=True)
        t.start()
        if attendi:
            t.join(6)
        return True
