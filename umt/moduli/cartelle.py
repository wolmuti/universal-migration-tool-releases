"""Cartelle personali: Scrivania, Documenti, Download, Immagini, Musica, Video
più eventuali cartelle aggiuntive scelte dal tecnico."""
from __future__ import annotations
from ..i18n import _

from pathlib import Path

from .base import Modulo, Elemento, esporta_albero, importa_albero, riassumi_import, stima_conflitti
from ..sistema import CARTELLE, ETICHETTE_CARTELLE, dimensione_cartella, formato_byte
from ..compat import e_spazzatura

# Sottocartelle che contengono dati di altri programmi da non trascinare
# (es. 'Documents/My Music' su vecchi Windows sono giunzioni).
_ESCLUDI = {"my music", "my pictures", "my videos", "photos library.photoslibrary"}


def _escludi(nome: str, cartella: bool = False) -> bool:
    return e_spazzatura(nome) or (cartella and nome.lower() in _ESCLUDI)


class ModuloCartelle(Modulo):
    id = "cartelle"
    nome = _("File personali")
    descrizione = _("Scrivania, Documenti, Download, Immagini, Musica e Video")

    def __init__(self):
        self.extra: list[Path] = []      # cartelle aggiunte a mano dal tecnico

    def rileva(self, profilo) -> list[Elemento]:
        out = []
        for k in CARTELLE:
            p = profilo.cartella(k)
            if not p.is_dir():
                continue
            size, n = dimensione_cartella(p, _escludi)
            nota = ""
            if "onedrive" in str(p).lower():
                nota = _("Cartella sincronizzata con OneDrive: i file solo-online verranno scaricati.")
            if k == "immagini" and (p / "Photos Library.photoslibrary").exists():
                nota = (_("La libreria di Foto di macOS non è inclusa: esporta le foto da Foto "
                        "(File › Esporta) in una cartella e aggiungila."))
            out.append(Elemento(id=k, nome=ETICHETTE_CARTELLE[k], dimensione=size, n_file=n,
                                predefinito=k != "download", nota=nota,
                                dettagli={"percorso": str(p)}))
        for i, p in enumerate(self.extra):
            size, n = dimensione_cartella(p, _escludi)
            out.append(Elemento(id=f"extra{i}", nome=_(f"Cartella: {p.name}"), dimensione=size,
                                n_file=n, dettagli={"percorso": str(p), "extra": True}))
        return out

    def esporta(self, profilo, elementi, pacchetto, ctx) -> dict:
        base = pacchetto.dati_modulo(self.id)
        sez = {"elementi": []}
        for el in elementi:
            ctx.controlla()
            src = Path(el.dettagli["percorso"])
            ris = esporta_albero(src, base / el.id,
                                 ctx, escludi_dir=lambda n: n.lower() in _ESCLUDI)
            d = el.to_dict()
            d["dettagli"] = {**el.dettagli, "mappa_nomi": ris["mappa_nomi"]}
            d["n_file"], d["dimensione"] = ris["file"], ris["byte"]
            sez["elementi"].append(d)
            if ris["saltati"]:
                ctx.esito("avviso", _(f"{el.nome}: {len(ris['saltati'])} file non leggibili, "
                          "non esportati"), ris["saltati"][:100])
            ctx.esito("ok", _(f"{el.nome}: {ris['file']} file ({formato_byte(ris['byte'])})"))
        return sez

    def _dest(self, profilo, el, opzioni) -> Path:
        if el.id in CARTELLE:
            dest = profilo.cartella(el.id)
            if opzioni.get("sottocartella"):
                dest = dest / opzioni["sottocartella"]
            return dest
        return profilo.cartella("documenti") / Path(el.dettagli["percorso"]).name

    def anteprima(self, profilo, sezione, scelti, pacchetto, opzioni) -> list[str]:
        righe = []
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            dest = self._dest(profilo, el, opzioni)
            c = stima_conflitti(pacchetto.dati / self.id / el.id, dest,
                                el.dettagli.get("mappa_nomi", {}), pacchetto.cifrato)
            r = _(f"{el.nome} → {dest}  ({el.n_file} file, {formato_byte(el.dimensione)})")
            extra = []
            if c["identici"]:
                extra.append(_(f"{c['identici']} già presenti e identici: saltati"))
            if c["rinominati"]:
                extra.append(_(f"{c['rinominati']} con lo stesso nome ma diversi: la copia migrata "
                             "verrà rinominata «(migrato)», nulla viene sovrascritto"))
            righe.append(r + ("\n      " + "\n      ".join(extra) if extra else ""))
        return righe

    def importa(self, profilo, sezione, scelti, pacchetto, ctx, opzioni) -> None:
        sottocartella = opzioni.get("sottocartella")   # es. "Dal vecchio PC"
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            ctx.controlla()
            if el.id in CARTELLE:
                dest = profilo.cartella(el.id)
            else:
                dest = profilo.cartella("documenti") / Path(el.dettagli["percorso"]).name
            if sottocartella and el.id in CARTELLE:
                dest = dest / sottocartella
            src = pacchetto.dati / self.id / el.id
            if not src.is_dir():
                if not el.n_file:          # cartella vuota o non leggibile sul vecchio PC
                    ctx.esito("ok", _(f"{el.nome}: nessun file da importare"))
                else:
                    ctx.esito("errore", _(f"{el.nome}: dati mancanti nel pacchetto"))
                continue
            r = importa_albero(src, dest, el.dettagli.get("mappa_nomi", {}), ctx)
            riassumi_import(ctx, el.nome, r)
