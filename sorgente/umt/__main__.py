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
    import os
    from . import motore, offline
    from .sistema import Profilo, NOMI_OS, formato_byte
    from .pacchetto import Pacchetto
    from .moduli.base import Contesto

    ap = argparse.ArgumentParser(prog="umt")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def sorgente(p):
        p.add_argument("--da-disco", type=Path, help=_("legge dal disco del vecchio PC (radice o cartella utente)"))
        p.add_argument("--utente", help=_("utente da migrare se sul disco ce ne sono più di uno"))
    sorgente(sub.add_parser("scansiona"))
    e = sub.add_parser("esporta")
    e.add_argument("destinazione", type=Path)
    sorgente(e)
    e.add_argument("--tutto", action="store_true", help=_("include anche gli elementi non preselezionati"))
    e.add_argument("--moduli", help=_("solo questi moduli, separati da virgola (es. cartelle,browser)"))
    e.add_argument("--cifra", action="store_true", help=_("chiede una password e cifra il pacchetto"))
    e.add_argument("--password-env", help=_("cifra con la password contenuta in questa variabile d'ambiente"))
    i = sub.add_parser("importa")
    i.add_argument("pacchetto", type=Path)
    i.add_argument("--sottocartella", default=None, help=_('es. "Dal vecchio PC"'))
    i.add_argument("--password-env", help=_("password del pacchetto da questa variabile d'ambiente"))
    a = ap.parse_args(argv)

    prof = Profilo.corrente()
    if getattr(a, "da_disco", None):
        os_, utenti = offline.utenti_su_disco(a.da_disco)
        scelti = [u for u in utenti if not a.utente or u.nome.lower() == a.utente.lower()]
        if not os_ or len(scelti) != 1:
            print(_("Utenti trovati sul disco:"), ", ".join(u.nome for u in utenti) or "-")
            print(_("Indica l'utente con --utente NOME."))
            return 2
        u = scelti[0]
        radice = offline.radice_da_home(u.home) if os_ == "windows" else offline.radice_unix(u.home, os_)
        prof = Profilo.da_disco(u.home, os_, radice)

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
        moduli = set(a.moduli.split(",")) if a.moduli else None
        scelte = {m: [e for e in els if a.tutto or e.predefinito] for m, els in ris.items()
                  if moduli is None or m in moduli}
        ctx = Contesto(stampa)
        pw = os.environ.get(a.password_env) if a.password_env else None
        if a.cifra and not pw:
            import getpass
            pw = getpass.getpass(_("Password del pacchetto: "))
            if pw != getpass.getpass(_("Ripeti: ")):
                print(_("Le password non coincidono.")); return 1
        a.destinazione.mkdir(parents=True, exist_ok=True)
        pkg = motore.esporta(prof, scelte, a.destinazione, ctx, password=pw)
        print(_(f"\nPacchetto creato: {pkg.cartella}"))
        return 0
    if a.cmd == "importa":
        cand = Pacchetto.cerca(a.pacchetto)
        pkg = Pacchetto.apri(cand[0] if cand else a.pacchetto)
        if pkg.bloccato:
            pw = os.environ.get(a.password_env) if a.password_env else None
            if not pw:
                import getpass
                pw = getpass.getpass(_("Password del pacchetto: "))
            pkg.sblocca(pw)
        scelte = {m: {e.id for e in els} for m, els in motore.contenuto(pkg).items()}
        ctx = Contesto(stampa)
        f = motore.importa(prof, pkg, scelte, ctx, {"sottocartella": a.sottocartella})
        print(_(f"\nFatto. Report: {f}"))
        for e in ctx.esiti:
            if e.livello == "errore":
                print("ERRORE:", e.modulo, e.testo, *e.dettagli[:5], sep="\n  ")
        return 1 if any(e.livello == "errore" for e in ctx.esiti) else 0
    return 1


def main() -> int:
    args = sys.argv[1:]
    if args and args[0] != "--dominio":
        return cli(args)
    from .gui import avvia
    return avvia(dominio="--dominio" in args)


if __name__ == "__main__":
    sys.exit(main())
