"""Statistiche anonime: client Python + server PHP reale (se PHP è installato)."""
import http.cookiejar
import json
import shutil
import socket
import sqlite3
import subprocess
import time
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path

import pytest

from umt.statistiche import Statistiche, descrizione_sistema, lingua_e_paese

SERVER = Path(__file__).resolve().parent.parent.parent / "StatisticheSoftware" / "stats"
pytestmark = pytest.mark.skipif(not shutil.which("php") or not SERVER.is_dir(),
                                reason="PHP o cartella del server non disponibili")


@pytest.fixture
def server(tmp_path):
    web = tmp_path / "stats"
    shutil.copytree(SERVER, web)
    h = subprocess.run(["php", "-r", "echo password_hash('prova-123', PASSWORD_DEFAULT);"],
                       capture_output=True, text=True).stdout
    cfg = (web / "config.php").read_text().replace("const PASSWORD_HASH = '';", f"const PASSWORD_HASH = '{h}';")
    (web / "config.php").write_text(cfg)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); porta = s.getsockname()[1]
    p = subprocess.Popen(["php", "-S", f"127.0.0.1:{porta}", "-t", str(web)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", porta), 0.2).close(); break
        except OSError:
            time.sleep(0.1)
    yield f"http://127.0.0.1:{porta}", web / "dati" / "statistiche.sqlite"
    p.terminate(); p.wait()


def post(url, dati):
    req = urllib.request.Request(url, data=json.dumps(dati).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        return urllib.request.urlopen(req, timeout=5).status
    except urllib.error.HTTPError as e:
        return e.code


def test_client_e_server(server, tmp_path):
    base, db = server
    ping = base + "/ping.php"
    # senza consenso non parte nulla
    s = Statistiche("universal-migration-tool", "0.3.3", ping, tmp_path / "imp1")
    assert s.consenso is None and s.invia("avvio", attendi=True) is False
    assert not db.exists()
    s.imposta_consenso(True)
    assert s.invia("avvio", attendi=True)
    assert s.invia("avvio", attendi=True) is False            # al massimo una volta al giorno
    assert s.invia("esportazione", attendi=True)
    # altre installazioni simulate su altri sistemi/paesi
    for i, (os_, paese, osv) in enumerate([("windows", "IT", "Windows 11 (26100)"), ("mac", "DE", "macOS 15.1"),
                                           ("linux", "IT", "Ubuntu 24.04.1 LTS"), ("windows", "US", "Windows 10")]):
        d = Statistiche("universal-migration-tool", "0.3.2", ping, tmp_path / f"imp{i+2}")
        d.imposta_consenso(True)
        dati = d.dati("avvio") | {"os": os_, "paese": paese, "os_versione": osv}
        assert post(ping, dati) == 204
    con = sqlite3.connect(db)
    righe = con.execute("SELECT os, paese, versione, avvii FROM installazioni ORDER BY primo").fetchall()
    assert len(righe) == 5
    colonne = [c[1] for c in con.execute("PRAGMA table_info(installazioni)")]
    assert not any("ip" == c.lower() or "indirizzo" in c.lower() for c in colonne)    # nessun IP salvato
    eventi = dict(con.execute("SELECT evento, SUM(n) FROM eventi GROUP BY evento").fetchall())
    assert eventi == {"avvio": 5, "esportazione": 1}
    # revoca: identificativo cancellato, niente più invii
    s.imposta_consenso(False)
    assert "id" not in json.loads((tmp_path / "imp1" / "statistiche.json").read_text())
    assert s.invia("importazione", attendi=True) is False


def test_server_rifiuta_dati_non_validi(server):
    base, _db = server
    ping = base + "/ping.php"
    buono = {"app": "x-app", "id": "3f2504e0-4f89-41d3-9a0c-0305e82c3301", "evento": "avvio", "os": "linux"}
    assert post(ping, buono) == 204
    assert post(ping, buono | {"id": "non-un-uuid"}) == 400
    assert post(ping, buono | {"app": "<script>"}) == 400
    assert post(ping, buono | {"evento": "cancella_tutto"}) == 400
    try:
        urllib.request.urlopen(ping, timeout=5)
        assert False
    except urllib.error.HTTPError as e:
        assert e.code == 405                                   # GET non ammesso


def test_pannello_con_password(server, tmp_path):
    base, _db = server
    ping = base + "/ping.php"
    s = Statistiche("universal-migration-tool", "0.3.3", ping, tmp_path / "a")
    s.imposta_consenso(True)
    s.invia("avvio", attendi=True)
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    assert "Password" in op.open(base + "/statistiche.php").read().decode()
    op.open(base + "/statistiche.php", data=urllib.parse.urlencode({"password": "prova-123"}).encode())
    pagina = op.open(base + "/statistiche.php?giorni=30").read().decode()
    assert "installazioni totali" in pagina and "universal-migration-tool" in pagina
    # senza login niente dati
    anon = urllib.request.urlopen(base + "/statistiche.php").read().decode()
    assert "installazioni totali" not in anon


def test_descrizione_locale():
    d = descrizione_sistema()
    assert d["os"] in ("windows", "mac", "linux", "altro") and d["os_versione"]
    lingua, paese = lingua_e_paese()
    assert len(lingua) in (0, 2) and len(paese) in (0, 2)
