"""Controlli delle policy Wolmuti che si possono verificare in automatico."""
import json
import os
import sys
from pathlib import Path

import pytest

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))

from umt import NOME_APP, __version__, i18n, wolmuti
from tools.traduzioni import mancanti


def test_cinque_lingue_complete():
    """Policy 1: nessun testo senza traduzione (blocca la pubblicazione)."""
    assert set(i18n.LINGUE) == {"it", "en", "fr", "pt", "es"}
    assert {l: v for l, v in mancanti().items() if v} == {}


def test_testi_fuori_dal_codice():
    """Il controllo vede anche gli errori degli script PowerShell e le note del catalogo dei programmi."""
    from tools.traduzioni import testi_catalogo, testi_powershell
    assert "Utente {} non trovato nel dominio" in testi_powershell()
    assert "L'account di destinazione è connesso: disconnettilo prima di procedere." in testi_powershell()
    assert "Il gestore archivi del sistema apre già zip, 7z e rar." in testi_catalogo()
    assert i18n.traduci("Utente mario non trovato nel dominio", "fr") == "Utilisateur mario introuvable dans le domaine"


def test_pagina_del_pacchetto_tradotta():
    """«Da Windows a Linux» segue la lingua, con o senza il nome dell'utente di origine."""
    for da in ("Windows", "Windows (mario)"):
        assert i18n.traduci(f"Da <b>{da}</b> a <b>Linux (anna)</b>", "es") == f"De <b>{da}</b> a <b>Linux (anna)</b>"


@pytest.mark.parametrize("lingua", ["it", "en", "fr", "pt", "es"])
def test_condizioni_in_ogni_lingua(lingua):
    """Policy 5: titolare, foro di Padova, versione 2 delle condizioni."""
    t = wolmuti.testo_condizioni(lingua)
    assert "Fly System di Toto Alex" in t and "IT04244390284" in t
    assert any(p in t for p in ("Padova", "Padua", "Padoue", "Pádua"))
    assert "Wolmuti Migration Tool" in t and "Universal" not in t
    assert wolmuti.VERSIONE_CONDIZIONI == 2


def test_nome_programma():
    """Policy 13: «Wolmuti» più la funzione, niente «by wolmuti» nei testi visibili."""
    assert NOME_APP == "Wolmuti Migration Tool"
    for f in (RADICE / "umt").rglob("*.py"):
        assert "by wolmuti" not in f.read_text(encoding="utf-8"), f


def test_componenti_elencati():
    """Policy 24: elenco dei componenti con licenza, visibile nel programma."""
    t = (RADICE / "umt" / "dati" / "legale" / "THIRD-PARTY.txt").read_text(encoding="utf-8")
    for nome in ("PySide6", "cryptography", "regipy", "Montserrat", "Inter"):
        assert nome in t
    assert (RADICE / "umt" / "dati" / "legale" / "LICENSE-GPL3.txt").exists()
    assert (RADICE / "SECURITY.md").exists()


def test_registro_non_preselezionato(qtbot=None):
    """Assistenza: il registro si allega solo se l'utente lo sceglie; l'utente vede che cosa invia."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from umt.gui_beta import ModuloFeedback
    m = ModuloFeedback()
    assert not m.ck_log.isChecked()
    m.messaggio.setPlainText("Prova di anteprima")
    assert "Prova di anteprima" in m.anteprima() and "registro" not in m.anteprima().lower()


def test_versione_semantica():
    import re
    assert re.fullmatch(r"\d+\.\d+\.\d+(-beta\.\d+)?", __version__)


def test_collegamenti_con_il_nome_nuovo():
    """Pagine del sito e repository con il nome nuovo; il codice interno dell'app resta quello vecchio."""
    c = json.loads((RADICE / "umt" / "dati" / "wolmuti.json").read_text(encoding="utf-8"))
    assert c["app"] == "universal-migration-tool"
    for lingua in ("it", "en", "fr", "pt", "es"):
        assert f"/{lingua}/wolmuti-migration-tool" in c[f"pagina_{lingua}"]
    for f in (RADICE / "umt" / "dati" / "legale").glob("*.txt"):
        assert "universal-migration-tool" not in f.read_text(encoding="utf-8"), f


def test_finestra_errore_copia(monkeypatch):
    """Nella finestra «Impossibile copiare un file» tutto è tradotto e nessun pulsante è tagliato."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QMessageBox, QMainWindow
    app = QApplication.instance() or QApplication([])
    from umt import gui, gui_tema
    gui_tema.carica_caratteri()
    monkeypatch.setattr(i18n, "LINGUA", "pt")
    visti = {}

    def apri(box):
        box.show(); app.processEvents()
        visti["testo"] = box.informativeText()
        visti["tagliati"] = [b.text() for b in box.buttons()
                             if b.width() < b.fontMetrics().horizontalAdvance(b.text()) + 32]
        box.buttons()[1].click()
    monkeypatch.setattr(QMessageBox, "exec", apri)

    class Finta(QMainWindow):
        lavoro = type("L", (), {"rispondi": staticmethod(lambda s: None)})
    f = Finta(); f.setStyleSheet(gui_tema.foglio_di_stile("chiaro"))
    gui.Finestra._chiedi_errore(f, "/x/Preventivo.docx", "msg")
    assert "Caminho: /x/Preventivo.docx" in visti["testo"] and visti["tagliati"] == []


def test_testi_dei_video():
    """Policy 13 e 17: video in 5 lingue, stesse scene e capitoli, con il nome nuovo."""
    cartella = RADICE / "docs" / "video" / "testi"
    t = {l: json.loads((cartella / f"{l}.json").read_text(encoding="utf-8")) for l in ("it", "en", "fr", "pt", "es")}
    for lingua, voci in t.items():
        for video in ("presentazione", "come-iniziare"):
            v, it = voci[video], t["it"][video]
            assert [set(s) for s in v["scene"]] == [set(s) for s in it["scene"]], (lingua, video)
            assert len(v["capitoli"]) == len(it["capitoli"]), (lingua, video)
            assert "Wolmuti Migration Tool" in v["titolo"] and len(v["titolo"]) <= 100, (lingua, video)
            assert "Universal" not in json.dumps(v["scene"]) + v["titolo"], (lingua, video)
