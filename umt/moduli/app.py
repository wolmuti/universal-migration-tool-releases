"""Programmi: inventario sul vecchio computer e programmi equivalenti da
installare sul nuovo (winget su Windows, Homebrew su Mac, Flatpak su Linux)."""
from __future__ import annotations
from ..i18n import _

import json
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

from .base import Modulo, Elemento
from ..sistema import WINDOWS, MAC, LINUX, NOMI_OS

CATALOGO = Path(__file__).resolve().parent.parent / "dati" / "equivalenti.json"
_IGNORA = re.compile(r"webview|update|runtime|redistributable|driver|\bsdk\b|helper|"
                     r"language pack|lingua|uninstall|plug-?in|codec|service pack|hotfix", re.I)


# ---------------------------------------------------------------------------
# Inventario dei programmi installati
# ---------------------------------------------------------------------------
def _inventario_windows(profilo) -> list[str]:
    if not profilo.reale:
        return []
    import winreg  # type: ignore
    nomi = set()
    rami = [(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall")]
    for radice, percorso in rami:
        try:
            k = winreg.OpenKey(radice, percorso)
        except OSError:
            continue
        for i in range(winreg.QueryInfoKey(k)[0]):
            try:
                sk = winreg.OpenKey(k, winreg.EnumKey(k, i))
                nome = winreg.QueryValueEx(sk, "DisplayName")[0]
                try:
                    if winreg.QueryValueEx(sk, "SystemComponent")[0] == 1:
                        continue
                except OSError:
                    pass
                try:
                    winreg.QueryValueEx(sk, "ParentKeyName")
                    continue                           # aggiornamenti di altri prodotti
                except OSError:
                    pass
                nomi.add(str(nome).strip())
            except OSError:
                continue
    return sorted(nomi)


def _inventario_mac(profilo) -> list[str]:
    luoghi = [profilo.home / "Applications"]
    if profilo.reale:
        luoghi += [Path("/Applications"), Path("/Applications/Utilities")]
    nomi = set()
    for l in luoghi:
        if l.is_dir():
            nomi |= {p.stem for p in l.glob("*.app")}
    return sorted(nomi)


def _inventario_linux(profilo) -> list[str]:
    luoghi = [profilo.home / ".local/share/applications",
              profilo.home / ".local/share/flatpak/exports/share/applications"]
    if profilo.reale:
        luoghi += [Path("/usr/share/applications"), Path("/usr/local/share/applications"),
                   Path("/var/lib/flatpak/exports/share/applications"),
                   Path("/var/lib/snapd/desktop/applications")]
    nomi = set()
    for l in luoghi:
        if not l.is_dir():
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


def winget_export(profilo) -> list[str]:
    """ID dei pacchetti che winget riconosce (molti più del nostro catalogo)."""
    if profilo.os != WINDOWS or not profilo.reale or not shutil.which("winget"):
        return []
    import tempfile
    f = Path(tempfile.gettempdir()) / "umt-winget.json"
    try:
        subprocess.run(["winget", "export", "-o", str(f), "--accept-source-agreements",
                        "--disable-interactivity"], capture_output=True, timeout=300)
        d = json.loads(f.read_text(encoding="utf-8"))
        return sorted({p["PackageIdentifier"] for s in d.get("Sources", []) for p in s.get("Packages", [])})
    except Exception:
        return []
    finally:
        f.unlink(missing_ok=True)


def inventario(profilo) -> list[str]:
    if getattr(profilo, "offline", False):          # disco esterno: si legge dai file
        from .. import offline as off
        try:
            if profilo.os == WINDOWS:
                return off.programmi_windows(off.radice_da_home(profilo.home), profilo.home)
            if profilo.os == MAC:
                return off.programmi_mac(off.radice_unix(profilo.home, MAC), profilo.home)
            return off.programmi_linux(off.radice_unix(profilo.home, LINUX), profilo.home)
        except Exception:
            return []
    try:
        return {WINDOWS: _inventario_windows, MAC: _inventario_mac,
                LINUX: _inventario_linux}[profilo.os](profilo)
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Catalogo equivalenze
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def catalogo() -> list[dict]:
    voci = json.loads(CATALOGO.read_text(encoding="utf-8"))["app"]
    for v in voci:
        v["_re"] = re.compile("|".join(r"\b" + re.escape(t) + r"(?!\w)" for t in v["riconosci"]), re.I)
    return voci


def riconosci(nome_app: str) -> dict | None:
    if _IGNORA.search(nome_app):
        return None
    for v in catalogo():
        if v["_re"].search(nome_app):
            return v
    return None


def abbina(nomi_origine: list[str], os_dest: str, nomi_dest: list[str] | None = None) -> list[dict]:
    """Per ogni programma riconosciuto: cosa installare sul nuovo sistema."""
    gia = {v["id"] for n in (nomi_dest or []) if (v := riconosci(n))}
    visti, out = set(), []
    for n in nomi_origine:
        v = riconosci(n)
        if not v or v["id"] in visti:
            continue
        visti.add(v["id"])
        dest = v.get(os_dest) or {}
        nota = (v.get("nota") or {})
        out.append({"id": v["id"], "categoria": v["categoria"], "origine": n,
                    "consigliato": _(dest.get("nome", "—")), "dest": dest,
                    "nota": _(nota.get(os_dest) or nota.get("*", "")),
                    "installato": v["id"] in gia or _gia_dest(v, os_dest, nomi_dest or [])})
    return sorted(out, key=lambda x: (x["categoria"], x["consigliato"]))


def _gia_dest(v: dict, os_dest: str, nomi_dest: list[str]) -> bool:
    nome = (v.get(os_dest) or {}).get("nome", "")
    return bool(nome) and any(nome.lower() in n.lower() for n in nomi_dest)


def _winget_di(pid: str, nome: str, voce: dict | None) -> bool:
    """L'ID winget appartiene a questo programma? (catalogo, oppure nome nell'ID)."""
    if voce and (voce.get("windows") or {}).get("winget", "").lower() == pid.lower():
        return True
    ultima = pid.split(".")[-1].lower()
    return len(ultima) >= 4 and re.sub(r"[^a-z0-9]", "", ultima) in re.sub(r"[^a-z0-9]", "", nome.lower())


def comando(voce: dict, os_dest: str) -> list[str] | None:
    d = voce["dest"]
    if os_dest == WINDOWS and d.get("winget"):
        return ["winget", "install", "--id", d["winget"], "-e", "--silent",
                "--accept-source-agreements", "--accept-package-agreements"]
    if os_dest == MAC and d.get("brew"):
        return ["brew", "install", "--cask", d["brew"]]
    if os_dest == LINUX and d.get("flatpak"):
        return ["flatpak", "install", "-y", "--user", "flathub", d["flatpak"]]
    return None


def gestore_disponibile(os_dest: str) -> tuple[bool, str]:
    exe = {WINDOWS: "winget", MAC: "brew", LINUX: "flatpak"}[os_dest]
    if shutil.which(exe):
        return True, exe
    aiuto = {WINDOWS: _("winget manca: installa «Programma di installazione app» dal Microsoft Store."),
             MAC: _("Homebrew non è installato: vedi https://brew.sh (un comando nel Terminale)."),
             LINUX: _("Flatpak non è installato: su Ubuntu `sudo apt install flatpak`, poi riavvia.")}
    return False, aiuto[os_dest]


def prepara_gestore(os_dest: str) -> None:
    if os_dest == LINUX and shutil.which("flatpak"):
        subprocess.run(["flatpak", "remote-add", "--user", "--if-not-exists", "flathub",
                        "https://dl.flathub.org/repo/flathub.flatpakrepo"], capture_output=True)


def installa(voce: dict, os_dest: str, timeout: int = 1800) -> tuple[bool, str]:
    cmd = comando(voce, os_dest)
    if not cmd:
        return False, _("Installazione automatica non disponibile")
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout + r.stderr)[-600:]
    except Exception as e:
        return False, str(e)


# ---------------------------------------------------------------------------
class ModuloApp(Modulo):
    id = "app"
    nome = _("Programmi")
    descrizione = _("Elenco dei programmi e alternative da installare sul nuovo sistema")

    def rileva(self, profilo) -> list[Elemento]:
        """Un elemento (con la sua casella) per ogni programma, così l'operatore sceglie
        quali portare. Preselezionati quelli che si sanno reinstallare in automatico."""
        nomi = [n for n in inventario(profilo) if not _IGNORA.search(n)]
        wg = winget_export(profilo)
        if not nomi and not wg:
            return []
        wg_liberi = set(wg)
        noti, altri = [], []
        for i, n in enumerate(nomi):
            v = riconosci(n)
            ids = [w for w in wg if _winget_di(w, n, v)]
            wg_liberi -= set(ids)
            if v:
                nota = _(f"Equivalente: Windows {v.get('windows', {}).get('nome', '—')} · "
                         f"Mac {v.get('mac', {}).get('nome', '—')} · Linux {v.get('linux', {}).get('nome', '—')}")
            elif ids:
                nota = _("Reinstallabile con winget su un altro PC Windows.")
            else:
                nota = _("Nessun equivalente noto: comparirà nel report come promemoria da installare a mano.")
            el = Elemento(id=f"p{i}", nome=n, predefinito=bool(v or ids), nota=nota,
                          dettagli={"nomi": [n], "winget": ids})
            (noti if (v or ids) else altri).append(el)
        for j, w in enumerate(sorted(wg_liberi)):
            noti.append(Elemento(id=f"w{j}", nome=f"{w} (winget)",
                                 nota=_("Reinstallabile con winget su un altro PC Windows."),
                                 dettagli={"nomi": [], "winget": [w]}))
        chiave = lambda e: e.nome.lower()
        return sorted(noti, key=chiave) + sorted(altri, key=chiave)

    def anteprima(self, profilo, sezione, scelti, pacchetto, opzioni) -> list[str]:
        return []          # i programmi hanno un elenco dedicato con le caselle «Installa»

    def proposte(self, profilo, sezione, scelti) -> list[dict]:
        nomi, wg = [], []
        for el in self.elementi_importabili(sezione):
            if el.id in scelti:
                nomi += el.dettagli.get("nomi", [])
                wg += el.dettagli.get("winget", [])
        if not nomi:
            return []
        prop = abbina(nomi, profilo.os, inventario(profilo))
        if profilo.os == WINDOWS and wg:            # Windows → Windows: tutto ciò che winget conosce
            noti = {p["dest"].get("winget", "").lower() for p in prop}
            for pid in wg:
                if pid.lower() not in noti:
                    prop.append({"id": "winget:" + pid, "categoria": _("Altri (winget)"), "origine": pid,
                                 "consigliato": pid, "dest": {"nome": pid, "winget": pid},
                                 "nota": "", "installato": False})
        return prop

    def esporta(self, profilo, elementi, pacchetto, ctx) -> dict:
        sez = {"elementi": [e.to_dict() for e in elementi]}
        if elementi:
            ctx.esito("ok", _(f"Programmi scelti: {len(elementi)}"))
        return sez

    def importa(self, profilo, sezione, scelti, pacchetto, ctx, opzioni) -> None:
        proposte = self.proposte(profilo, sezione, scelti)
        if not proposte and not any(el.id in scelti for el in self.elementi_importabili(sezione)):
            return
        nomi = [n for el in self.elementi_importabili(sezione) if el.id in scelti
                for n in el.dettagli.get("nomi", [])]
        ctx.programmi = proposte          # la GUI li mostra con le caselle "Installa"
        ctx.programmi_origine = nomi
        self._installa_scelti(profilo, proposte, set(opzioni.get("installa") or ()), ctx)
        da_fare = [p for p in proposte if not p["installato"]]
        if da_fare:
            righe = []
            for p in da_fare:
                c = comando(p, profilo.os)
                riga = f"{p['origine']} → {p['consigliato']}"
                if c:
                    riga += f"   [{' '.join(c)}]"
                elif p["dest"].get("url"):
                    riga += f"   [{p['dest']['url']}]"
                if p["nota"]:
                    riga += f" — {p['nota']}"
                righe.append(riga)
            ctx.esito("azione", _(f"Programmi da installare su {NOMI_OS[profilo.os]}: {len(da_fare)}"), righe)
        gia = [p["consigliato"] for p in proposte if p["installato"]]
        if gia:
            ctx.esito("ok", _(f"Programmi già presenti: {', '.join(gia)}"))
        non_ric = sorted({n for n in nomi if not riconosci(n) and not _IGNORA.search(n)})
        if non_ric:
            ctx.esito("avviso", _(f"{len(non_ric)} programmi senza equivalente noto: verifica a mano "
                      "se servono"), non_ric)


    def _installa_scelti(self, profilo, proposte, ids, ctx) -> None:
        """Installa durante l'importazione i programmi spuntati nell'anteprima."""
        da_installare = [p for p in proposte if p["id"] in ids and not p["installato"]
                         and comando(p, profilo.os)]
        if not da_installare:
            return
        if not profilo.reale:
            ctx.esito("avviso", _("Simulazione: installazione dei programmi saltata"),
                      [p["consigliato"] for p in da_installare])
            return
        ok, info = gestore_disponibile(profilo.os)
        if not ok:
            ctx.esito("errore", info)
            return
        prepara_gestore(profilo.os)
        riusciti, falliti = [], []
        for p in da_installare:
            ctx.controlla()
            ctx.messaggio(_(f"Installo {p['consigliato']}… (può richiedere qualche minuto)"))
            esito, log = installa(p, profilo.os)
            if esito:
                p["installato"] = True
                riusciti.append(p["consigliato"])
            else:
                falliti.append(f"{p['consigliato']}: {log.strip().splitlines()[-1] if log.strip() else 'errore'}")
        if riusciti:
            ctx.esito("ok", _(f"Programmi installati: {', '.join(riusciti)}"))
        if falliti:
            ctx.esito("errore", _(f"{len(falliti)} programmi non installati"), falliti)
