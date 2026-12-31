"""Interfaccia in inglese: traduzioni esatte, con valori variabili e processo completo."""
import json
import os
import subprocess
import sys
from pathlib import Path

from umt import i18n

RADICE = Path(__file__).resolve().parent.parent


def test_traduzioni_esatte_e_modelli():
    t = lambda s: i18n.traduci(s, "en")
    assert t("Avanti") == "Next"
    assert t("Scrivania: 12 file copiati") == "Desktop: 12 files copied"
    assert t("Google Chrome (Mario) – 3 preferiti") == "Google Chrome (Mario) – 3 bookmarks"
    assert t("Selezionati: 4 elementi · 1,2 GB") == "Selected: 4 items · 1,2 GB"
    assert t("testo sconosciuto") == "testo sconosciuto"
    assert i18n.traduci("Avanti", "it") == "Avanti"


def test_segnaposto_coerenti():
    testi = json.loads((RADICE / "umt/dati/en.json").read_text(encoding="utf-8"))["testi"]
    import re
    for it, en in testi.items():
        assert len(re.findall(r"\{\w*\}", it)) == len(re.findall(r"\{\w*\}", en)), it
        assert en.strip(), it


def test_lingua_dal_sistema(monkeypatch, tmp_path):
    monkeypatch.delenv("UMT_LINGUA", raising=False)
    monkeypatch.setattr(i18n, "cartella_impostazioni", lambda: tmp_path)
    monkeypatch.setattr(i18n, "lingua_sistema", lambda: "de")
    assert i18n.risolvi() == "en"                       # resto del mondo → inglese
    monkeypatch.setattr(i18n, "lingua_sistema", lambda: "it")
    assert i18n.risolvi() == "it"
    i18n.salva_impostazione("lingua", "en")             # scelta dal menu
    assert i18n.risolvi() == "en"


def test_processo_completo_in_inglese(tmp_path):
    script = f"""
import sys; sys.path.insert(0, {str(RADICE / 'tests')!r})
from pathlib import Path
import test_migrazione as T
from umt.moduli import app as A
A.inventario = lambda p: T.APP_FINTE[p.os]
from umt import motore
from umt.pacchetto import Pacchetto
from umt.moduli.base import Contesto
b = Path({str(tmp_path)!r}); w = T.crea_home_windows(b); l = T.crea_home_linux(b); (b/'usb').mkdir()
ris = motore.scansiona(w)
print('NOMI', [e.nome for e in ris['cartelle']], ris['browser'][0].nome)
pkg = motore.esporta(w, ris, b/'usb', Contesto(), password='Secret!2026')
p = Pacchetto.apri(pkg.cartella); p.sblocca('Secret!2026')
ctx = Contesto()
rep = motore.importa(l, p, {{m: {{e.id for e in els}} for m, els in motore.contenuto(p).items()}}, ctx)
print('REPORT', rep.name)
print('README', sorted(x.name for x in pkg.cartella.iterdir()))
"""
    # si aggiunge a PYTHONPATH senza sostituirlo: la compilazione macOS universale tiene lì cryptography
    percorsi = os.pathsep.join(filter(None, [str(RADICE), os.environ.get("PYTHONPATH")]))
    env = dict(os.environ, UMT_LINGUA="en", PYTHONPATH=percorsi)
    r = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, env=env, cwd=RADICE)
    assert r.returncode == 0, r.stderr
    assert "'Desktop', 'Documents'" in r.stdout and "3 bookmarks" in r.stdout
    assert "REPORT Migration report.html" in r.stdout and "README.txt" in r.stdout
    rep = next((tmp_path / "home_anna" / "Scrivania").glob("Migration report*.html")).read_text()
    assert "What to do now" in rep and "Cosa fare adesso" not in rep
    assert "Bookmarks saved in" in rep
    assert (tmp_path / "home_anna/Documenti/Bookmarks from old PC").is_dir()
