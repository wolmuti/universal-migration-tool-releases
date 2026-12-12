"""Orchestrazione: scansione, esportazione e importazione."""
from __future__ import annotations
from .i18n import _

import shutil
from pathlib import Path

from .moduli import tutti
from .moduli.base import Contesto, Elemento, ErroreSpazio, Annullato, decidi, RIPROVA
from .pacchetto import Pacchetto, ErrorePacchetto
from .sistema import NOMI_OS, formato_byte
from . import report

MARGINE = 1.03   # 3% di spazio in più per sicurezza

LEGGIMI = _("""PACCHETTO DI MIGRAZIONE – UNIVERSAL MIGRATION TOOL
=================================================

Creato su: {computer} ({os}) il {data}

1. Collega questo disco al NUOVO computer.
2. Avvia Universal Migration Tool e scegli «Questo è il computer nuovo».
3. Seleziona questa cartella.

ATTENZIONE: il pacchetto contiene documenti personali e, se hai incluso
Firefox/Thunderbird, anche password salvate. Conservalo con cura e
cancellalo quando la migrazione è terminata e verificata.
""")


LEGGIMI_CIFRATO = _("""
Il pacchetto è CIFRATO (AES-256): all'importazione Universal Migration Tool chiederà la password.
Senza la password i dati non sono recuperabili.
""")


def moduli_per_id() -> dict:
    return {m.id: m for m in tutti()}


def scansiona(profilo, moduli=None, avanzamento=None) -> dict[str, list[Elemento]]:
    moduli = moduli or tutti()
    out = {}
    for i, m in enumerate(moduli):
        if avanzamento:
            avanzamento(i, len(moduli), _(f"Analisi: {m.nome}…"))
        try:
            out[m.id] = m.rileva(profilo)
        except Exception as e:          # un modulo rotto non deve bloccare gli altri
            out[m.id] = []
            print(_(f"[{m.id}] errore in rilevamento: {e}"))
    return out


def spazio_libero(cartella: Path) -> int:
    return shutil.disk_usage(cartella).free


def esporta(profilo, scelte: dict[str, list[Elemento]], destinazione: Path,
            ctx: Contesto, moduli=None, password: str | None = None) -> Pacchetto:
    mod = {m.id: m for m in (moduli or tutti())}
    ctx.totale = sum(e.dimensione for els in scelte.values() for e in els)
    libero = spazio_libero(destinazione)
    if ctx.totale * MARGINE > libero:
        raise ErroreSpazio(_(f"Servono {formato_byte(ctx.totale * MARGINE)}, sul disco ci sono "
                           f"{formato_byte(libero)} liberi."))
    cifratore = None
    if password:
        from .cifratura import Cifratore
        ctx.messaggio(_("Preparazione della cifratura…"))
        cifratore = Cifratore.nuovo(password)
        ctx.cifratore = cifratore
    pkg = Pacchetto.crea(destinazione, profilo.descrizione(), cifratore)
    (pkg.cartella / _("LEGGIMI.txt")).write_text(LEGGIMI.format(
        computer=profilo.nome_computer or "?", os=NOMI_OS[profilo.os],
        data=pkg.manifest["creato"].replace("T", " ")) + (LEGGIMI_CIFRATO if password else ""),
        encoding="utf-8")
    for mid, elementi in scelte.items():
        if not elementi:
            continue
        ctx.controlla()
        ctx.modulo_corrente = mod[mid].nome
        while True:
            try:
                pkg.manifest["moduli"][mid] = mod[mid].esporta(profilo, elementi, pkg, ctx)
                break
            except (Annullato, ErroreSpazio):
                raise
            except Exception as e:            # errore inatteso in un modulo: decide l'operatore
                if decidi(ctx, mod[mid].nome, e) != RIPROVA:
                    ctx.esito("errore", _(f"{mod[mid].nome}: non esportato ({e})"))
                    break
        pkg.salva()                     # salvataggio progressivo: un pacchetto interrotto resta leggibile
    _riepilogo_saltati(ctx)
    pkg.manifest["completo"] = True
    pkg.manifest["esiti_esportazione"] = [e.__dict__ for e in ctx.esiti]
    pkg.salva()
    return pkg


def _riepilogo_saltati(ctx: Contesto) -> None:
    if ctx.file_saltati:
        ctx.modulo_corrente = _("Copia")
        ctx.esito("avviso", _(f"{len(ctx.file_saltati)} file non copiati (ignorati dall'operatore)"),
                  list(ctx.file_saltati))
        ctx.file_saltati = []


def contenuto(pkg: Pacchetto, moduli=None) -> dict[str, list[Elemento]]:
    mod = {m.id: m for m in (moduli or tutti())}
    return {mid: mod[mid].elementi_importabili(sez)
            for mid, sez in pkg.manifest.get("moduli", {}).items() if mid in mod}


def importa(profilo, pkg: Pacchetto, scelte: dict[str, set[str]], ctx: Contesto,
            opzioni: dict | None = None, moduli=None, salva_report: bool = True) -> Path | None:
    opzioni = opzioni or {}
    if pkg.bloccato:
        raise ErrorePacchetto(_("Il pacchetto è cifrato: serve la password."))
    if pkg.cifrato:
        return _importa_cifrato(profilo, pkg, scelte, ctx, opzioni, moduli, salva_report)
    mod = {m.id: m for m in (moduli or tutti())}
    ctx.os_dest = profilo.os
    ctx.simulazione = not profilo.reale
    elementi = contenuto(pkg, list(mod.values()))
    ctx.totale = sum(e.dimensione for mid, els in elementi.items() for e in els
                     if e.id in scelte.get(mid, set()))
    if not pkg.manifest.get("completo"):
        ctx.modulo_corrente = "Pacchetto"
        ctx.esito("avviso", _("Il pacchetto non è completo (esportazione interrotta): "
                  "verrà importato ciò che contiene."))
    for mid, sez in pkg.manifest.get("moduli", {}).items():
        if mid not in mod or not scelte.get(mid):
            continue
        ctx.controlla()
        ctx.modulo_corrente = mod[mid].nome
        while True:
            try:
                mod[mid].importa(profilo, sez, scelte[mid], pkg, ctx, opzioni)
                break
            except (Annullato, ErroreSpazio):
                raise
            except Exception as e:
                if decidi(ctx, mod[mid].nome, e) != RIPROVA:
                    ctx.esito("errore", _(f"{mod[mid].nome}: errore imprevisto ({e})"))
                    break
    _riepilogo_saltati(ctx)
    if not salva_report:
        return None
    return report.salva(profilo, pkg, ctx)


def _importa_cifrato(profilo, pkg, scelte, ctx, opzioni, moduli, salva_report):
    """Decifra in una cartella temporanea nella home (stesso disco della destinazione),
    importa spostando i file e cancella la cartella temporanea in ogni caso."""
    import os
    tmp = profilo.home / f".umt-decifra-{os.urandom(4).hex()}"
    dim = pkg.dimensione_dati()
    try:
        libero = spazio_libero(profilo.home)
    except OSError:
        libero = dim * 2
    if dim * MARGINE > libero:
        raise ErroreSpazio(_(f"Servono {formato_byte(dim * MARGINE)} liberi su questo computer, "
                           f"ce ne sono {formato_byte(libero)}."))
    try:
        ctx.totale = dim
        ctx.fatti = 0
        ctx.modulo_corrente = _("Decifratura")
        chiaro = pkg.decifra_in(tmp, ctx)
        ctx.fatti = 0
        ctx.sposta = True
        return importa(profilo, chiaro, scelte, ctx, opzioni, moduli, salva_report)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# Anteprima
# ---------------------------------------------------------------------------
def anteprima_esportazione(profilo, scelte: dict[str, list[Elemento]], destinazione: Path | None,
                           cifrato: bool, moduli=None) -> list[tuple[str, list[str]]]:
    mod = {m.id: m for m in (moduli or tutti())}
    sezioni = []
    tot = 0
    for mid, els in scelte.items():
        if not els:
            continue
        righe = []
        for e in els:
            tot += e.dimensione
            righe.append(e.nome.split("\n")[0] + (f"  ({formato_byte(e.dimensione)})" if e.dimensione else ""))
            if e.nota:
                righe.append("      " + e.nota)
        sezioni.append((mod[mid].nome, righe))
    riepilogo = [_(f"Da: {profilo.nome_computer or 'questo computer'} ({NOMI_OS[profilo.os]}), utente {profilo.utente}"),
                 _(f"Totale: {formato_byte(tot)}"),
                 _("Pacchetto CIFRATO con password (AES-256)") if cifrato else
                 _("Pacchetto NON cifrato: chi ha il disco può leggere i dati")]
    if destinazione:
        riepilogo.insert(1, _(f"Destinazione: {destinazione}"))
    riepilogo.append(_("Nessun file di questo computer viene modificato o cancellato."))
    return [(_("Riepilogo"), riepilogo)] + sezioni


def anteprima_importazione(profilo, pkg: Pacchetto, scelte: dict[str, set[str]],
                           opzioni: dict | None = None, moduli=None):
    """Restituisce (sezioni, proposte_programmi)."""
    opzioni = opzioni or {}
    mod = {m.id: m for m in (moduli or tutti())}
    o = pkg.manifest.get("origine", {})
    sezioni = [(_("Riepilogo"), [
        _(f"Da: {o.get('computer') or 'vecchio PC'} ({o.get('nome_os', '')}) → "
        f"{profilo.nome_computer or 'questo computer'} ({NOMI_OS[profilo.os]}), utente {profilo.utente}"),
        _("Nessun file esistente viene sovrascritto; le configurazioni sostituite restano come .bak-umt."),
    ] + ([_("Il pacchetto verrà prima decifrato in una cartella temporanea, poi cancellata.")] if pkg.cifrato else []))]
    proposte = []
    for mid, sez in pkg.manifest.get("moduli", {}).items():
        if mid not in mod or not scelte.get(mid):
            continue
        try:
            righe = mod[mid].anteprima(profilo, sez, scelte[mid], pkg, opzioni)
        except Exception as e:
            righe = [_(f"(anteprima non disponibile: {e})")]
        if righe:
            sezioni.append((mod[mid].nome, righe))
        if mid == "app":
            proposte = mod[mid].proposte(profilo, sez, scelte[mid])
    return sezioni, proposte
