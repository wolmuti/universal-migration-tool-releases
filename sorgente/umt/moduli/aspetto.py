"""Sfondo della scrivania e font installati dall'utente."""
from __future__ import annotations
from ..i18n import _

import re
import shutil
import subprocess
from pathlib import Path

from .base import Modulo, Elemento, copia_file, nome_file_pacchetto
from ..sistema import WINDOWS, MAC, LINUX
from ..compat import nome_libero

FONT_EXT = {".ttf", ".otf", ".ttc", ".otc", ".woff", ".woff2"}
FONT_PORTABILI = {".ttf", ".otf", ".ttc", ".otc"}


def _esegui(cmd: list[str], timeout: int = 10) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except Exception:
        return ""


def cartelle_font(profilo) -> list[Path]:
    if profilo.os == WINDOWS:
        return [profilo.localappdata / "Microsoft" / "Windows" / "Fonts"]
    if profilo.os == MAC:
        return [profilo.home / "Library" / "Fonts"]
    return [profilo.home / ".local" / "share" / "fonts", profilo.home / ".fonts"]


def trova_sfondo(profilo) -> Path | None:
    cand: list[Path] = []
    if profilo.os == WINDOWS and getattr(profilo, "offline", False):
        from ..offline import sfondo_windows
        s = sfondo_windows(profilo.home)
        if s:
            cand.append(s)
    if profilo.os == WINDOWS:
        if profilo.reale:
            try:
                import winreg  # type: ignore
                k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop")
                cand.append(Path(winreg.QueryValueEx(k, "Wallpaper")[0]))
            except Exception:
                pass
        cand.append(profilo.appdata / "Microsoft/Windows/Themes/TranscodedWallpaper")
    elif profilo.os == MAC and profilo.reale:
        out = _esegui(["osascript", "-e",
                       'tell application "System Events" to get picture of current desktop'])
        if out:
            cand.append(Path(out))
    elif profilo.os == LINUX:
        if profilo.reale:
            for chiave in ("picture-uri-dark", "picture-uri"):
                out = _esegui(["gsettings", "get", "org.gnome.desktop.background", chiave]).strip("'")
                if out.startswith("file://"):
                    from urllib.parse import unquote
                    cand.append(Path(unquote(out[7:])))
        kde = profilo.config / "plasma-org.kde.plasma.desktop-appletsrc"
        if kde.is_file():
            m = re.search(r"^Image=(?:file://)?(.+)$", kde.read_text(errors="replace"), re.M)
            if m:
                cand.append(Path(m.group(1).strip()))
    for c in cand:
        if c.is_file() and c.stat().st_size > 0:
            return c
    return None


def imposta_sfondo(profilo, img: Path) -> bool:
    if not profilo.reale:
        return False
    if profilo.os == WINDOWS:
        try:
            import ctypes
            return bool(ctypes.windll.user32.SystemParametersInfoW(20, 0, str(img), 3))
        except Exception:
            return False
    if profilo.os == MAC:
        s = str(img).replace('"', '\\"')
        r = subprocess.run(["osascript", "-e", 'tell application "System Events" to tell every '
                            f'desktop to set picture to "{s}"'], capture_output=True)
        return r.returncode == 0
    ok = False
    uri = img.resolve().as_uri()
    if shutil.which("gsettings"):
        for chiave in ("picture-uri", "picture-uri-dark"):
            r = subprocess.run(["gsettings", "set", "org.gnome.desktop.background", chiave, uri],
                               capture_output=True)
            ok = ok or r.returncode == 0
    if shutil.which("plasma-apply-wallpaperimage"):
        ok = subprocess.run(["plasma-apply-wallpaperimage", str(img)], capture_output=True).returncode == 0 or ok
    return ok


class ModuloAspetto(Modulo):
    id = "aspetto"
    nome = _("Sfondo e font")
    descrizione = _("Immagine della scrivania e caratteri installati dall'utente")

    def rileva(self, profilo) -> list[Elemento]:
        out = []
        s = trova_sfondo(profilo)
        if s:
            out.append(Elemento(id="sfondo", nome=_("Sfondo della scrivania"), dimensione=s.stat().st_size,
                                n_file=1, dettagli={"file": str(s)}))
        font = [f for c in cartelle_font(profilo) if c.is_dir()
                for f in c.rglob("*") if f.suffix.lower() in FONT_EXT and f.is_file()]
        if font:
            out.append(Elemento(id="font", nome=_(f"Font personali ({len(font)})"),
                                dimensione=sum(f.stat().st_size for f in font), n_file=len(font),
                                nota=_("Verifica la licenza dei font commerciali prima di copiarli."),
                                dettagli={"file": [str(f) for f in font]}))
        return out

    def esporta(self, profilo, elementi, pacchetto, ctx) -> dict:
        base = pacchetto.dati_modulo(self.id)
        sez = {"elementi": []}
        for el in elementi:
            d = el.to_dict()
            if el.id == "sfondo":
                src = Path(el.dettagli["file"])
                ext = src.suffix.lower() or ".jpg"          # TranscodedWallpaper non ha estensione
                copia_file(src, base / f"sfondo{ext}", ctx)
                d["dettagli"] = {"file": f"sfondo{ext}"}
            elif el.id == "font":
                nomi = []
                for f in map(Path, el.dettagli["file"]):
                    dst = nome_file_pacchetto(base / "font", f.name, ctx)
                    copia_file(f, dst, ctx)
                    nomi.append({"pkg": dst.name, "nome": f.name})
                d["dettagli"] = {"nomi": nomi}
            sez["elementi"].append(d)
            ctx.esito("ok", _(f"{el.nome}: esportato"))
        return sez

    def anteprima(self, profilo, sezione, scelti, pacchetto, opzioni) -> list[str]:
        righe = []
        for el in self.elementi_importabili(sezione):
            if el.id == "sfondo" and el.id in scelti:
                righe.append(_(f"Sfondo → copiato in {profilo.cartella('immagini')} e impostato sulla scrivania"))
            elif el.id == "font" and el.id in scelti:
                righe.append(_(f"{el.nome} → installati per l'utente in {cartelle_font(profilo)[0]}"))
        return righe

    def importa(self, profilo, sezione, scelti, pacchetto, ctx, opzioni) -> None:
        base = pacchetto.dati / self.id
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            if el.id == "sfondo":
                src = base / el.dettagli["file"]
                dest = nome_libero(profilo.cartella("immagini"), _("Sfondo dal vecchio PC") + src.suffix)
                copia_file(src, dest, ctx)
                if imposta_sfondo(profilo, dest):
                    ctx.esito("ok", _("Sfondo della scrivania impostato"))
                else:
                    ctx.esito("azione", _(f"Sfondo: l'immagine è in «{dest}». Impostala dalle "
                              "impostazioni dello sfondo (tasto destro sulla scrivania)."))
            elif el.id == "font":
                dest_dir = cartelle_font(profilo)[0]
                installati, saltati = [], []
                for voce in el.dettagli.get("nomi", []):
                    pkg_nome, nome = (voce["pkg"], voce["nome"]) if isinstance(voce, dict) else (voce, voce)
                    src = base / "font" / pkg_nome
                    if Path(nome).suffix.lower() not in FONT_PORTABILI:
                        saltati.append(nome)
                        continue
                    dest = dest_dir / nome
                    if not dest.exists():
                        copia_file(src, dest, ctx)
                        installati.append(dest)
                if profilo.os == WINDOWS and profilo.reale:
                    self._registra_font_windows(installati)
                if profilo.os == LINUX and profilo.reale and shutil.which("fc-cache"):
                    _esegui(["fc-cache", "-f", str(dest_dir)], timeout=120)
                ctx.esito("ok", _(f"Font: {len(installati)} installati per l'utente"))
                if saltati:
                    ctx.esito("avviso", _("Font web (.woff) non installabili sul sistema"), saltati)

    @staticmethod
    def _registra_font_windows(files: list[Path]) -> None:
        """I font per-utente su Windows 10/11 vanno registrati in HKCU."""
        try:
            import winreg  # type: ignore
            k = winreg.CreateKey(winreg.HKEY_CURRENT_USER,
                                 r"Software\Microsoft\Windows NT\CurrentVersion\Fonts")
            for f in files:
                tipo = "(OpenType)" if f.suffix.lower() in (".otf", ".otc") else "(TrueType)"
                winreg.SetValueEx(k, f"{f.stem} {tipo}", 0, winreg.REG_SZ, str(f))
        except Exception:
            pass
