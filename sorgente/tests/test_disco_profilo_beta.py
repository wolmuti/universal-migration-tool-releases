"""Disco esterno, profilo Windows completo, servizi wolmuti.com (server finto)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from umt import motore, offline, wolmuti, __version__
from umt.sistema import Profilo, WINDOWS, MAC, LINUX
from umt.pacchetto import Pacchetto
from umt.moduli import app as mod_app
from umt.moduli.base import Contesto
from test_migrazione import scrivi, crea_home_linux, APP_FINTE


@pytest.fixture(autouse=True)
def finti(monkeypatch):
    monkeypatch.setattr(mod_app, "winget_export", lambda p: [])


def disco_windows(tmp_path) -> Path:
    r = tmp_path / "E"
    (r / "Windows" / "System32" / "config").mkdir(parents=True)
    for u in ("mario", "anna"):
        scrivi(r / "Users" / u / "NTUSER.DAT", "HIVE")
        scrivi(r / "Users" / u / "Desktop" / f"note di {u}.txt", u)
        scrivi(r / "Users" / u / "Documents" / "lavoro.docx", "DOCX")
        scrivi(r / "Users" / u / "AppData" / "Roaming" / "Programma" / "config.ini", "[x]")
        scrivi(r / "Users" / u / "AppData" / "Local" / "Temp" / "spazzatura.tmp", "X" * 5000)
    (r / "Users" / "Public" / "Desktop").mkdir(parents=True)
    (r / "Users" / "Default").mkdir()
    return r


def test_riconosce_dischi(tmp_path):
    w = disco_windows(tmp_path)
    os_, utenti = offline.utenti_su_disco(w)
    assert os_ == WINDOWS and [u.nome for u in utenti] == ["anna", "mario"]
    assert offline.utenti_su_disco(w / "Users" / "mario")[1][0].nome == "mario"   # cartella dell'utente
    m = tmp_path / "Mac"
    (m / "System/Library/CoreServices").mkdir(parents=True)
    (m / "Users/luca/Desktop").mkdir(parents=True); (m / "Users/Shared").mkdir()
    (m / "Applications/Safari.app").mkdir(parents=True)
    assert offline.utenti_su_disco(m)[0] == MAC and [u.nome for u in offline.utenti_su_disco(m)[1]] == ["luca"]
    assert offline.programmi_mac(m, m / "Users/luca") == ["Safari"]
    l = tmp_path / "Lin"
    scrivi(l / "etc/os-release", "NAME=Ubuntu")
    (l / "home/anna/.config").mkdir(parents=True)
    scrivi(l / "usr/share/applications/vlc.desktop", "[Desktop Entry]\nName=VLC media player\n")
    assert offline.utenti_su_disco(l)[0] == LINUX
    assert offline.programmi_linux(l, l / "home/anna") == ["VLC media player"]
    assert offline.riconosci_disco(tmp_path / "vuoto") is None


def test_da_disco_windows_verso_linux(tmp_path, monkeypatch):
    w = disco_windows(tmp_path)
    monkeypatch.setattr(offline, "programmi_windows", lambda r, h: ["Google Chrome", "VLC media player"])
    monkeypatch.setattr(offline, "sid_profilo", lambda h: "S-1-5-21-1-2-3-1001")
    prof = Profilo.da_disco(w / "Users" / "mario", WINDOWS, w)
    assert prof.offline and not prof.reale
    ris = motore.scansiona(prof)
    assert {e.nome for e in ris["app"]} == {"Google Chrome", "VLC media player"}
    assert ris["profilo"][0].dettagli["sid"] == "S-1-5-21-1-2-3-1001"
    ris.pop("profilo")
    (tmp_path / "usb").mkdir()
    pkg = motore.esporta(prof, ris, tmp_path / "usb", Contesto())
    assert pkg.manifest["origine"]["offline"] is True
    l = crea_home_linux(tmp_path)
    p = Pacchetto.apri(pkg.cartella)
    motore.importa(l, p, {m: {e.id for e in els} for m, els in motore.contenuto(p).items()}, Contesto())
    assert (l.home / "Scrivania" / "note di mario.txt").read_text() == "mario"
    assert (l.home / "Documenti" / "lavoro.docx").is_file()


def test_profilo_completo_windows(tmp_path, monkeypatch):
    w = disco_windows(tmp_path)
    monkeypatch.setattr(offline, "sid_profilo", lambda h: "S-1-5-21-9-9-9-1001")
    monkeypatch.setattr(offline, "programmi_windows", lambda r, h: [])
    prof = Profilo.da_disco(w / "Users" / "mario", WINDOWS, w)
    el = motore.scansiona(prof)["profilo"][0]
    assert not el.predefinito and el.dettagli["cartella"] == "mario"
    (tmp_path / "usb").mkdir()
    pkg = motore.esporta(prof, {"profilo": [el]}, tmp_path / "usb", Contesto(), password="Password-lunga!")
    # importazione su un altro Windows (simulato): C:\Users esiste già con un altro «mario»
    nuovo = Profilo(os=WINDOWS, home=tmp_path / "C" / "Users" / "tecnico", nome_computer="PC-NUOVO")
    nuovo.home.mkdir(parents=True)
    (nuovo.home.parent / "mario").mkdir()
    p = Pacchetto.apri(pkg.cartella)
    p.sblocca("Password-lunga!")
    sez, _prop = motore.anteprima_importazione(nuovo, p, {"profilo": {"profilo"}})
    assert any("mario.migrato" in r for _t, righe in sez for r in righe)
    ctx = Contesto()
    motore.importa(nuovo, p, {"profilo": {"profilo"}}, ctx, salva_report=False)
    dest = nuovo.home.parent / "mario.migrato"
    assert (dest / "NTUSER.DAT").read_text() == "HIVE"
    assert (dest / "AppData" / "Roaming" / "Programma" / "config.ini").is_file()
    assert not (dest / "AppData" / "Local" / "Temp").exists()                 # cache esclusa
    assert ctx.profili_da_associare == [{"sid": "S-1-5-21-9-9-9-1001", "percorso": str(dest),
                                          "account": "mario"}]
    # su Linux/Mac il profilo Windows non si importa
    l = crea_home_linux(tmp_path)
    ctx2 = Contesto()
    motore.importa(l, p, {"profilo": {"profilo"}}, ctx2, salva_report=False)
    assert any("non importato" in e.testo for e in ctx2.esiti) and not ctx2.profili_da_associare


def test_piano_profilo_copiato_senza_sid():
    from umt.windows import dominio as D
    from test_dominio import PSFinto
    st = D.StatoPC(nome="PC", admin=True)
    r = D.Richiesta(D.LOCALE, profilo=D.ProfiloWin("", r"C:\Users\mario.migrato"), account_dest="mario",
                    password_locale="Nuova-Pass1", punto_ripristino=False)
    assert D.valida(r, st) == []
    ps = PSFinto()
    passi = D.pianifica(r, st, ps)
    assert D.esegui(passi)
    tutto = "\n".join(ps.script)
    assert "New-LocalUser" in tutto and "S-1-0-0" in tutto and "Remove-Computer" not in tutto


# ---------------------------------------------------------------------------
# servizi wolmuti.com con un server finto
# ---------------------------------------------------------------------------
class Finto(BaseHTTPRequestHandler):
    ricevuti = []

    def _rispondi(self, dati):
        b = json.dumps(dati).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Finto.ricevuti.append(("POST", self.path, corpo))
        self._rispondi({"ok": True, "id": 42})

    def do_DELETE(self):
        Finto.ricevuti.append(("DELETE", self.path, None)); self._rispondi({"ok": True})

    def do_GET(self):
        Finto.ricevuti.append(("GET", self.path, None)); self._rispondi({"versione": "9.0.0", "pagina": "x"})

    def log_message(self, *a):
        pass


@pytest.fixture
def server(tmp_path, monkeypatch):
    Finto.ricevuti = []
    srv = HTTPServer(("127.0.0.1", 0), Finto)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    wolmuti.config.cache_clear()
    monkeypatch.setattr(wolmuti, "config", lambda: {"app": "universal-migration-tool",
                                                     "api": f"http://127.0.0.1:{srv.server_port}/wp-json/wolmuti/v1",
                                                     "email": "support@wolmuti.com"})
    from umt import i18n
    monkeypatch.setattr(i18n, "cartella_impostazioni", lambda: tmp_path / "imp")
    yield Finto.ricevuti
    srv.shutdown()


def test_installazione_e_statistiche(server):
    assert not wolmuti.condizioni_accettate()
    wolmuti.accetta_condizioni(statistiche_uso=False)
    assert wolmuti.condizioni_accettate()
    wolmuti.all_avvio(attendi=True)
    assert [r[1] for r in server] == ["/wp-json/wolmuti/v1/installazione"]
    inst = server[0][2]
    assert inst["evento"] == "installazione" and inst["versione"] == __version__
    assert inst["os"] in ("windows", "macos", "linux") and "id" not in inst      # anonimo
    wolmuti.all_avvio(attendi=True)
    assert len(server) == 1                                                       # una volta per versione
    wolmuti.imposta_statistiche_uso(True)
    wolmuti.all_avvio(attendi=True)
    ping = server[-1]
    assert ping[1].endswith("/ping") and len(ping[2]["id"]) == 36
    wolmuti.all_avvio(attendi=True)
    assert sum(1 for r in server if r[1].endswith("/ping")) == 1                  # una volta al giorno
    for t in [wolmuti.imposta_statistiche_uso(False)] or []:
        pass
    import time; time.sleep(0.5)
    assert server[-1][0] == "DELETE" and ping[2]["id"] in server[-1][1]
    assert wolmuti.imp("id_uso") is None


def test_versione_e_segnalazione(server):
    assert wolmuti.nuova_versione()["versione"] == "9.0.0"
    assert wolmuti._num("0.5.0-beta.2") > wolmuti._num("0.5.0-beta.1")
    assert wolmuti._num("0.5.0") > wolmuti._num("0.5.0-beta.9") > wolmuti._num("0.4.0")
    n = wolmuti.invia_segnalazione("problema", "Si ferma alla copia dei preferiti", "Mario", "m@example.com",
                                   includi_log=True)
    assert n == 42
    fb = server[-1][2]
    assert fb["tipo"] == "problema" and fb["app"] == "universal-migration-tool"
    assert "BETA" not in fb["messaggio"] and "registro (log)" in fb["testo"] and fb["email"] == "m@example.com"
    with pytest.raises(ValueError):
        wolmuti.invia_segnalazione("problema", "ok")
    assert wolmuti.mailto_segnalazione("idea", "Aggiungere le stampanti").startswith("mailto:support@wolmuti.com?")


def test_condizioni_in_due_lingue():
    it, en = wolmuti.testo_condizioni("it"), wolmuti.testo_condizioni("en")
    assert "1341" in it and "NON sono ancora firmati" in it and "versione definitiva" in it
    assert "NOT yet digitally signed" in en and "LIMITATION OF LIABILITY" in en
