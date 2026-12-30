"""Posta: profilo Thunderbird completo (account, messaggi, rubrica, calendari)
e archivi PST di Outlook."""
from __future__ import annotations
from ..i18n import _

import os
from pathlib import Path

from .base import Modulo, Elemento, copia_file, nome_file_pacchetto
from . import mozilla
from ..sistema import WINDOWS, MAC, LINUX, formato_byte
from ..compat import nome_libero

COME_APRIRE_PST = {
    WINDOWS: _("Outlook: File › Apri ed esporta › Apri file di dati di Outlook."),
    MAC: _("Outlook per Mac: File › Importa › File di archivio di Outlook per Windows (.pst)."),
    LINUX: _("Thunderbird con il componente aggiuntivo «ImportExportTools NG», oppure da terminale "
           "`readpst -r file.pst` (pacchetto pst-utils) e poi importa le cartelle mbox."),
}


class ModuloEmail(Modulo):
    id = "email"
    nome = _("Posta e rubrica")
    descrizione = _("Thunderbird (tutto) e archivi PST di Outlook")

    def _pst(self, profilo) -> list[Path]:
        if profilo.os != WINDOWS:
            return []
        luoghi = [profilo.cartella("documenti") / "Outlook Files",
                  profilo.cartella("documenti") / "File di Outlook",
                  profilo.localappdata / "Microsoft" / "Outlook"]
        trovati = []
        for l in luoghi:
            if l.is_dir():
                trovati += [p for p in l.rglob("*") if p.suffix.lower() == ".pst" and p.is_file()]
        return sorted(set(trovati))

    def rileva(self, profilo) -> list[Elemento]:
        out = mozilla.rileva("thunderbird", profilo,
                             _("Account, messaggi, rubrica, filtri e calendari."))
        pst = self._pst(profilo)
        if pst:
            size = sum(p.stat().st_size for p in pst)
            docs = profilo.cartella("documenti")
            in_docs = all(docs in p.parents for p in pst)
            out.append(Elemento(
                id="outlook-pst", nome=_(f"Outlook – {len(pst)} archivi PST"), dimensione=size,
                n_file=len(pst), predefinito=not in_docs,
                nota=(_("Già inclusi in «Documenti».") if in_docs else "")
                     + _(" Gli account Exchange/Microsoft 365/IMAP si riconfigurano: la posta "
                       "torna dal server. I file .ost non servono."),
                dettagli={"file": [str(p) for p in pst]}))
        return out

    def esporta(self, profilo, elementi, pacchetto, ctx) -> dict:
        base = pacchetto.dati_modulo(self.id)
        sez = {"elementi": []}
        for el in elementi:
            ctx.controlla()
            if el.dettagli.get("app") == "thunderbird":
                sez["elementi"].append(mozilla.esporta(el, base / el.id, ctx))
                ctx.esito("ok", _(f"{el.nome}: profilo esportato"))
            elif el.id == "outlook-pst":
                nomi = []
                for f in map(Path, el.dettagli["file"]):
                    dst = nome_file_pacchetto(base / "pst", f.name, ctx)
                    ctx.messaggio(f.name)
                    if copia_file(f, dst, ctx):
                        nomi.append({"pkg": dst.name, "nome": f.name})
                d = el.to_dict()
                d["dettagli"] = {"nomi": nomi}
                sez["elementi"].append(d)
                ctx.esito("ok", _(f"Outlook: {len(nomi)} archivi PST esportati "
                          f"({formato_byte(el.dimensione)})"))
        return sez

    def anteprima(self, profilo, sezione, scelti, pacchetto, opzioni) -> list[str]:
        righe = []
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            if el.dettagli.get("app") == "thunderbird":
                righe.append(_(f"{el.nome} → nuovo profilo predefinito di Thunderbird in "
                             f"{mozilla.radice_destinazione('thunderbird', profilo)}"))
            else:
                righe.append(f"{el.nome} → {profilo.cartella('documenti') / _('Posta Outlook dal vecchio PC')}")
        return righe

    def importa(self, profilo, sezione, scelti, pacchetto, ctx, opzioni) -> None:
        base = pacchetto.dati / self.id
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            ctx.controlla()
            if el.dettagli.get("app") == "thunderbird":
                dest = mozilla.installa_profilo(el, base / el.id, profilo, ctx,
                                                pacchetto.manifest["origine"].get("computer", ""))
                ctx.esito("ok", _(f"{el.nome}: installato in Thunderbird"), [str(dest)])
                ctx.esito("azione", _("Thunderbird: installalo se manca e aprilo; gli account sono già "
                          "configurati. Al primo avvio potrebbe chiedere di nuovo le password."))
            elif el.id == "outlook-pst":
                dest = profilo.cartella("documenti") / _("Posta Outlook dal vecchio PC")
                copiati = []
                for voce in el.dettagli.get("nomi", []):
                    pkg_nome, nome = (voce["pkg"], voce["nome"]) if isinstance(voce, dict) else (voce, voce)
                    src = base / "pst" / pkg_nome
                    if src.is_file():
                        d = nome_libero(dest, nome)
                        copia_file(src, d, ctx)
                        copiati.append(str(d))
                ctx.esito("ok", _(f"Outlook: {len(copiati)} archivi PST copiati in «{dest}»"), copiati)
                ctx.esito("azione", _("Archivi PST: ") + COME_APRIRE_PST[profilo.os])
