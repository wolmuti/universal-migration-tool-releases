"""Impostazioni dei programmi: oltre a reinstallarli, porta la loro configurazione
dove il formato è compatibile tra sistemi.

Se sul nuovo sistema l'impostazione non è applicabile (es. firme di Outlook su Linux)
i file vengono comunque messi in «Documenti/Impostazioni dal vecchio PC» con
le istruzioni. Le configurazioni già presenti sul nuovo PC vengono conservate
con l'estensione .bak-umt.
"""
from __future__ import annotations
from ..i18n import _

import datetime as dt
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from .base import (Modulo, Elemento, copia_file, esporta_albero, importa_albero,
                   scrivi_nel_pacchetto)
from ..sistema import WINDOWS, MAC, LINUX, dimensione_cartella, NOMI_OS

TUTTI = {WINDOWS, MAC, LINUX}
OFFICE_MAC = "Library/Group Containers/UBF8T346G9.Office"

# percorsi: OS -> funzione(profilo) -> lista di candidati (il primo esistente vince;
#           in importazione si usa il primo esistente oppure il primo della lista)
VOCI = [
    dict(id="vscode", nome=_("Visual Studio Code: impostazioni, scorciatoie, snippet ed estensioni"),
         percorsi={WINDOWS: lambda p: [p.appdata / "Code/User"],
                   MAC: lambda p: [p.app_support / "Code/User"],
                   LINUX: lambda p: [p.config / "Code/User",
                                     p.home / ".var/app/com.visualstudio.code/config/Code/User"]},
         includi=["settings.json", "keybindings.json", "snippets", "tasks.json"], verso=TUTTI),
    dict(id="libreoffice", nome=_("LibreOffice: correzione automatica, modelli, dizionari, impostazioni"),
         percorsi={WINDOWS: lambda p: [p.appdata / "LibreOffice/4/user"],
                   MAC: lambda p: [p.app_support / "LibreOffice/4/user"],
                   LINUX: lambda p: [p.config / "libreoffice/4/user",
                                     p.home / ".var/app/org.libreoffice.LibreOffice/config/libreoffice/4/user"]},
         includi=["autocorr", "autotext", "template", "wordbook", "basic", "config", "registrymodifications.xcu"],
         verso=TUTTI),
    dict(id="office-modelli", nome=_("Microsoft Office: modelli (Normal.dotm e personali)"),
         percorsi={WINDOWS: lambda p: [p.appdata / "Microsoft/Templates"],
                   MAC: lambda p: [p.home / OFFICE_MAC / "User Content/Templates"]},
         includi=None, verso={WINDOWS, MAC},
         altrove=_("Su Linux LibreOffice apre i modelli .dotx/.dotm: li trovi in Documenti.")),
    dict(id="office-dizionario", nome=_("Microsoft Office: dizionario personale (parole aggiunte)"),
         percorsi={WINDOWS: lambda p: [p.appdata / "Microsoft/UProof"]},
         includi=None, verso={WINDOWS},
         altrove=_("Il dizionario personale è un file di testo (CUSTOM.DIC): una parola per riga, "
                 "puoi aggiungerle al dizionario del nuovo programma.")),
    dict(id="outlook-firme", nome=_("Outlook: firme email"),
         percorsi={WINDOWS: lambda p: [p.appdata / "Microsoft/Signatures"]},
         includi=None, verso={WINDOWS},
         altrove=_("Apri il file .htm della firma nel browser, copialo e incollalo nelle impostazioni "
                 "firma del nuovo programma di posta.")),
    dict(id="filezilla", nome=_("FileZilla: siti salvati"),
         percorsi={WINDOWS: lambda p: [p.appdata / "FileZilla"],
                   MAC: lambda p: [p.home / ".config/filezilla"],
                   LINUX: lambda p: [p.config / "filezilla",
                                     p.home / ".var/app/org.filezillaproject.Filezilla/config/filezilla"]},
         includi=["sitemanager.xml", "bookmarks.xml"], verso=TUTTI),
    dict(id="notepadpp", nome=_("Notepad++: impostazioni, sessione, macro"),
         percorsi={WINDOWS: lambda p: [p.appdata / "Notepad++"]},
         includi=["config.xml", "shortcuts.xml", "session.xml", "contextMenu.xml", "userDefineLangs",
                  "themes", "stylers.xml", "langs.xml"], verso={WINDOWS}),
    dict(id="keepassxc", nome=_("KeePassXC: impostazioni"),
         percorsi={WINDOWS: lambda p: [p.appdata / "KeePassXC"],
                   MAC: lambda p: [p.app_support / "KeePassXC"],
                   LINUX: lambda p: [p.config / "keepassxc"]},
         includi=["keepassxc.ini"], verso=TUTTI),
    dict(id="ssh", nome=_("Chiavi SSH e configurazione (~/.ssh)"),
         percorsi={o: (lambda p: [p.home / ".ssh"]) for o in TUTTI},
         includi=None, verso=TUTTI, predefinito=False,
         nota=_("Contiene chiavi private: includila solo se servono e usa un pacchetto cifrato.")),
    dict(id="git", nome=_("Git: configurazione utente (.gitconfig)"),
         percorsi={o: (lambda p: [p.home / ".gitconfig"]) for o in TUTTI},
         includi=None, verso=TUTTI),
]
VOCI_ID = {v["id"]: v for v in VOCI}


def _trova(v: dict, profilo) -> Path | None:
    f = v["percorsi"].get(profilo.os)
    if not f:
        return None
    for c in f(profilo):
        if c.exists():
            return c
    return None


def _destinazione(v: dict, profilo) -> Path:
    cands = v["percorsi"][profilo.os](profilo)
    for c in cands:
        if c.exists():
            return c
    return cands[0]


def _parti(v: dict, base: Path) -> list[Path]:
    if base.is_file():
        return [base]
    if v["includi"] is None:
        return [base]
    return [base / x for x in v["includi"] if (base / x).exists()]


def _dim(paths: list[Path]) -> int:
    tot = 0
    for p in paths:
        tot += p.stat().st_size if p.is_file() else dimensione_cartella(p)[0]
    return tot


# ---- PuTTY --------------------------------------------------------------------
def leggi_sessioni_putty(profilo) -> list[dict]:
    """Sessioni salvate di PuTTY (registro HKCU). Sostituibile nei test."""
    if profilo.os == WINDOWS and getattr(profilo, "offline", False):
        from ..offline import sessioni_putty
        return sessioni_putty(profilo.home)
    if profilo.os != WINDOWS or not profilo.reale:
        return []
    import winreg  # type: ignore
    from urllib.parse import unquote
    out = []
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\SimonTatham\PuTTY\Sessions")
    except OSError:
        return []
    for i in range(winreg.QueryInfoKey(k)[0]):
        nome = winreg.EnumKey(k, i)
        sk = winreg.OpenKey(k, nome)
        d = {"nome": unquote(nome)}
        for campo, chiave in (("host", "HostName"), ("utente", "UserName"), ("porta", "PortNumber"),
                              ("protocollo", "Protocol"), ("chiave", "PublicKeyFile")):
            try:
                d[campo] = winreg.QueryValueEx(sk, chiave)[0]
            except OSError:
                pass
        if d.get("host"):
            out.append(d)
    return out


def ssh_config_da_putty(sessioni: list[dict]) -> str:
    righe = [_(f"\n# --- Sessioni PuTTY migrate da Universal Migration Tool ({dt.date.today()}) ---")]
    for s in sessioni:
        if s.get("protocollo", "ssh") != "ssh":
            continue
        alias = re.sub(r"[^\w.-]+", "-", s["nome"]).strip("-") or s["host"]
        righe.append(f"Host {alias}")
        righe.append(f"    HostName {s['host']}")
        if s.get("utente"):
            righe.append(f"    User {s['utente']}")
        if s.get("porta") and int(s["porta"]) != 22:
            righe.append(f"    Port {s['porta']}")
        if s.get("chiave"):
            righe.append(_(f"    # chiave PuTTY: {s['chiave']} (convertila con: puttygen file.ppk -O private-openssh -o ~/.ssh/id_putty)"))
    return "\n".join(righe) + "\n"


def scrivi_sessioni_putty_windows(sessioni: list[dict]) -> None:
    import winreg  # type: ignore
    from urllib.parse import quote
    for s in sessioni:
        k = winreg.CreateKey(winreg.HKEY_CURRENT_USER,
                             r"Software\SimonTatham\PuTTY\Sessions\\" + quote(s["nome"], safe=""))
        for campo, chiave in (("host", "HostName"), ("utente", "UserName"), ("protocollo", "Protocol"),
                              ("chiave", "PublicKeyFile")):
            if s.get(campo):
                winreg.SetValueEx(k, chiave, 0, winreg.REG_SZ, str(s[campo]))
        if s.get("porta"):
            winreg.SetValueEx(k, "PortNumber", 0, winreg.REG_DWORD, int(s["porta"]))


# ---- estensioni VS Code ---------------------------------------------------------
def estensioni_vscode(profilo) -> list[str]:
    f = profilo.home / ".vscode" / "extensions" / "extensions.json"
    try:
        return sorted({e["identifier"]["id"] for e in json.loads(f.read_text(encoding="utf-8"))})
    except Exception:
        d = profilo.home / ".vscode" / "extensions"
        if d.is_dir():
            return sorted({re.sub(r"-\d+(\.\d+)*(-[\w-]+)?$", "", x.name)
                           for x in d.iterdir() if x.is_dir() and "." in x.name})
    return []


# ---------------------------------------------------------------------------
class ModuloImpostazioniApp(Modulo):
    id = "impostazioni"
    nome = _("Impostazioni dei programmi")
    descrizione = _("Configurazioni di Office, LibreOffice, VS Code, FileZilla, PuTTY, SSH…")

    def rileva(self, profilo) -> list[Elemento]:
        out = []
        for v in VOCI:
            base = _trova(v, profilo)
            if not base:
                continue
            parti = _parti(v, base)
            if not parti:
                continue
            nota = v.get("nota", "")
            dett = {"base": str(base)}
            if v["id"] == "vscode":
                ext = estensioni_vscode(profilo)
                dett["estensioni"] = ext
                if ext:
                    nota = _(f"{len(ext)} estensioni verranno reinstallate.")
            out.append(Elemento(id=v["id"], nome=v["nome"], dimensione=_dim(parti),
                                n_file=len(parti), predefinito=v.get("predefinito", True),
                                nota=nota, dettagli=dett))
        sessioni = leggi_sessioni_putty(profilo)
        if sessioni:
            out.append(Elemento(id="putty", nome=_(f"PuTTY: {len(sessioni)} sessioni salvate"),
                                nota=_("Su Mac/Linux diventano voci di ~/.ssh/config."),
                                dettagli={"sessioni": sessioni}))
        return out

    def esporta(self, profilo, elementi, pacchetto, ctx) -> dict:
        base_pkg = pacchetto.dati_modulo(self.id)
        sez = {"elementi": []}
        for el in elementi:
            ctx.controlla()
            d = el.to_dict()
            if el.id == "putty":
                sez["elementi"].append(d)
                ctx.esito("ok", _(f"{el.nome}: esportate"))
                continue
            v = VOCI_ID[el.id]
            base = Path(el.dettagli["base"])
            parti_out = []
            for i, parte in enumerate(_parti(v, base)):
                dst = base_pkg / el.id / str(i)
                if parte.is_dir():
                    r = esporta_albero(parte, dst, ctx)
                    parti_out.append({"i": i, "nome": parte.name, "cartella": True, "mappa": r["mappa_nomi"]})
                else:
                    copia_file(parte, dst, ctx)
                    parti_out.append({"i": i, "nome": parte.name, "cartella": False})
            d["dettagli"] = {**el.dettagli, "parti": parti_out,
                             "intera_cartella": v["includi"] is None and base.is_dir()}
            sez["elementi"].append(d)
            ctx.esito("ok", _(f"{el.nome}: esportate"))
        return sez

    def anteprima(self, profilo, sezione, scelti, pacchetto, opzioni) -> list[str]:
        righe = []
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            if el.id == "putty":
                righe.append(f"{el.nome} → " + (_("registro di PuTTY") if profilo.os == WINDOWS
                                                else _("voci aggiunte in ~/.ssh/config")))
                continue
            v = VOCI_ID.get(el.id)
            if not v:
                continue
            if profilo.os in v["verso"] and profilo.os in v["percorsi"]:
                d = _destinazione(v, profilo)
                righe.append(f"{el.nome} → {d}" + (_("  (la configurazione attuale viene conservata "
                                                    "come .bak-umt)") if d.exists() else ""))
            else:
                righe.append(_(f"{el.nome} → non applicabile su {NOMI_OS[profilo.os]}: copiate in "
                             "Documenti/Impostazioni dal vecchio PC"))
            if el.id == "vscode" and el.dettagli.get("estensioni"):
                righe.append(_(f"      + {len(el.dettagli['estensioni'])} estensioni di VS Code da reinstallare"))
        return righe

    def importa(self, profilo, sezione, scelti, pacchetto, ctx, opzioni) -> None:
        base_pkg = pacchetto.dati / self.id
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M")
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            ctx.controlla()
            if el.id == "putty":
                self._importa_putty(profilo, el, ctx)
                continue
            v = VOCI_ID.get(el.id)
            if not v:
                continue
            applicabile = profilo.os in v["verso"] and profilo.os in v["percorsi"]
            if applicabile:
                dest = _destinazione(v, profilo)
                if el.dettagli.get("intera_cartella") is False and len(el.dettagli["parti"]) == 1 \
                        and not el.dettagli["parti"][0]["cartella"] and v["includi"] is None:
                    dest = dest.parent           # voce = singolo file (es. .gitconfig)
            else:
                dest = profilo.cartella("documenti") / _("Impostazioni dal vecchio PC") / el.id
            sostituiti = []
            for parte in el.dettagli.get("parti", []):
                src = base_pkg / el.id / str(parte["i"])
                if not src.exists():
                    continue
                if el.dettagli.get("intera_cartella") and parte["cartella"]:
                    target = dest
                else:
                    target = dest / parte["nome"]
                if applicabile and target.exists() and (target.is_file() or any(target.iterdir())):
                    bak = target.with_name(f"{target.name}.bak-umt-{stamp}")
                    target.rename(bak)
                    sostituiti.append(bak.name)
                if parte["cartella"]:
                    importa_albero(src, target, parte.get("mappa", {}), ctx)
                else:
                    copia_file(src, target, ctx)
            if not applicabile:
                ctx.esito("azione", _(f"{el.nome}: non applicabile su {NOMI_OS[profilo.os]}, file in «{dest}». ")
                          + v.get("altrove", ""))
                continue
            if el.id == "ssh" and profilo.os != WINDOWS:
                self._permessi_ssh(dest)
            msg = _(f"{el.nome}: applicate")
            ctx.esito("ok", msg, [_(f"Configurazione precedente conservata: {s}") for s in sostituiti])
            if el.id == "vscode" and el.dettagli.get("estensioni"):
                self._estensioni_vscode(profilo, el.dettagli["estensioni"], ctx)

    # ------------------------------------------------------------------------
    @staticmethod
    def _permessi_ssh(d: Path) -> None:
        try:
            d.chmod(0o700)
            for f in d.rglob("*"):
                if f.is_file():
                    f.chmod(0o644 if f.suffix == ".pub" or f.name == "known_hosts" else 0o600)
        except OSError:
            pass

    @staticmethod
    def _estensioni_vscode(profilo, estensioni: list[str], ctx) -> None:
        code = shutil.which("code") if profilo.reale else None
        if code:
            falliti = []
            for e in estensioni:
                ctx.messaggio(_(f"Estensione VS Code: {e}"))
                r = subprocess.run([code, "--install-extension", e, "--force"], capture_output=True)
                if r.returncode:
                    falliti.append(e)
            ctx.esito("ok" if not falliti else "avviso",
                      _(f"VS Code: {len(estensioni) - len(falliti)} estensioni installate"), falliti)
        else:
            ctx.esito("azione", _("VS Code: dopo averlo installato, reinstalla le estensioni con:"),
                      [f"code --install-extension {e}" for e in estensioni])

    @staticmethod
    def _importa_putty(profilo, el, ctx) -> None:
        sessioni = el.dettagli.get("sessioni", [])
        if profilo.os == WINDOWS:
            if profilo.reale:
                scrivi_sessioni_putty_windows(sessioni)
                ctx.esito("ok", _(f"PuTTY: {len(sessioni)} sessioni ripristinate"))
            else:
                ctx.esito("avviso", _("PuTTY: sessioni non scritte (modalità simulazione)"))
            return
        cfg = profilo.home / ".ssh" / "config"
        cfg.parent.mkdir(parents=True, exist_ok=True)
        with open(cfg, "a", encoding="utf-8") as f:
            f.write(ssh_config_da_putty(sessioni))
        try:
            cfg.parent.chmod(0o700)
            cfg.chmod(0o600)
        except OSError:
            pass
        ctx.esito("ok", _(f"PuTTY: {len(sessioni)} sessioni aggiunte a ~/.ssh/config: "
                  "nel Terminale basta «ssh nome-sessione»"), [s["nome"] for s in sessioni])
