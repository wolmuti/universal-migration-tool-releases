"""Il pacchetto di migrazione: una cartella su disco esterno / rete.

    UMT-<computer>-<data>/
        manifest.json       descrizione di cosa contiene
        dati/<modulo>/...   i file veri e propri
"""
from __future__ import annotations
from .i18n import _

import json
import os
import shutil
import datetime as dt
from pathlib import Path

from . import __version__, FORMATO_PACCHETTO

MANIFEST = "manifest.json"
MANIFEST_CIFRATO = "manifest.enc"


class ErrorePacchetto(Exception):
    pass


class Pacchetto:
    def __init__(self, cartella: Path):
        self.cartella = Path(cartella)
        self.manifest: dict = {}
        self.cifrato = False
        self.cifratore = None          # impostato con crea(..., cifratore) o sblocca(password)

    @property
    def bloccato(self) -> bool:
        return self.cifrato and self.cifratore is None

    @property
    def dati(self) -> Path:
        return self.cartella / "dati"

    def dati_modulo(self, mod_id: str) -> Path:
        p = self.dati / mod_id
        p.mkdir(parents=True, exist_ok=True)
        return p

    # ---- creazione ----------------------------------------------------------
    @classmethod
    def crea(cls, destinazione: Path, origine: dict, cifratore=None) -> "Pacchetto":
        stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
        nome = f"UMT-{origine.get('computer') or 'PC'}-{stamp}"
        nome = "".join(c if c.isalnum() or c in "-_." else "_" for c in nome)
        p = cls(Path(destinazione) / nome)
        p.cartella.mkdir(parents=True, exist_ok=False)
        if cifratore:
            p.cifrato, p.cifratore = True, cifratore
            cifratore.salva_parametri(p.cartella)
        p.manifest = {"formato": FORMATO_PACCHETTO, "versione_app": __version__,
                      "creato": dt.datetime.now().isoformat(timespec="seconds"),
                      "completo": False, "origine": origine, "moduli": {}, "avvisi": []}
        p.salva()
        return p

    def salva(self) -> None:
        testo = json.dumps(self.manifest, indent=2, ensure_ascii=False)
        if self.cifrato:
            tmp = self.cartella / (MANIFEST_CIFRATO + ".tmp")
            tmp.write_bytes(self.cifratore.cifra_bytes(testo.encode("utf-8")))
            tmp.replace(self.cartella / MANIFEST_CIFRATO)
            o = self.manifest.get("origine", {})
            # in chiaro solo ciò che serve a riconoscere il pacchetto
            testo = json.dumps({"formato": self.manifest["formato"], "cifrato": True,
                                "versione_app": self.manifest.get("versione_app"),
                                "creato": self.manifest["creato"],
                                "completo": self.manifest.get("completo", False),
                                "origine": {k: o.get(k, "") for k in ("computer", "os", "nome_os")}},
                               indent=2, ensure_ascii=False)
        tmp = self.cartella / (MANIFEST + ".tmp")
        tmp.write_text(testo, encoding="utf-8")
        tmp.replace(self.cartella / MANIFEST)

    # ---- cifratura ----------------------------------------------------------
    def sblocca(self, password: str) -> None:
        """Verifica la password e legge il manifest completo. Solleva PasswordErrata."""
        from .cifratura import Cifratore
        par = Cifratore.leggi_parametri(self.cartella)
        if not par:
            raise ErrorePacchetto(_("Parametri di cifratura mancanti (cifratura.json)."))
        c = Cifratore.apri(par, password)
        dati = c.decifra_bytes((self.cartella / MANIFEST_CIFRATO).read_bytes())
        self.manifest = json.loads(dati.decode("utf-8"))
        self.cifratore = c

    def dimensione_dati(self) -> int:
        tot = 0
        for r, _d, files in os.walk(self.dati):
            tot += sum(os.path.getsize(os.path.join(r, f)) for f in files)
        return tot

    def decifra_in(self, cartella: Path, ctx) -> "Pacchetto":
        """Decifra tutto il pacchetto in `cartella` (sullo stesso disco della destinazione,
        così all'importazione i file vengono spostati e non copiati di nuovo)."""
        cartella = Path(cartella)
        for radice, _d, files in os.walk(self.dati):
            for f in files:
                src = Path(radice) / f
                dst = cartella / "dati" / src.relative_to(self.dati)
                dst.parent.mkdir(parents=True, exist_ok=True)
                ctx.messaggio(_("Decifratura…"))
                from .moduli.base import decidi, RIPROVA, Annullato
                while True:
                    inizio = ctx.fatti
                    try:
                        with open(src, "rb") as fi, open(dst, "wb") as fo:
                            self.cifratore.decifra_flusso(fi, fo, ctx.avanza, ctx.controlla)
                        break
                    except Annullato:
                        raise
                    except Exception as e:          # file danneggiato o illeggibile nel pacchetto
                        ctx.fatti = inizio
                        dst.unlink(missing_ok=True)
                        if decidi(ctx, f"pacchetto: {src.name}", e) != RIPROVA:
                            break
                if not dst.exists():
                    continue
                st = src.stat()
                os.utime(dst, (st.st_atime, st.st_mtime))
        chiaro = Pacchetto(cartella)
        chiaro.manifest = dict(self.manifest)
        chiaro.salva()
        return chiaro

    # ---- apertura -----------------------------------------------------------
    @classmethod
    def apri(cls, cartella: Path) -> "Pacchetto":
        cartella = Path(cartella)
        if cartella.name == MANIFEST:
            cartella = cartella.parent
        f = cartella / MANIFEST
        if not f.is_file():
            raise ErrorePacchetto(_("In questa cartella non c'è un pacchetto Wolmuti Migration Tool "
                                  "(manca manifest.json)."))
        p = cls(cartella)
        try:
            p.manifest = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise ErrorePacchetto(_(f"Il pacchetto è danneggiato (manifest.json): {e}")) from e
        p.cifrato = bool(p.manifest.get("cifrato"))
        if p.manifest.get("formato", 0) > FORMATO_PACCHETTO:
            raise ErrorePacchetto(_("Pacchetto creato con una versione più recente di Wolmuti Migration Tool: "
                                  "aggiorna il programma."))
        return p

    @staticmethod
    def cerca(cartella: Path) -> list[Path]:
        """Trova pacchetti in una cartella (es. la radice del disco esterno)."""
        cartella = Path(cartella)
        if (cartella / MANIFEST).is_file():
            return [cartella]
        try:
            return sorted((d for d in cartella.iterdir()
                           if d.is_dir() and (d / MANIFEST).is_file()), reverse=True)
        except OSError:
            return []
