"""Rilevamento del sistema operativo e dei percorsi dell'utente.

Tutti i percorsi passano da un `Profilo`, così lo stesso codice funziona sul
computer reale e su "home" simulate nei test.
"""
from __future__ import annotations
from .i18n import _

import os
import platform
import re
import socket
import getpass
from dataclasses import dataclass, field
from pathlib import Path

WINDOWS, MAC, LINUX = "windows", "mac", "linux"
NOMI_OS = {WINDOWS: "Windows", MAC: "macOS", LINUX: "Linux"}

# Chiavi standard delle cartelle utente, uguali su tutti i sistemi.
CARTELLE = ["desktop", "documenti", "download", "immagini", "musica", "video"]
ETICHETTE_CARTELLE = {
    "desktop": _("Scrivania"), "documenti": _("Documenti"), "download": _("Download"),
    "immagini": _("Immagini"), "musica": _("Musica"), "video": _("Video"),
}

_NOMI_DEFAULT = {
    WINDOWS: {"desktop": "Desktop", "documenti": "Documents", "download": "Downloads",
              "immagini": "Pictures", "musica": "Music", "video": "Videos"},
    MAC: {"desktop": "Desktop", "documenti": "Documents", "download": "Downloads",
          "immagini": "Pictures", "musica": "Music", "video": "Movies"},
    LINUX: {"desktop": "Desktop", "documenti": "Documents", "download": "Downloads",
            "immagini": "Pictures", "musica": "Music", "video": "Videos"},
}
_XDG_CHIAVI = {"desktop": "XDG_DESKTOP_DIR", "documenti": "XDG_DOCUMENTS_DIR",
               "download": "XDG_DOWNLOAD_DIR", "immagini": "XDG_PICTURES_DIR",
               "musica": "XDG_MUSIC_DIR", "video": "XDG_VIDEOS_DIR"}
# GUID delle "Known Folders" di Windows nel registro (User Shell Folders)
_WIN_REG = {"desktop": "Desktop", "documenti": "Personal",
            "download": "{374DE290-123F-4565-9164-39C4925E467B}",
            "immagini": "My Pictures", "musica": "My Music", "video": "My Video"}


def os_corrente() -> str:
    s = platform.system()
    if s == "Windows":
        return WINDOWS
    if s == "Darwin":
        return MAC
    return LINUX


@dataclass
class Profilo:
    """Utente di un computer: sistema operativo + cartella home."""
    os: str
    home: Path
    reale: bool = False          # False = home simulata (nessun comando di sistema)
    nome_computer: str = ""
    utente: str = ""
    radice: Path | None = None   # disco esterno: radice del vecchio sistema (offline)
    _cache: dict = field(default_factory=dict, repr=False)

    @property
    def offline(self) -> bool:
        """True se si legge da un disco esterno (il vecchio PC non è avviato)."""
        return self.radice is not None

    @classmethod
    def da_disco(cls, home: Path, os_: str, radice: Path | None = None) -> "Profilo":
        home = Path(home)
        return cls(os=os_, home=home, reale=False, nome_computer=_("disco esterno"),
                   utente=home.name, radice=Path(radice) if radice else home.parent.parent)

    @classmethod
    def corrente(cls) -> "Profilo":
        return cls(os=os_corrente(), home=Path.home(), reale=True,
                   nome_computer=socket.gethostname(), utente=getpass.getuser())

    # ---- percorsi di base ---------------------------------------------------
    @property
    def appdata(self) -> Path:          # Windows %APPDATA%
        if self.reale and os.environ.get("APPDATA"):
            return Path(os.environ["APPDATA"])
        return self.home / "AppData" / "Roaming"

    @property
    def localappdata(self) -> Path:     # Windows %LOCALAPPDATA%
        if self.reale and os.environ.get("LOCALAPPDATA"):
            return Path(os.environ["LOCALAPPDATA"])
        return self.home / "AppData" / "Local"

    @property
    def app_support(self) -> Path:      # macOS ~/Library/Application Support
        return self.home / "Library" / "Application Support"

    @property
    def config(self) -> Path:           # Linux ~/.config
        if self.reale and os.environ.get("XDG_CONFIG_HOME"):
            return Path(os.environ["XDG_CONFIG_HOME"])
        return self.home / ".config"

    # ---- cartelle utente ----------------------------------------------------
    def cartelle_utente(self) -> dict[str, Path]:
        if "cartelle" not in self._cache:
            base = {k: self.home / v for k, v in _NOMI_DEFAULT[self.os].items()}
            if self.os == LINUX:
                base.update(self._xdg())
            elif self.os == WINDOWS:
                base.update(self._windows_known_folders())
                if self.offline:
                    from .offline import cartelle_spostate
                    base.update(cartelle_spostate(self.home))
            self._cache["cartelle"] = base
        return self._cache["cartelle"]

    def _xdg(self) -> dict[str, Path]:
        """Legge ~/.config/user-dirs.dirs (es. 'Scrivania', 'Documenti' su Linux in italiano)."""
        f = self.config / "user-dirs.dirs"
        trovate: dict[str, Path] = {}
        if not f.is_file():
            return trovate
        valori = {}
        for riga in f.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r'\s*(XDG_\w+_DIR)\s*=\s*"(.*)"\s*$', riga)
            if m:
                valori[m.group(1)] = m.group(2)
        for chiave, xdg in _XDG_CHIAVI.items():
            if xdg in valori:
                v = valori[xdg].replace("$HOME", str(self.home))
                p = Path(v)
                if p != self.home:          # XDG punta a $HOME = cartella disattivata
                    trovate[chiave] = p
        return trovate

    def _windows_known_folders(self) -> dict[str, Path]:
        """Gestisce cartelle spostate (es. Desktop/Documenti reindirizzati su OneDrive)."""
        trovate: dict[str, Path] = {}
        if self.reale:
            try:
                import winreg  # type: ignore
                chiave = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
                for nostra, nome in _WIN_REG.items():
                    try:
                        val, _tipo = winreg.QueryValueEx(chiave, nome)
                        trovate[nostra] = Path(os.path.expandvars(val))
                    except OSError:
                        pass
            except Exception:
                pass
        else:
            # Home simulata: se esiste la cartella su OneDrive la preferiamo
            od = self.home / "OneDrive"
            for k, v in _NOMI_DEFAULT[WINDOWS].items():
                if (od / v).is_dir() and not (self.home / v).is_dir():
                    trovate[k] = od / v
        return trovate

    def cartella(self, chiave: str) -> Path:
        return self.cartelle_utente()[chiave]

    # ---- descrizione --------------------------------------------------------
    def descrizione(self) -> dict:
        return {"os": self.os, "nome_os": NOMI_OS[self.os], "home": str(self.home),
                "computer": self.nome_computer, "utente": self.utente, "offline": self.offline,
                "versione_os": platform.platform() if self.reale else ""}


def dimensione_cartella(p: Path, escludi=None) -> tuple[int, int]:
    """(byte, numero file) senza seguire i collegamenti simbolici."""
    tot, n = 0, 0
    for radice, dirs, files in os.walk(p, followlinks=False):
        if escludi:
            dirs[:] = [d for d in dirs if not escludi(d, True)]
        for f in files:
            if escludi and escludi(f, False):
                continue
            fp = os.path.join(radice, f)
            try:
                if not os.path.islink(fp):
                    tot += os.path.getsize(fp)
                    n += 1
            except OSError:
                pass
    return tot, n


def formato_byte(n: float) -> str:
    for u in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024 or u == "TB":
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}".replace(".", ",")
        n /= 1024
    return str(n)
