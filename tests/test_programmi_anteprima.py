"""Impostazioni dei programmi, installazione durante l'import e anteprima."""
import json
import os
import stat
from pathlib import Path

import pytest

from umt import motore
from umt.sistema import Profilo, WINDOWS, MAC, LINUX
from umt.pacchetto import Pacchetto
from umt.moduli import app as mod_app, impostazioni_app as imp
from umt.moduli.base import Contesto
from test_migrazione import scrivi, crea_home_windows, crea_home_linux, APP_FINTE


@pytest.fixture(autouse=True)
def finti(monkeypatch):
    monkeypatch.setattr(mod_app, "inventario", lambda p: APP_FINTE[p.os])
    monkeypatch.setattr(imp, "leggi_sessioni_putty", lambda p: [
        {"nome": "Server Cliente", "host": "10.0.0.5", "utente": "admin", "porta": 2222, "protocollo": "ssh"},
        {"nome": "nas", "host": "nas.local", "porta": 22}] if p.os == WINDOWS else [])


def prepara_win(tmp_path):
    w = crea_home_windows(tmp_path)
    h = w.home
    scrivi(h / "AppData/Roaming/Code/User/settings.json", '{"editor.fontSize": 15}')
    scrivi(h / "AppData/Roaming/Code/User/snippets/python.json", "{}")
    scrivi(h / "AppData/Roaming/Code/User/workspaceStorage/x/state.vscdb", "NO")
    scrivi(h / ".vscode/extensions/extensions.json", json.dumps(
        [{"identifier": {"id": "ms-python.python"}}, {"identifier": {"id": "esbenp.prettier-vscode"}}]))
    scrivi(h / "AppData/Roaming/Microsoft/Templates/Normal.dotm", "DOTM")
    scrivi(h / "AppData/Roaming/Microsoft/Signatures/Ufficio.htm", "<b>Mario</b>")
    scrivi(h / "AppData/Roaming/FileZilla/sitemanager.xml", "<Servers/>")
    scrivi(h / "AppData/Roaming/FileZilla/filezilla.xml", "NO")
    scrivi(h / "AppData/Roaming/LibreOffice/4/user/autocorr/acor_it-IT.dat", "AC")
    scrivi(h / "AppData/Roaming/LibreOffice/4/user/registrymodifications.xcu", "<x/>")
    scrivi(h / ".gitconfig", "[user]\n\tname = Mario\n")
    scrivi(h / ".ssh/id_ed25519", "PRIVATA")
    scrivi(h / ".ssh/id_ed25519.pub", "PUB")
    return w


def scelte_tutte(pkg):
    return {m: {e.id for e in els} for m, els in motore.contenuto(pkg).items()}


def test_impostazioni_windows_verso_linux(tmp_path):
    w = prepara_win(tmp_path)
    l = crea_home_linux(tmp_path)
    scrivi(l.home / ".config/Code/User/settings.json", '{"vecchio": true}')
    scrivi(l.home / ".gitconfig", "[user]\n\tname = Anna\n")
    ris = motore.scansiona(w)
    ids = {e.id: e for e in ris["impostazioni"]}
    assert {"vscode", "office-modelli", "outlook-firme", "filezilla", "libreoffice", "git", "ssh", "putty"} <= set(ids)
    assert ids["ssh"].predefinito is False
    assert "2 estensioni" in ids["vscode"].nota
    ris["impostazioni"] = list(ids.values())             # include anche SSH
    (tmp_path / "usb").mkdir()
    pkg = motore.esporta(w, ris, tmp_path / "usb", Contesto())
    pkg = Pacchetto.apri(pkg.cartella)
    ctx = Contesto()
    motore.importa(l, pkg, scelte_tutte(pkg), ctx)
    h = l.home
    # VS Code: impostazioni applicate, precedenti conservate, workspaceStorage escluso
    assert json.loads((h / ".config/Code/User/settings.json").read_text()) == {"editor.fontSize": 15}
    assert list((h / ".config/Code/User").glob("settings.json.bak-umt-*"))
    assert (h / ".config/Code/User/snippets/python.json").is_file()
    assert not (h / ".config/Code/User/workspaceStorage").exists()
    azioni = [e for e in ctx.esiti if e.livello == "azione"]
    assert any("code --install-extension ms-python.python" in d for e in azioni for d in e.dettagli)
    # LibreOffice e FileZilla nelle posizioni Linux
    assert (h / ".config/libreoffice/4/user/autocorr/acor_it-IT.dat").is_file()
    assert (h / ".config/filezilla/sitemanager.xml").is_file()
    assert not (h / ".config/filezilla/filezilla.xml").exists()
    # Git: file singolo nella home, con backup
    assert "Mario" in (h / ".gitconfig").read_text()
    assert list(h.glob(".gitconfig.bak-umt-*"))
    # SSH con permessi corretti
    if os.name != "nt":                                  # su Windows i permessi Unix non esistono
        assert stat.S_IMODE((h / ".ssh/id_ed25519").stat().st_mode) == 0o600
        assert stat.S_IMODE((h / ".ssh").stat().st_mode) == 0o700
    # PuTTY → ~/.ssh/config
    cfg = (h / ".ssh/config").read_text()
    assert "Host Server-Cliente" in cfg and "HostName 10.0.0.5" in cfg and "Port 2222" in cfg
    assert "Host nas" in cfg
    # Office: non applicabile su Linux → in Documenti con istruzioni
    alt = h / "Documenti/Impostazioni dal vecchio PC"
    assert (alt / "office-modelli/Normal.dotm").is_file()
    assert (alt / "outlook-firme/Ufficio.htm").is_file()
    assert any("non applicabile" in e.testo for e in azioni)


def test_impostazioni_windows_verso_windows(tmp_path):
    w = prepara_win(tmp_path)
    w2 = Profilo(os=WINDOWS, home=tmp_path / "nuovo", nome_computer="PC-NUOVO")
    (tmp_path / "usb").mkdir()
    pkg = motore.esporta(w, motore.scansiona(w), tmp_path / "usb", Contesto())
    motore.importa(w2, Pacchetto.apri(pkg.cartella), scelte_tutte(pkg), Contesto())
    assert (w2.home / "AppData/Roaming/Microsoft/Templates/Normal.dotm").read_text() == "DOTM"
    assert (w2.home / "AppData/Roaming/Microsoft/Signatures/Ufficio.htm").is_file()


def test_anteprima_importazione(tmp_path):
    w = prepara_win(tmp_path)
    l = crea_home_linux(tmp_path)
    scrivi(l.home / "Scrivania/Preventivo.docx", "ALTRO CONTENUTO")
    (tmp_path / "usb").mkdir()
    pkg = Pacchetto.apri(motore.esporta(w, motore.scansiona(w), tmp_path / "usb", Contesto()).cartella)
    sezioni, proposte = motore.anteprima_importazione(l, pkg, scelte_tutte(pkg))
    testo = "\n".join(r for _, righe in sezioni for r in righe)
    assert "Scrivania" in testo and str(l.home / "Scrivania") in testo
    assert "1 con lo stesso nome ma diversi" in testo
    assert "nuovo profilo predefinito in" in testo and (".mozilla/firefox" in testo or ".mozilla\\firefox" in testo)
    assert ".config/Code/User" in testo and "2 estensioni" in testo
    assert {p["id"] for p in proposte} >= {"chrome", "vlc", "office"}
    # l'anteprima non ha scritto niente
    assert not (l.home / "Scrivania/Preventivo (migrato).docx").exists()
    exp = motore.anteprima_esportazione(w, {"cartelle": motore.scansiona(w)["cartelle"]}, tmp_path, True)
    assert any("CIFRATO" in r for r in exp[0][1])


def test_installazione_durante_import(tmp_path, monkeypatch):
    w = prepara_win(tmp_path)
    l = crea_home_linux(tmp_path)
    l.reale = True                                   # simula un PC reale per il solo modulo app
    installati = []
    monkeypatch.setattr(mod_app, "gestore_disponibile", lambda os_: (True, "flatpak"))
    monkeypatch.setattr(mod_app, "prepara_gestore", lambda os_: None)
    monkeypatch.setattr(mod_app, "installa", lambda p, os_: (installati.append(p["id"]) or p["id"] != "zoom",
                                                            "error: rete non disponibile"))
    (tmp_path / "usb").mkdir()
    app = motore.scansiona(w)["app"]
    pkg = Pacchetto.apri(motore.esporta(w, {"app": app}, tmp_path / "usb", Contesto()).cartella)
    ctx = Contesto()
    motore.importa(l, pkg, {"app": {e.id for e in app}}, ctx, {"installa": {"chrome", "zoom", "vlc"}},
                   salva_report=False)
    assert installati == ["chrome", "zoom"]          # VLC già presente: non reinstallato
    assert any(e.livello == "ok" and "Google Chrome" in e.testo for e in ctx.esiti)
    assert any(e.livello == "errore" and "rete non disponibile" in e.dettagli[0] for e in ctx.esiti)
    assert next(p for p in ctx.programmi if p["id"] == "chrome")["installato"] is True


def test_winget_windows_verso_windows(tmp_path, monkeypatch):
    w = crea_home_windows(tmp_path)
    monkeypatch.setattr(mod_app, "winget_export",
                        lambda p: ["Google.Chrome", "Mozilla.Firefox", "Ditta.Gestionale", "Altro.Programma"])
    els = motore.scansiona(w)["app"]
    per_nome = {e.nome: e for e in els}
    assert per_nome["Google Chrome"].dettagli["winget"] == ["Google.Chrome"]
    # il gestionale non è nel catalogo ma winget lo riconosce dal nome → preselezionato
    gest = per_nome["Gestionale Contabilità XYZ"]
    assert gest.dettagli["winget"] == ["Ditta.Gestionale"] and gest.predefinito
    assert "Altro.Programma (winget)" in per_nome
    prop = mod_app.ModuloApp().proposte(Profilo(os=WINDOWS, home=tmp_path / "n"),
                                        {"elementi": [e.to_dict() for e in els]}, {e.id for e in els})
    ids = {p["id"] for p in prop}
    assert "winget:Ditta.Gestionale" in ids and "winget:Google.Chrome" not in ids


def test_scelta_dei_singoli_programmi(tmp_path):
    w = crea_home_windows(tmp_path)
    l = crea_home_linux(tmp_path)
    app = motore.scansiona(w)["app"]
    nomi = [e.nome for e in app]
    assert "Microsoft Edge WebView2 Runtime" not in nomi             # componenti di sistema esclusi
    assert nomi.index("Zoom Workplace") < nomi.index("Gestionale Contabilità XYZ")   # noti prima
    pre = {e.nome for e in app if e.predefinito}
    assert "Google Chrome" in pre and "Gestionale Contabilità XYZ" not in pre
    scelti = [e for e in app if e.nome in ("Google Chrome", "VLC media player")]   # l'operatore ne sceglie 2
    (tmp_path / "usb").mkdir()
    pkg = Pacchetto.apri(motore.esporta(w, {"app": scelti}, tmp_path / "usb", Contesto()).cartella)
    sezioni, proposte = motore.anteprima_importazione(l, pkg, scelte_tutte(pkg))
    assert {p["id"] for p in proposte} == {"chrome", "vlc"}
