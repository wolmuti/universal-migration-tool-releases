"""Profilo utente Windows completo (stile «User Profile Wizard»): tutta la cartella
C:\\Users\\<utente> con AppData, registro dell'utente (NTUSER.DAT, UsrClass.dat),
impostazioni dei programmi, desktop e documenti, più il SID del vecchio account.

Sul nuovo PC Windows la cartella viene copiata in C:\\Users\\<nome> e poi associata
all'account scelto (locale, di dominio Active Directory o Microsoft Entra ID) con la
procedura «Account e dominio»: permessi su cartella e registro e voce ProfileList.
Solo da Windows a Windows: tra sistemi diversi un profilo Windows non è utilizzabile.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from ..i18n import _
from .base import Modulo, Elemento, esporta_albero, importa_albero, riassumi_import
from ..sistema import WINDOWS, dimensione_cartella, formato_byte

# Cache e file temporanei: inutili sul nuovo PC e spesso enormi
CARTELLE_ESCLUSE = {"temp", "inetcache", "crashdumps", "d3dscache", "cache", "cache2", "code cache",
                    "gpucache", "shadercache", "grshadercache", "dawncache", "service worker",
                    "webcache", "explorer", "notifications", "elevateddiagnostics", "$recycle.bin"}
FILE_ESCLUSI = {"thumbs.db", "iconcache.db"}


def _escludi_dir(nome: str) -> bool:
    return nome.lower() in CARTELLE_ESCLUSE


def _escludi_file(nome: str) -> bool:
    n = nome.lower()
    return n in FILE_ESCLUSI or n.startswith("thumbcache_")


def sid_corrente(profilo) -> tuple[str, str]:
    """(SID, account) del profilo, dal registro del PC acceso o dal disco esterno."""
    offline = getattr(profilo, "offline", False)
    if offline:
        from ..offline import sid_profilo
        sid = sid_profilo(profilo.home)
        if sid:
            return sid, profilo.home.name
    # PC acceso (anche quando il «disco» scelto è quello di sistema, col registro in uso)
    if (profilo.reale or offline) and profilo.os == WINDOWS and os.name == "nt":
        try:
            import winreg  # type: ignore
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                               r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList")
            for i in range(winreg.QueryInfoKey(k)[0]):
                sid = winreg.EnumKey(k, i)
                p = winreg.QueryValueEx(winreg.OpenKey(k, sid), "ProfileImagePath")[0]
                if Path(os.path.expandvars(p)).resolve() == profilo.home.resolve():
                    if offline:
                        return sid, profilo.home.name
                    dom = os.environ.get("USERDOMAIN", "")
                    return sid, f"{dom}\\{profilo.utente}" if dom else profilo.utente
        except Exception:
            pass
    return "", profilo.home.name if offline else profilo.utente


class ModuloProfiloCompleto(Modulo):
    id = "profilo"
    nome = _("Intero profilo utente Windows")
    descrizione = _("Tutta la cartella dell'utente con AppData, registro e impostazioni, con il SID")

    def rileva(self, profilo) -> list[Elemento]:
        if profilo.os != WINDOWS or not profilo.home.is_dir():
            return []
        size, n = dimensione_cartella(profilo.home,
                                      lambda nm, d: _escludi_dir(nm) if d else _escludi_file(nm))
        sid, account = sid_corrente(profilo)
        nota = _("Solo da Windows a Windows. Sul nuovo PC il profilo si associa a un account locale, "
                 "di dominio o Entra ID. Comprende già Scrivania, Documenti e le altre cartelle.")
        if profilo.reale and not profilo.offline:
            nota += " " + _("Per copiare anche il registro dell'utente (NTUSER.DAT) quell'utente non deve "
                            "essere connesso: avvia il programma da un altro amministratore oppure usa "
                            "il disco esterno.")
        return [Elemento(id="profilo", nome=_(f"Profilo completo di {profilo.home.name} ({profilo.home})"),
                         dimensione=size, n_file=n, predefinito=False, nota=nota,
                         dettagli={"percorso": str(profilo.home), "sid": sid, "account": account,
                                   "cartella": profilo.home.name})]

    def esporta(self, profilo, elementi, pacchetto, ctx) -> dict:
        sez = {"elementi": []}
        for el in elementi:
            ris = esporta_albero(Path(el.dettagli["percorso"]), pacchetto.dati_modulo(self.id) / el.id, ctx,
                                 escludi_dir=_escludi_dir, escludi_file=_escludi_file)
            d = el.to_dict()
            d["dettagli"] = {**el.dettagli, "mappa_nomi": ris["mappa_nomi"]}
            d["dimensione"], d["n_file"] = ris["byte"], ris["file"]
            sez["elementi"].append(d)
            ctx.esito("ok", _(f"{el.nome}: {ris['file']} file ({formato_byte(ris['byte'])})"))
            if not el.dettagli.get("sid"):
                ctx.esito("avviso", _("SID del vecchio account non trovato: sul nuovo PC i permessi "
                                      "verranno comunque assegnati al nuovo account."))
        return sez

    @staticmethod
    def cartella_destinazione(profilo, nome: str) -> Path:
        base = profilo.home.parent            # C:\Users
        dest, i = base / nome, 2
        while dest.exists():
            dest = base / f"{nome}.migrato{'' if i == 2 else i - 1}"
            i += 1
        return dest

    def anteprima(self, profilo, sezione, scelti, pacchetto, opzioni) -> list[str]:
        righe = []
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            if profilo.os != WINDOWS:
                righe.append(_("Profilo Windows completo: non applicabile su questo sistema (serve Windows)"))
                continue
            dest = self.cartella_destinazione(profilo, el.dettagli.get("cartella") or "utente")
            righe.append(_(f"{el.nome} → {dest} ({formato_byte(el.dimensione)}); poi «Account e dominio» "
                           "lo associa all'account scelto"))
        return righe

    def importa(self, profilo, sezione, scelti, pacchetto, ctx, opzioni) -> None:
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            if profilo.os != WINDOWS:
                ctx.esito("avviso", _("Profilo Windows completo non importato: serve un PC Windows. "
                                      "Usa le categorie (file, browser, posta…) per gli altri sistemi."))
                continue
            dest = self.cartella_destinazione(profilo, el.dettagli.get("cartella") or "utente")
            r = importa_albero(pacchetto.dati / self.id / el.id, dest, el.dettagli.get("mappa_nomi", {}), ctx)
            riassumi_import(ctx, el.nome, r)
            if profilo.reale:
                for nome, attr in (("AppData", "+h"), ("NTUSER.DAT", "+h"), ("ntuser.ini", "+h +s")):
                    if (dest / nome).exists():
                        subprocess.run(["attrib", *attr.split(), str(dest / nome)], capture_output=True)
            ctx.profili_da_associare.append({"sid": el.dettagli.get("sid", ""), "percorso": str(dest),
                                             "account": el.dettagli.get("account", "")})
            ctx.esito("azione", _(f"Profilo copiato in «{dest}». Ultimo passo: «Account e dominio» › "
                                  "scegli l'account (locale, dominio o Entra ID) a cui associarlo, poi riavvia."))
