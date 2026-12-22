"""Migrazione da un disco esterno: il vecchio PC non si avvia più, ma il suo disco
si collega al nuovo (box USB, adattatore SATA/NVMe, Mac in modalità disco condiviso).

Si legge tutto dal disco, senza avviare il vecchio sistema:
* Windows: cartella Users e registro letto «a freddo» dai file NTUSER.DAT e SOFTWARE
  (programmi installati, cartelle spostate, sfondo, sessioni PuTTY, SID dei profili);
* macOS: /Users e /Applications del disco;
* Linux: /home e i lanciatori in /usr/share/applications del disco.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from .sistema import WINDOWS, MAC, LINUX

ESCLUSI_WINDOWS = {"public", "default", "default user", "all users", "defaultuser0",
                   "wdagutilityaccount", "desktop.ini"}
ESCLUSI_MAC = {"shared", "guest", ".localized"}


@dataclass
class UtenteSuDisco:
    nome: str
    home: Path
    sid: str = ""

    @property
    def etichetta(self) -> str:
        return self.nome + (f"  ({self.sid})" if self.sid else "")


# ---------------------------------------------------------------------------
# Riconoscimento del sistema sul disco
# ---------------------------------------------------------------------------
def _esiste(p: Path) -> bool:
    try:
        return p.exists()
    except OSError:
        return False


def _figlio(base: Path, nome: str) -> Path | None:
    """Trova una sottocartella ignorando maiuscole/minuscole (dischi NTFS letti da Linux/Mac)."""
    p = base / nome
    if _esiste(p):
        return p
    try:
        for c in base.iterdir():
            if c.name.lower() == nome.lower():
                return c
    except OSError:
        pass
    return None


def riconosci_disco(radice: Path) -> str | None:
    """Sistema operativo installato sul disco (o cartella) indicato."""
    radice = Path(radice)
    win = _figlio(radice, "Windows")
    if win and _figlio(win, "System32") and _figlio(radice, "Users"):
        return WINDOWS
    if _esiste(radice / "System" / "Library" / "CoreServices") and _esiste(radice / "Users"):
        return MAC
    if _esiste(radice / "etc" / "os-release") and _esiste(radice / "home"):
        return LINUX
    # l'operatore ha scelto direttamente la cartella di un utente
    if _figlio(radice, "NTUSER.DAT"):
        return WINDOWS
    if _esiste(radice / "Library" / "Preferences"):
        return MAC
    if _esiste(radice / ".config") or _esiste(radice / ".local"):
        return LINUX
    return None


def utenti_su_disco(radice: Path) -> tuple[str | None, list[UtenteSuDisco]]:
    radice = Path(radice)
    os_ = riconosci_disco(radice)
    if os_ is None:
        return None, []
    # cartella di un singolo utente
    if not (_figlio(radice, "Users") or _esiste(radice / "home")):
        return os_, [UtenteSuDisco(radice.name, radice)]
    out: list[UtenteSuDisco] = []
    if os_ == WINDOWS:
        sids = profili_windows(radice)
        users = _figlio(radice, "Users")
        for d in sorted(users.iterdir(), key=lambda p: p.name.lower()):
            if not d.is_dir() or d.name.lower() in ESCLUSI_WINDOWS or d.name.startswith("."):
                continue
            if not (_figlio(d, "NTUSER.DAT") or _figlio(d, "Desktop") or _figlio(d, "Documents")):
                continue
            out.append(UtenteSuDisco(d.name, d, sids.get(d.name.lower(), "")))
    elif os_ == MAC:
        for d in sorted((radice / "Users").iterdir()):
            if d.is_dir() and d.name.lower() not in ESCLUSI_MAC and not d.name.startswith("."):
                out.append(UtenteSuDisco(d.name, d))
    else:
        for d in sorted((radice / "home").iterdir()):
            if d.is_dir() and not d.name.startswith(".") and d.name != "lost+found":
                out.append(UtenteSuDisco(d.name, d))
    return os_, out


# ---------------------------------------------------------------------------
# Registro di Windows letto dai file (regipy)
# ---------------------------------------------------------------------------
def _hive(path: Path | None):
    if not path or not _esiste(path):
        return None
    try:
        from regipy.registry import RegistryHive
        return RegistryHive(str(path))
    except Exception:
        return None


def _chiave(hive, percorso: str):
    if hive is None:
        return None
    try:
        return hive.get_key("\\" + percorso.strip("\\"))
    except Exception:
        return None


def _valori(k) -> dict:
    if k is None:
        return {}
    try:
        return {v.name: v.value for v in k.iter_values()}
    except Exception:
        return {}


def _sottochiavi(k) -> list:
    if k is None:
        return []
    try:
        return list(k.iter_subkeys())
    except Exception:
        return []


def file_software(radice_sistema: Path) -> Path | None:
    p = radice_sistema
    for parte in ("Windows", "System32", "config", "SOFTWARE"):
        p = _figlio(p, parte) if p else None
    return p


def radice_da_home(home: Path) -> Path | None:
    """…/Users/mario → radice del disco (se c'è Windows)."""
    for c in [home.parent.parent, home.parent]:
        if riconosci_disco(c) == WINDOWS and _figlio(c, "Windows"):
            return c
    return None


def profili_windows(radice: Path) -> dict[str, str]:
    """{nome cartella in minuscolo: SID} dalla chiave ProfileList del registro."""
    out = {}
    k = _chiave(_hive(file_software(radice)), r"Microsoft\Windows NT\CurrentVersion\ProfileList")
    for sk in _sottochiavi(k):
        p = str(_valori(sk).get("ProfileImagePath", ""))
        if sk.name.startswith("S-1-5-21-") or sk.name.startswith("S-1-12-1-"):
            out[PureWindowsPath(p).name.lower()] = sk.name
    return out


_IGNORA = re.compile(r"update|runtime|redistributable|driver|\bsdk\b|language pack|hotfix", re.I)


def programmi_windows(radice: Path, home: Path | None) -> list[str]:
    nomi = set()
    sw = _hive(file_software(radice)) if radice else None
    rami = [(sw, r"Microsoft\Windows\CurrentVersion\Uninstall"),
            (sw, r"WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall")]
    if home:
        rami.append((_hive(_figlio(home, "NTUSER.DAT")), r"Software\Microsoft\Windows\CurrentVersion\Uninstall"))
    for hive, percorso in rami:
        for sk in _sottochiavi(_chiave(hive, percorso)):
            v = _valori(sk)
            nome = str(v.get("DisplayName") or "").strip()
            if not nome or str(v.get("SystemComponent", "0")) == "1" or v.get("ParentKeyName"):
                continue
            nomi.add(nome)
    return sorted(nomi)


def _mappa_percorso(valore: str, home: Path, radice: Path | None) -> Path | None:
    """Percorso scritto nel registro del vecchio PC → percorso sul disco collegato."""
    if valore.upper().startswith("%USERPROFILE%"):
        resto = [x for x in PureWindowsPath(valore[len("%USERPROFILE%"):].lstrip("\\/")).parts if x not in ("\\", "/")]
        return home.joinpath(*resto)
    pw = PureWindowsPath(valore)
    if pw.drive and radice is not None:
        return radice.joinpath(*pw.parts[1:])
    return None


def cartelle_spostate(home: Path) -> dict[str, Path]:
    """Cartelle Desktop/Documenti… spostate (es. su OneDrive), lette da NTUSER.DAT."""
    from .sistema import _WIN_REG
    k = _chiave(_hive(_figlio(home, "NTUSER.DAT")),
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
    val = _valori(k)
    radice = radice_da_home(home)
    out = {}
    for nostra, nome in _WIN_REG.items():
        if nome in val:
            p = _mappa_percorso(str(val[nome]), home, radice)
            if p is not None and _esiste(p):
                out[nostra] = p
    return out


def sfondo_windows(home: Path) -> Path | None:
    val = _valori(_chiave(_hive(_figlio(home, "NTUSER.DAT")), r"Control Panel\Desktop"))
    w = str(val.get("Wallpaper") or "")
    if w:
        p = _mappa_percorso(w, home, radice_da_home(home))
        if p and _esiste(p):
            return p
    return None


def sessioni_putty(home: Path) -> list[dict]:
    from urllib.parse import unquote
    k = _chiave(_hive(_figlio(home, "NTUSER.DAT")), r"Software\SimonTatham\PuTTY\Sessions")
    out = []
    for sk in _sottochiavi(k):
        v = _valori(sk)
        d = {"nome": unquote(sk.name), "host": v.get("HostName"), "utente": v.get("UserName"),
             "porta": v.get("PortNumber"), "protocollo": v.get("Protocol"), "chiave": v.get("PublicKeyFile")}
        if d["host"]:
            out.append({k2: v2 for k2, v2 in d.items() if v2 not in (None, "")})
    return out


def sid_profilo(home: Path) -> str:
    radice = radice_da_home(home)
    return profili_windows(radice).get(home.name.lower(), "") if radice else ""


# ---------------------------------------------------------------------------
# Programmi su dischi Mac e Linux
# ---------------------------------------------------------------------------
def programmi_mac(radice: Path | None, home: Path) -> list[str]:
    luoghi = [home / "Applications"] + ([radice / "Applications"] if radice else [])
    return sorted({p.stem for l in luoghi if _esiste(l) for p in l.glob("*.app")})


def programmi_linux(radice: Path | None, home: Path) -> list[str]:
    luoghi = [home / ".local/share/applications"]
    if radice:
        luoghi += [radice / "usr/share/applications", radice / "var/lib/flatpak/exports/share/applications",
                   radice / "var/lib/snapd/desktop/applications"]
    nomi = set()
    for l in luoghi:
        if not _esiste(l):
            continue
        for f in l.glob("*.desktop"):
            try:
                t = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if re.search(r"^NoDisplay\s*=\s*true", t, re.M | re.I):
                continue
            m = re.search(r"^Name\s*=\s*(.+)$", t, re.M)
            if m:
                nomi.add(m.group(1).strip())
    return sorted(nomi)


def radice_unix(home: Path, os_: str) -> Path | None:
    c = home.parent.parent
    return c if riconosci_disco(c) == os_ else None
