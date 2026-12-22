"""Errori di copia: decide l'operatore (Riprova / Ignora / Ignora tutti / Annulla)."""
import pytest

from umt import motore
from umt.pacchetto import Pacchetto
from umt.moduli import base, app as mod_app
from umt.moduli.base import Contesto, Annullato, RIPROVA, IGNORA, IGNORA_TUTTI, ANNULLA
from test_migrazione import crea_home_windows, crea_home_linux, APP_FINTE, scrivi


@pytest.fixture(autouse=True)
def finti(monkeypatch):
    monkeypatch.setattr(mod_app, "inventario", lambda p: APP_FINTE[p.os])


def guasto(monkeypatch, nomi, volte=99, errore=PermissionError(13, "Permission denied")):
    """I file in `nomi` falliscono le prime `volte` volte."""
    vero = base._copia_file
    conta = {}

    def finto(src, dst, ctx):
        if src.name in nomi and conta.get(src.name, 0) < volte:
            conta[src.name] = conta.get(src.name, 0) + 1
            raise errore
        return vero(src, dst, ctx)
    monkeypatch.setattr(base, "_copia_file", finto)
    return conta


def esporta(home, tmp_path, ctx):
    (tmp_path / "usb").mkdir(exist_ok=True)
    ris = motore.scansiona(home)
    ris.pop("profilo", None)          # il profilo completo ricopierebbe gli stessi file
    return motore.esporta(home, ris, tmp_path / "usb", ctx)


def test_ignora_continua(tmp_path, monkeypatch):
    w = crea_home_windows(tmp_path)
    guasto(monkeypatch, {"Preventivo.docx"})
    domande = []
    ctx = Contesto()
    ctx.chiedi = lambda nome, msg: domande.append((nome, msg)) or IGNORA
    pkg = esporta(w, tmp_path, ctx)
    assert pkg.manifest["completo"]
    assert len(domande) == 1 and "Preventivo.docx" in domande[0][0] and "in uso" in domande[0][1]
    avvisi = [e for e in ctx.esiti if "non copiati" in e.testo]
    assert avvisi and "Preventivo.docx" in avvisi[0].dettagli[0]
    # il resto c'è
    l = crea_home_linux(tmp_path)
    p = Pacchetto.apri(pkg.cartella)
    motore.importa(l, p, {m: {e.id for e in els} for m, els in motore.contenuto(p).items()}, Contesto())
    assert not (l.home / "Scrivania/Preventivo.docx").exists()
    assert (l.home / "Documenti/Fatture/2025/fattura 001.pdf").is_file()


def test_riprova(tmp_path, monkeypatch):
    w = crea_home_windows(tmp_path)
    conta = guasto(monkeypatch, {"Preventivo.docx"}, volte=2)
    risposte = iter([RIPROVA, RIPROVA])
    ctx = Contesto()
    ctx.chiedi = lambda n, m: next(risposte)
    esporta(w, tmp_path, ctx)
    assert conta["Preventivo.docx"] == 2
    assert not any("non copiati" in e.testo for e in ctx.esiti)
    assert ctx.fatti == ctx.totale or ctx.fatti <= ctx.totale      # avanzamento non gonfiato


def test_ignora_tutti_chiede_una_volta(tmp_path, monkeypatch):
    w = crea_home_windows(tmp_path)
    guasto(monkeypatch, {"Preventivo.docx", "fattura 001.pdf", "IMG_0001.JPG"})
    domande = []
    ctx = Contesto()
    ctx.chiedi = lambda n, m: domande.append(n) or IGNORA_TUTTI
    esporta(w, tmp_path, ctx)
    assert len(domande) == 1
    avv = next(e for e in ctx.esiti if "non copiati" in e.testo)
    assert len(avv.dettagli) == 3


def test_annulla(tmp_path, monkeypatch):
    w = crea_home_windows(tmp_path)
    guasto(monkeypatch, {"Preventivo.docx"})
    ctx = Contesto()
    ctx.chiedi = lambda n, m: ANNULLA
    with pytest.raises(Annullato):
        esporta(w, tmp_path, ctx)


def test_senza_interfaccia_non_si_ferma(tmp_path, monkeypatch):
    w = crea_home_windows(tmp_path)
    guasto(monkeypatch, {"Preventivo.docx"}, errore=OSError(5, "Input/output error"))
    ctx = Contesto()
    pkg = esporta(w, tmp_path, ctx)
    assert pkg.manifest["completo"]
    assert "Errore di lettura" in next(e for e in ctx.esiti if "non copiati" in e.testo).dettagli[0]


def test_errore_su_file_singolo_e_in_importazione(tmp_path, monkeypatch):
    w = crea_home_windows(tmp_path)
    pkg = esporta(w, tmp_path, Contesto())
    guasto(monkeypatch, {"TranscodedWallpaper"})          # non tocca: l'import usa i file del pacchetto
    l = crea_home_linux(tmp_path)
    vero = base._copia_file

    def finto(src, dst, ctx):
        if dst.name == "Logo Aziendale.ttf":
            raise OSError(28, "No space left on device")
        return vero(src, dst, ctx)
    monkeypatch.setattr(base, "_copia_file", finto)
    domande = []
    ctx = Contesto()
    ctx.chiedi = lambda n, m: domande.append(m) or IGNORA
    p = Pacchetto.apri(pkg.cartella)
    motore.importa(l, p, {m: {e.id for e in els} for m, els in motore.contenuto(p).items()}, ctx)
    assert any("Spazio esaurito" in d for d in domande)
    assert (l.home / "Scrivania/Preventivo.docx").is_file()


def test_modulo_che_va_in_errore(tmp_path, monkeypatch):
    w = crea_home_windows(tmp_path)
    from umt.moduli import browser
    monkeypatch.setattr(browser.ModuloBrowser, "esporta", lambda *a: 1 / 0)
    ctx = Contesto()
    ctx.chiedi = lambda n, m: IGNORA
    pkg = esporta(w, tmp_path, ctx)
    assert pkg.manifest["completo"] and "browser" not in pkg.manifest["moduli"]
    assert any(e.livello == "errore" and "Browser" in e.testo for e in ctx.esiti)
