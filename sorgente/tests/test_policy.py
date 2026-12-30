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
