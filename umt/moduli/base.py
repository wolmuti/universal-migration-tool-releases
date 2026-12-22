"""Classi comuni ai moduli di migrazione e funzioni di copia sicura."""
from __future__ import annotations
from ..i18n import _

import errno
import os
import threading
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Callable

from ..compat import (e_spazzatura, nome_sicuro, case_insensitive, nome_libero,
                      leggi_url_collegamento, scrivi_collegamento,
                      ESTENSIONI_COLLEGAMENTO_WEB, ESTENSIONI_INUTILI, MAX_PATH_WINDOWS)
from ..sistema import WINDOWS, LINUX

BLOCCO = 1024 * 1024


class Annullato(Exception):
    pass


class ErroreSpazio(Exception):
    pass


RIPROVA, IGNORA, IGNORA_TUTTI, ANNULLA = "riprova", "ignora", "ignora_tutti", "annulla"


def spiega_errore(e: BaseException, nome: str = "") -> str:
    """Messaggio comprensibile per l'operatore."""
    n = getattr(e, "errno", None)
    win = getattr(e, "winerror", None)
    if n == errno.EFBIG:
        return (_("Il file supera i 4 GB e il disco di destinazione è formattato FAT32: "
                "riformattalo in exFAT, oppure ignora questo file."))
    if n == errno.ENOSPC:
        return _("Spazio esaurito sul disco di destinazione: libera spazio e premi Riprova.")
    if win in (32, 33) or isinstance(e, PermissionError):
        return (_("Il file è in uso o non hai i permessi per leggerlo. Chiudi il programma che "
                "lo usa e premi Riprova, oppure ignoralo."))
    if win in (362, 389, 390, 392, 394) or n == errno.EINVAL:
        return (_("Il file è solo su OneDrive/cloud e non è stato possibile scaricarlo: "
                "verifica la connessione e che OneDrive sia avviato."))
    if n == errno.EIO or win in (23, 1117):
        return _("Errore di lettura/scrittura del disco: il file potrebbe essere danneggiato.")
    if isinstance(e, FileNotFoundError):
        return _("Il file non esiste più (forse è stato spostato o cancellato durante la copia).")
    return str(getattr(e, "strerror", None) or e)


def decidi(ctx: "Contesto", nome: str, e: BaseException) -> str:
    """Chiede all'operatore cosa fare con un errore. Senza interfaccia: ignora e annota."""
    msg = spiega_errore(e, nome)
    if ctx.ignora_tutti or ctx.chiedi is None:
        scelta = IGNORA
    else:
        scelta = ctx.chiedi(nome, msg)
    if scelta == IGNORA_TUTTI:
        ctx.ignora_tutti = True
        scelta = IGNORA
    if scelta == ANNULLA:
        raise Annullato()
    if scelta == IGNORA:
        ctx.file_saltati.append(f"{nome}: {msg}")
    return scelta


@dataclass
class Elemento:
    """Una cosa che l'utente può scegliere se migrare."""
    id: str
    nome: str
    dimensione: int = 0
    n_file: int = 0
    predefinito: bool = True
    nota: str = ""
    dettagli: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Elemento":
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


@dataclass
class Esito:
    modulo: str
    livello: str          # "ok" | "avviso" | "azione" | "errore"
    testo: str
    dettagli: list = field(default_factory=list)
    comando: str = ""


class Contesto:
    """Avanzamento, annullamento ed esiti condivisi durante esportazione/importazione."""

    def __init__(self, avanzamento: Callable[[int, int, str], None] | None = None,
                 os_dest: str | None = None, simulazione: bool = False):
        self._cb = avanzamento
        self.annulla_evento = threading.Event()
        self.fatti = 0
        self.totale = 0
        self.esiti: list[Esito] = []
        self.os_dest = os_dest
        self.simulazione = simulazione   # True = niente comandi di sistema
        self.modulo_corrente = ""
        self.chiedi = None                    # callable(nome, messaggio) -> RIPROVA|IGNORA|IGNORA_TUTTI|ANNULLA
        self.ignora_tutti = False
        self.file_saltati: list[str] = []
        self.cifratore = None                 # esportazione cifrata
        self.sposta = False                   # importazione da pacchetto decifrato: sposta invece di copiare
        self.profili_da_associare: list[dict] = []   # profili Windows completi da collegare a un account
        self.programmi: list[dict] = []       # proposte di installazione (modulo app)
        self.programmi_origine: list[str] = []

    def controlla(self) -> None:
        if self.annulla_evento.is_set():
            raise Annullato()

    def avanza(self, n: int, msg: str = "") -> None:
        self.fatti += n
        if self._cb:
            self._cb(self.fatti, self.totale, msg)

    def messaggio(self, msg: str) -> None:
        if self._cb:
            self._cb(self.fatti, self.totale, msg)

    def esito(self, livello: str, testo: str, dettagli=None, comando: str = "") -> None:
        self.esiti.append(Esito(self.modulo_corrente, livello, testo, list(dettagli or []), comando))


class Modulo:
    id = "base"
    nome = "Modulo"
    descrizione = ""

    def rileva(self, profilo) -> list[Elemento]:
        return []

    def esporta(self, profilo, elementi: list[Elemento], pacchetto, ctx: Contesto) -> dict:
        raise NotImplementedError

    def elementi_importabili(self, sezione: dict) -> list[Elemento]:
        return [Elemento.from_dict(e) for e in sezione.get("elementi", [])]

    def importa(self, profilo, sezione: dict, scelti: set[str], pacchetto, ctx: Contesto,
                opzioni: dict) -> None:
        raise NotImplementedError

    def anteprima(self, profilo, sezione: dict, scelti: set[str], pacchetto, opzioni: dict) -> list[str]:
        """Righe che descrivono cosa farà l'importazione (prima di farla)."""
        from ..sistema import formato_byte
        return [f"{e.nome}" + (f" ({formato_byte(e.dimensione)})" if e.dimensione else "")
                for e in self.elementi_importabili(sezione) if e.id in scelti]


# ---------------------------------------------------------------------------
# Copia file
# ---------------------------------------------------------------------------
def copia_file(src: Path, dst: Path, ctx: Contesto) -> bool:
    """Copia un file. In caso di errore chiede all'operatore (Riprova / Ignora / Ignora tutti /
    Annulla). Restituisce True se copiato, False se ignorato."""
    while True:
        inizio = ctx.fatti
        try:
            _copia_file(src, dst, ctx)
            return True
        except (Annullato, KeyboardInterrupt):
            raise
        except OSError as e:
            ctx.fatti = inizio                    # l'avanzamento parziale non conta
            if decidi(ctx, str(src), e) == IGNORA:
                return False


def _copia_file(src: Path, dst: Path, ctx: Contesto) -> None:
    """Copia a blocchi con avanzamento e annullamento, conserva la data di modifica.
    Con ctx.cifratore il file viene cifrato; con ctx.sposta viene spostato (stesso disco)."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if ctx.sposta:
        try:
            size = src.stat().st_size
            os.replace(src, dst)
            ctx.avanza(size)
            return
        except OSError:
            pass                                  # dischi diversi: si copia
    tmp = dst.with_name(dst.name + ".umt-tmp")
    try:
        with open(src, "rb") as fi, open(tmp, "wb") as fo:
            if ctx.cifratore:
                ctx.cifratore.cifra_flusso(fi, fo, ctx.avanza, ctx.controlla)
            while not ctx.cifratore:
                ctx.controlla()
                b = fi.read(BLOCCO)
                if not b:
                    break
                fo.write(b)
                ctx.avanza(len(b))
        st = src.stat()
        os.utime(tmp, (st.st_atime, st.st_mtime))
        os.replace(tmp, dst)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def scrivi_nel_pacchetto(dst: Path, dati: bytes, ctx: Contesto) -> None:
    """Scrive un file generato (es. preferiti HTML) nel pacchetto, cifrandolo se serve."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(ctx.cifratore.cifra_bytes(dati) if ctx.cifratore else dati)


def nome_file_pacchetto(cartella: Path, nome: str, ctx: Contesto) -> Path:
    """Percorso nel pacchetto per un file singolo: nome opaco se cifrato."""
    if ctx.cifratore:
        return cartella / ctx.cifratore.nome_opaco(f"{cartella.name}/{nome}/{os.urandom(4).hex()}")
    return nome_libero(cartella, nome, "copia")


def _nome_pacchetto(nome: str, usati: set[str]) -> str:
    """Nome valido su qualunque disco esterno (exFAT/NTFS: regole Windows, no maiuscole/minuscole)."""
    s = nome_sicuro(nome, WINDOWS)
    base, i = s, 2
    while s.lower() in usati:
        stem, dot, ext = base.rpartition(".")
        s = f"{stem}~{i}.{ext}" if dot and stem else f"{base}~{i}"
        i += 1
    usati.add(s.lower())
    return s


def _giunzione(v) -> bool:
    """Giunzioni NTFS (es. «Dati applicazioni», «Documenti» dei vecchi Windows): puntano
    altrove e sono protette, vanno saltate come i collegamenti simbolici."""
    try:
        if hasattr(v, "is_junction") and v.is_junction():
            return True
        attr = getattr(v.stat(follow_symlinks=False), "st_file_attributes", 0)
        return bool(attr & 0x400) and v.is_dir(follow_symlinks=False) and not _cloud(attr)
    except OSError:
        return False


def _cloud(attr: int) -> bool:
    # cartelle di OneDrive & co.: reparse point ma con dati locali o scaricabili
    return bool(attr & 0x400000 or attr & 0x40000 or attr & 0x1000)


def esporta_albero(src: Path, dst: Path, ctx: Contesto, escludi_dir=None,
                   escludi_file=None) -> dict:
    """Copia una cartella nel pacchetto. Restituisce {percorso_pacchetto: percorso_originale}
    per i soli nomi che è stato necessario modificare, più statistiche."""
    mappa: dict[str, str] = {}
    stat = {"file": 0, "byte": 0, "saltati": [], "collegamenti_simbolici": 0}

    def visita(s: Path, d: Path, rel_orig: str, rel_pkg: str):
        ctx.controlla()
        d.mkdir(parents=True, exist_ok=True)      # anche se illeggibile: la voce esiste nel pacchetto
        try:
            voci = sorted(os.scandir(s), key=lambda e: e.name)
        except OSError as e:
            stat["saltati"].append(f"{rel_orig or s.name}: {e.strerror}")
            return
        usati: set[str] = set()
        for v in voci:
            if e_spazzatura(v.name):
                continue
            if v.is_symlink() or _giunzione(v):
                stat["collegamenti_simbolici"] += 1
                continue
            is_dir = v.is_dir(follow_symlinks=False)
            if is_dir and escludi_dir and escludi_dir(v.name):
                continue
            if not is_dir and escludi_file and escludi_file(v.name):
                continue
            ro = f"{rel_orig}/{v.name}" if rel_orig else v.name
            if ctx.cifratore:                       # pacchetto cifrato: nomi non leggibili
                np = ctx.cifratore.nome_opaco(ro)
            else:
                np = _nome_pacchetto(v.name, usati)
            rp = f"{rel_pkg}/{np}" if rel_pkg else np
            if np != v.name:
                mappa[rp] = ro
            if is_dir:
                visita(Path(v.path), d / np, ro, rp)
            elif v.is_file(follow_symlinks=False):
                ctx.messaggio(ro)
                if copia_file(Path(v.path), d / np, ctx):
                    stat["file"] += 1
                    try:
                        stat["byte"] += v.stat().st_size
                    except OSError:
                        pass

    visita(Path(src), Path(dst), "", "")
    return {"mappa_nomi": mappa, **stat}


def importa_albero(src: Path, dst: Path, mappa_nomi: dict, ctx: Contesto) -> dict:
    """Ricostruisce i nomi originali e li adatta al sistema di destinazione."""
    os_dest = ctx.os_dest
    insens = case_insensitive(os_dest)
    r = {"copiati": 0, "identici": 0, "rinominati": [], "collegamenti_convertiti": 0,
         "non_trasferibili": [], "percorsi_lunghi": [], "errori": []}
    inutili = ESTENSIONI_INUTILI.get(os_dest, set())

    def nome_dest(cartella: Path, nome: str, gia: dict[str, str]) -> str:
        n = nome_sicuro(nome, os_dest)
        chiave = n.lower() if insens else n
        if chiave in gia and gia[chiave] != nome:          # collisione maiuscole/minuscole
            stem, ext = os.path.splitext(n)
            i = 2
            while (f"{stem} ({i}){ext}".lower() if insens else f"{stem} ({i}){ext}") in gia:
                i += 1
            n = f"{stem} ({i}){ext}"
            chiave = n.lower() if insens else n
        gia[chiave] = nome
        return n

    def visita(s: Path, d: Path, rel_pkg: str):
        ctx.controlla()
        d.mkdir(parents=True, exist_ok=True)
        gia: dict[str, str] = {}
        for v in sorted(os.scandir(s), key=lambda e: e.name):
            rp = f"{rel_pkg}/{v.name}" if rel_pkg else v.name
            originale = mappa_nomi.get(rp, v.name).rsplit("/", 1)[-1]
            ext = os.path.splitext(originale)[1].lower()
            if v.is_dir():
                nd = nome_dest(d, originale, gia)
                if nd != originale:
                    r["rinominati"].append(f"{originale} → {nd}")
                visita(Path(v.path), d / nd, rp)
                continue
            size = v.stat().st_size
            # collegamenti Internet: si convertono nel formato del nuovo sistema
            if ext in ESTENSIONI_COLLEGAMENTO_WEB:
                url = leggi_url_collegamento(Path(v.path), ext)
                nativo = {WINDOWS: ".url", "mac": ".webloc", LINUX: ".desktop"}[os_dest]
                if url and ext != nativo:
                    scrivi_collegamento(d, nome_sicuro(Path(originale).stem, os_dest), url, os_dest)
                    r["collegamenti_convertiti"] += 1
                    ctx.avanza(size)
                    continue
                if not url and ext == ".desktop" and os_dest != LINUX:
                    r["non_trasferibili"].append(originale)
                    ctx.avanza(size)
                    continue
            if ext in inutili:
                r["non_trasferibili"].append(originale)
                ctx.avanza(size)
                continue
            nd = nome_dest(d, originale, gia)
            target = d / nd
            if target.exists():
                st = target.stat()
                if st.st_size == size and abs(st.st_mtime - v.stat().st_mtime) < 2.5:
                    r["identici"] += 1
                    ctx.avanza(size)
                    continue
                target = nome_libero(d, nd)
            if target.name != originale:
                r["rinominati"].append(f"{originale} → {target.name}")
            if os_dest == WINDOWS and len(str(target)) >= MAX_PATH_WINDOWS:
                r["percorsi_lunghi"].append(str(target))
            ctx.messaggio(originale)
            if copia_file(Path(v.path), target, ctx):
                r["copiati"] += 1

    visita(Path(src), Path(dst), "")
    return r


def riassumi_import(ctx: Contesto, titolo: str, r: dict) -> None:
    testo = _(f"{titolo}: {r['copiati']} file copiati")
    if r["identici"]:
        testo += _(f", {r['identici']} già presenti (saltati)")
    if r["collegamenti_convertiti"]:
        testo += _(f", {r['collegamenti_convertiti']} collegamenti web convertiti")
    ctx.esito("ok", testo)
    if r["rinominati"]:
        ctx.esito("avviso", _(f"{titolo}: {len(r['rinominati'])} nomi adattati al nuovo sistema"),
                  r["rinominati"][:200])
    if r["non_trasferibili"]:
        ctx.esito("avviso", _(f"{titolo}: {len(r['non_trasferibili'])} collegamenti a programmi "
                  "non utilizzabili sul nuovo sistema (non copiati)"), r["non_trasferibili"][:200])
    if r["percorsi_lunghi"]:
        ctx.esito("avviso", _(f"{titolo}: {len(r['percorsi_lunghi'])} percorsi oltre 260 caratteri: "
                  "alcuni programmi Windows potrebbero non aprirli"), r["percorsi_lunghi"][:50])
    if r["errori"]:
        ctx.esito("errore", _(f"{titolo}: {len(r['errori'])} file non copiati"), r["errori"][:200])


def stima_conflitti(src: Path, dst: Path, mappa_nomi: dict, cifrato: bool = False) -> dict:
    """Senza copiare nulla: quanti file sono nuovi, già identici o andranno rinominati."""
    from ..cifratura import dimensione_chiaro
    r = {"nuovi": 0, "identici": 0, "rinominati": 0}
    if not src.is_dir():
        return r

    def visita(s: Path, d: Path, rel: str):
        try:
            voci = list(os.scandir(s))
        except OSError:
            return
        for v in voci:
            rp = f"{rel}/{v.name}" if rel else v.name
            orig = mappa_nomi.get(rp, v.name).rsplit("/", 1)[-1]
            if v.is_dir():
                visita(Path(v.path), d / orig, rp)
                continue
            t = d / orig
            if not t.exists():
                r["nuovi"] += 1
                continue
            size = v.stat().st_size
            if cifrato:
                size = dimensione_chiaro(size)
            if t.is_file() and t.stat().st_size == size:
                r["identici"] += 1
            else:
                r["rinominati"] += 1
    visita(src, dst, "")
    return r
