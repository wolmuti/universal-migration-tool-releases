"""Avvio: senza argomenti apre la procedura guidata; con argomenti usa la riga di comando.

    umt                         interfaccia grafica
    umt scansiona               cosa c'è da migrare su questo PC
    umt esporta  DEST [--tutto] crea il pacchetto in DEST
    umt importa  PACCHETTO      importa tutto il contenuto del pacchetto
    umt --dominio               apre direttamente «Account e dominio» (Windows)
"""
from __future__ import annotations
from .i18n import _

import argparse
import sys
from pathlib import Path


def cli(argv: list[str]) -> int:
    from . import motore
    from .sistema import Profilo, NOMI_OS, formato_byte
    from .pacchetto import Pacchetto
    from .moduli.base import Contesto

    ap = argparse.ArgumentParser(prog="umt")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scansiona")
    e = sub.add_parser("esporta")
    e.add_argument("destinazione", type=Path)
    e.add_argument("--tutto", action="store_true", help=_("include anche gli elementi non preselezionati"))
    e.add_argument("--cifra", action="store_true", help=_("chiede una password e cifra il pacchetto"))
    i = sub.add_parser("importa")
    i.add_argument("pacchetto", type=Path)
    i.add_argument("--sottocartella", default=None, help=_('es. "Dal vecchio PC"'))
    a = ap.parse_args(argv)

    prof = Profilo.corrente()

    def stampa(fatti, totale, msg):
        if totale:
            print(f"\r{fatti * 100 // max(totale, 1):3d}%  {msg[:70]:<70}", end="", flush=True)

    if a.cmd == "scansiona":
        print(f"{NOMI_OS[prof.os]} – {prof.home}")
        for mid, els in motore.scansiona(prof).items():
            for el in els:
                spunta = "x" if el.predefinito else " "
                print(f"[{spunta}] {mid:9} {el.nome:<55} {formato_byte(el.dimensione):>10}")
        return 0
    if a.cmd == "esporta":
        ris = motore.scansiona(prof)
        scelte = {m: [e for e in els if a.tutto or e.predefinito] for m, els in ris.items()}
        ctx = Contesto(stampa)
        pw = None
        if a.cifra:
            import getpass
            pw = getpass.getpass(_("Password del pacchetto: "))
            if pw != getpass.getpass("Ripeti: "):
                print(_("Le password non coincidono.")); return 1
        pkg = motore.esporta(prof, scelte, a.destinazione, ctx, password=pw)
        print(_(f"\nPacchetto creato: {pkg.cartella}"))
        return 0
    if a.cmd == "importa":
        pkg = Pacchetto.apri(a.pacchetto)
        if pkg.bloccato:
            import getpass
            pkg.sblocca(getpass.getpass(_("Password del pacchetto: ")))
        scelte = {m: {e.id for e in els} for m, els in motore.contenuto(pkg).items()}
        ctx = Contesto(stampa)
        f = motore.importa(prof, pkg, scelte, ctx, {"sottocartella": a.sottocartella})
        print(_(f"\nFatto. Report: {f}"))
        return 0
    return 1


def main() -> int:
    args = sys.argv[1:]
    if args and args[0] != "--dominio":
        return cli(args)
    from .gui import avvia
    return avvia(dominio="--dominio" in args)


if __name__ == "__main__":
    sys.exit(main())
