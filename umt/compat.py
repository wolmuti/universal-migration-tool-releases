"""Compatibilità dei nomi file tra sistemi operativi.

Problemi tipici del passaggio:
* Windows vieta  < > : " / \\ | ? *  e nomi come CON, PRN, NUL, COM1…
* Windows e macOS non distinguono maiuscole/minuscole: 'Foto.jpg' e 'foto.jpg'
  da Linux finirebbero per sovrascriversi.
* File "spazzatura" di sistema (Thumbs.db, .DS_Store, desktop.ini…) non servono.
* I collegamenti .lnk di Windows non funzionano su Mac/Linux; i collegamenti
  Internet (.url / .webloc / .desktop) invece si possono convertire.
"""
from __future__ import annotations

import plistlib
import re
from pathlib import Path

from .sistema import WINDOWS, MAC, LINUX

SPAZZATURA = {"thumbs.db", "desktop.ini", ".ds_store", ".localized", "ehthumbs.db",
              "$recycle.bin", ".trash", ".trashes", ".spotlight-v100", ".fseventsd",
              ".directory", "system volume information"}
_WIN_VIETATI = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_WIN_RISERVATI = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)),
                  *(f"lpt{i}" for i in range(1, 10))}
MAX_PATH_WINDOWS = 260
LIMITE_FAT32 = 4 * 1024 ** 3 - 1


def e_spazzatura(nome: str, cartella: bool = False) -> bool:
    n = nome.lower()
    if n in SPAZZATURA:
        return True
    if n.startswith("._"):            # AppleDouble di macOS
        return True
    if n.startswith("~$"):            # file di blocco di Office
        return True
    return False


def nome_sicuro(nome: str, os_dest: str) -> str:
    """Rende un nome file valido sul sistema di destinazione."""
    if os_dest == WINDOWS:
        nuovo = _WIN_VIETATI.sub("_", nome).rstrip(" .")
        base = nuovo.split(".")[0].lower()
        if base in _WIN_RISERVATI:
            nuovo = "_" + nuovo
        return nuovo or "_"
    if os_dest == MAC:
        # ':' a livello di Finder è riservato (viene mostrato come '/')
        return nome.replace(":", "_") or "_"
    return nome.replace("/", "_") or "_"


def case_insensitive(os_dest: str) -> bool:
    return os_dest in (WINDOWS, MAC)


def nome_libero(cartella: Path, nome: str, etichetta: str = "migrato") -> Path:
    """Primo percorso libero: 'foto.jpg' -> 'foto (migrato).jpg' -> 'foto (migrato 2).jpg'."""
    p = cartella / nome
    if not p.exists():
        return p
    stem, ext = _split(nome)
    i = 1
    while True:
        s = f" ({etichetta})" if i == 1 else f" ({etichetta} {i})"
        p = cartella / f"{stem}{s}{ext}"
        if not p.exists():
            return p
        i += 1


def _split(nome: str) -> tuple[str, str]:
    if nome.startswith(".") and nome.count(".") == 1:
        return nome, ""
    if "." in nome:
        i = nome.rfind(".")
        return nome[:i], nome[i:]
    return nome, ""


# ---- collegamenti Internet -------------------------------------------------
def leggi_url_collegamento(p: Path, ext: str | None = None) -> str | None:
    """Estrae l'indirizzo da .url (Windows), .webloc (Mac) o .desktop Type=Link (Linux).
    `ext` serve quando il file nel pacchetto ha un nome opaco (pacchetto cifrato)."""
    ext = (ext or p.suffix).lower()
    try:
        if ext == ".url":
            for r in p.read_text(encoding="utf-8", errors="replace").splitlines():
                if r.strip().lower().startswith("url="):
                    return r.split("=", 1)[1].strip()
        elif ext == ".webloc":
            with open(p, "rb") as f:
                return plistlib.load(f).get("URL")
        elif ext == ".desktop":
            testo = p.read_text(encoding="utf-8", errors="replace")
            if re.search(r"^Type\s*=\s*Link\s*$", testo, re.M):
                m = re.search(r"^URL\s*=\s*(.+)$", testo, re.M)
                return m.group(1).strip() if m else None
    except Exception:
        return None
    return None


def scrivi_collegamento(cartella: Path, nome: str, url: str, os_dest: str) -> Path:
    if os_dest == WINDOWS:
        dest = nome_libero(cartella, nome + ".url")
        dest.write_text(f"[InternetShortcut]\r\nURL={url}\r\n", encoding="utf-8")
    elif os_dest == MAC:
        dest = nome_libero(cartella, nome + ".webloc")
        with open(dest, "wb") as f:
            plistlib.dump({"URL": url}, f)
    else:
        dest = nome_libero(cartella, nome + ".desktop")
        dest.write_text(f"[Desktop Entry]\nEncoding=UTF-8\nName={nome}\nType=Link\n"
                        f"URL={url}\nIcon=text-html\n", encoding="utf-8")
        dest.chmod(0o755)
    return dest


ESTENSIONI_COLLEGAMENTO_WEB = {".url", ".webloc", ".desktop"}
ESTENSIONI_INUTILI = {WINDOWS: {".desktop"},          # lanciatori Linux
                      MAC: {".lnk"}, LINUX: {".lnk"}}  # collegamenti Windows
