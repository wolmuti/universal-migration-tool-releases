import os
"""Test end-to-end con home simulate di Windows, macOS e Linux."""
import json
import plistlib
import configparser
from pathlib import Path

import pytest

from umt import motore
from umt.sistema import Profilo, WINDOWS, MAC, LINUX
from umt.pacchetto import Pacchetto
from umt.moduli import app as mod_app
from umt.moduli.base import Contesto, ErroreSpazio, Annullato
from umt.compat import nome_sicuro

APP_FINTE = {
    WINDOWS: ["Google Chrome", "Mozilla Firefox (x64 it)", "Microsoft Office Professional Plus 2019",
              "7-Zip 23.01", "VLC media player", "Notepad++ (64-bit x64)", "Microsoft Edge WebView2 Runtime",
              "Gestionale Contabilità XYZ", "Zoom Workplace", "WhatsApp"],
    MAC: ["Safari", "Google Chrome", "Keka", "Spotify"],
    LINUX: ["Firefox", "LibreOffice Writer", "VLC media player"],
}


@pytest.fixture(autouse=True)
def app_finte(monkeypatch):
    monkeypatch.setattr(mod_app, "inventario", lambda p: APP_FINTE[p.os])


def scrivi(p: Path, contenuto="x", binario=False):
    p.parent.mkdir(parents=True, exist_ok=True)
    if binario:
        p.write_bytes(contenuto)
    else:
        p.write_text(contenuto, encoding="utf-8")
    return p


def chromium_bookmarks():
    return {"roots": {
        "bookmark_bar": {"type": "folder", "name": "Bookmarks bar", "children": [
            {"type": "url", "name": "Banca", "url": "https://banca.example"},
            {"type": "folder", "name": "Lavoro", "children": [
                {"type": "url", "name": "Gestionale <test>", "url": "https://gest.example/?a=1&b=2"}]}]},
        "other": {"type": "folder", "name": "Other", "children": [
            {"type": "url", "name": "Meteo", "url": "https://meteo.example"}]},
        "synced": {"type": "folder", "name": "Mobile", "children": []}}}


def profilo_mozilla(radice: Path, rel: str, extra_prefs=""):
    prof = radice / rel
    scrivi(prof / "places.sqlite", "PLACES")
    scrivi(prof / "logins.json", '{"logins":[]}')
    scrivi(prof / "key4.db", "KEY")
    scrivi(prof / "cache2" / "entries" / "abc", "CACHE" * 1000)
    scrivi(prof / "parent.lock", "")
    scrivi(prof / "compatibility.ini", "[Compatibility]")
    scrivi(prof / "prefs.js", 'user_pref("browser.download.dir", "C:\\\\Users\\\\mario\\\\Downloads");\n'
           'user_pref("browser.startup.homepage", "https://pcgroup.example");\n' + extra_prefs)
    scrivi(radice / "profiles.ini", f"[Profile0]\nName=default-release\nIsRelative=1\nPath={rel}\n"
           "Default=1\n\n[General]\nStartWithLastProfile=1\nVersion=2\n")


@pytest.fixture
def home_windows(tmp_path):
    return crea_home_windows(tmp_path)


def crea_home_windows(tmp_path):
    h = tmp_path / "C_Users_mario"
    scrivi(h / "Desktop" / "Preventivo.docx", "DOCX")
    scrivi(h / "Desktop" / "Gmail.url", "[InternetShortcut]\r\nURL=https://mail.google.com/\r\n")
    scrivi(h / "Desktop" / "Word.lnk", "LNK")
    scrivi(h / "Desktop" / "desktop.ini", "junk")
    scrivi(h / "Documents" / "Fatture" / "2025" / "fattura 001.pdf", "PDF" * 100)
    scrivi(h / "Documents" / "~$bozza.docx", "lock")
    scrivi(h / "Documents" / "Outlook Files" / "Archivio 2024.pst", "PST" * 50)
    scrivi(h / "Pictures" / "Thumbs.db", "junk")
    scrivi(h / "Pictures" / "Natale" / "IMG_0001.JPG", b"\xff\xd8JPEG", binario=True)
    scrivi(h / "Downloads" / "setup.exe", "EXE")
    loc = h / "AppData" / "Local"
    scrivi(loc / "Google/Chrome/User Data/Default/Bookmarks", json.dumps(chromium_bookmarks()))
    scrivi(loc / "Google/Chrome/User Data/Local State",
           json.dumps({"profile": {"info_cache": {"Default": {"name": "Mario"}}}}))
    scrivi(loc / "Microsoft/Windows/Fonts/Logo Aziendale.ttf", "TTF")
    roam = h / "AppData" / "Roaming"
    profilo_mozilla(roam / "Mozilla/Firefox", "Profiles/abcd1234.default-release")
    profilo_mozilla(roam / "Thunderbird", "Profiles/tb000001.default",
                    'user_pref("mail.server.server1.directory", "C:\\\\Users\\\\mario\\\\AppData\\\\Roaming\\\\Thunderbird\\\\Profiles\\\\tb000001.default\\\\ImapMail\\\\imap.example");\n'
                    'user_pref("mail.server.server1.directory-rel", "[ProfD]ImapMail/imap.example");\n')
    scrivi(roam / "Thunderbird/Profiles/tb000001.default/ImapMail/imap.example/INBOX", "From x\n")
    scrivi(roam / "Microsoft/Windows/Themes/TranscodedWallpaper", b"\xff\xd8WALL", binario=True)
    return Profilo(os=WINDOWS, home=h, nome_computer="PC-UFFICIO", utente="mario")


@pytest.fixture
def home_linux(tmp_path):
    return crea_home_linux(tmp_path)


def crea_home_linux(tmp_path):
    h = tmp_path / "home_anna"
    scrivi(h / ".config" / "user-dirs.dirs",
           'XDG_DESKTOP_DIR="$HOME/Scrivania"\nXDG_DOCUMENTS_DIR="$HOME/Documenti"\n'
           'XDG_DOWNLOAD_DIR="$HOME/Scaricati"\nXDG_PICTURES_DIR="$HOME/Immagini"\n'
           'XDG_MUSIC_DIR="$HOME/Musica"\nXDG_VIDEOS_DIR="$HOME/Video"\n')
    for d in ["Scrivania", "Documenti", "Scaricati", "Immagini", "Musica", "Video"]:
        (h / d).mkdir(parents=True, exist_ok=True)
    ff = h / ".mozilla" / "firefox"
    scrivi(ff / "profiles.ini", "[Install4F96D1932A9F858E]\nDefault=vuoto.default-release\nLocked=1\n\n"
           "[Profile0]\nName=default-release\nIsRelative=1\nPath=vuoto.default-release\n\n"
           "[General]\nStartWithLastProfile=1\nVersion=2\n")
    scrivi(ff / "installs.ini", "[4F96D1932A9F858E]\nDefault=vuoto.default-release\nLocked=1\n")
    (ff / "vuoto.default-release").mkdir()
    return Profilo(os=LINUX, home=h, nome_computer="nuovo-portatile", utente="anna")


def esporta_tutto(prof, dest, solo_predefiniti=False):
    ris = motore.scansiona(prof)
    scelte = {m: [e for e in els if e.predefinito or not solo_predefiniti] for m, els in ris.items()}
    dest.mkdir(exist_ok=True)
    return motore.esporta(prof, scelte, dest, Contesto()), ris


def importa_tutto(prof, pkg, opzioni=None):
    pkg = Pacchetto.apri(pkg.cartella)
    scelte = {m: {e.id for e in els} for m, els in motore.contenuto(pkg).items()}
    ctx = Contesto()
    rep = motore.importa(prof, pkg, scelte, ctx, opzioni or {})
    return ctx, rep


# ---------------------------------------------------------------------------
def test_scansione_windows(home_windows):
    ris = motore.scansiona(home_windows)
    nomi = {m: [e.nome for e in els] for m, els in ris.items()}
    assert {e.id for e in ris["cartelle"]} == {"desktop", "documenti", "download", "immagini"}
    assert not next(e for e in ris["cartelle"] if e.id == "download").predefinito
    assert any("Google Chrome (Mario) – 3 preferiti" == n for n in nomi["browser"])
    assert any("Firefox" in n for n in nomi["browser"])
    assert any("Thunderbird" in n for n in nomi["email"])
    assert any("PST" in n for n in nomi["email"])
    assert {e.id for e in ris["aspetto"]} == {"sfondo", "font"}
    # cache e lock di Firefox non contano
    ff = next(e for e in ris["browser"] if "Firefox" in e.nome)
    assert ff.dimensione < 1000


def test_windows_verso_linux(home_windows, home_linux, tmp_path):
    pkg, _ = esporta_tutto(home_windows, tmp_path / "usb")
    assert pkg.manifest["completo"]
    assert (pkg.cartella / "LEGGIMI.txt").is_file()
    ctx, rep = importa_tutto(home_linux, pkg)
    h = home_linux.home

    # cartelle localizzate di Linux in italiano
    assert (h / "Scrivania" / "Preventivo.docx").read_text() == "DOCX"
    assert (h / "Documenti" / "Fatture" / "2025" / "fattura 001.pdf").is_file()
    assert (h / "Immagini" / "Natale" / "IMG_0001.JPG").is_file()
    assert (h / "Scaricati" / "setup.exe").is_file()
    # spazzatura e collegamenti
    assert not (h / "Scrivania" / "desktop.ini").exists()
    assert not (h / "Scrivania" / "Word.lnk").exists()
    assert not (h / "Documenti" / "~$bozza.docx").exists()
    collegamento = (h / "Scrivania" / "Gmail.desktop").read_text()
    assert "Type=Link" in collegamento and "URL=https://mail.google.com/" in collegamento

    # preferiti Chrome in HTML standard
    html = (h / "Documenti" / "Preferiti dal vecchio PC" / "Google Chrome - Mario.html").read_text()
    assert "NETSCAPE-Bookmark-file-1" in html and "https://banca.example" in html
    assert "Gestionale &lt;test&gt;" in html and "a=1&amp;b=2" in html
    assert 'PERSONAL_TOOLBAR_FOLDER="true"' in html

    # Firefox installato come profilo predefinito
    ff = h / ".mozilla" / "firefox"
    ini = configparser.ConfigParser(); ini.optionxform = str
    ini.read(ff / "profiles.ini")
    nuovo = [s for s in ini.sections() if ini[s].get("Name", "").startswith("Migrato da PC-UFFICIO")]
    assert len(nuovo) == 1
    rel = ini[nuovo[0]]["Path"]
    assert ini["Install4F96D1932A9F858E"]["Default"] == rel
    inst = configparser.ConfigParser(); inst.optionxform = str
    inst.read(ff / "installs.ini")
    assert inst["4F96D1932A9F858E"]["Default"] == rel
    prof = ff / rel
    assert (prof / "logins.json").is_file() and (prof / "key4.db").is_file()
    assert not (prof / "cache2").exists() and not (prof / "parent.lock").exists()
    assert not (prof / "compatibility.ini").exists()
    prefs = (prof / "prefs.js").read_text()
    assert "browser.download.dir" not in prefs and "homepage" in prefs
    assert (ff / "profiles.ini.bak-umt").is_file()

    # Thunderbird: percorsi assoluti Windows rimossi, relativi tenuti
    tb = h / ".thunderbird"
    tbprof = next(p for p in tb.iterdir() if p.name.endswith(".migrato"))
    tprefs = (tbprof / "prefs.js").read_text()
    assert "server1.directory\"" not in tprefs and "server1.directory-rel" in tprefs
    assert (tbprof / "ImapMail" / "imap.example" / "INBOX").is_file()

    # PST, font, sfondo
    assert (h / "Documenti" / "Posta Outlook dal vecchio PC" / "Archivio 2024.pst").is_file()
    assert (h / ".local" / "share" / "fonts" / "Logo Aziendale.ttf").is_file()
    assert list((h / "Immagini").glob("Sfondo dal vecchio PC*"))

    # programmi: alternative Linux con flatpak
    prop = {p["id"]: p for p in ctx.programmi}
    assert prop["office"]["consigliato"] == "LibreOffice"
    assert prop["office"]["installato"] is True            # LibreOffice già presente
    assert prop["vlc"]["installato"] is True
    assert prop["chrome"]["dest"]["flatpak"] == "com.google.Chrome"
    assert prop["notepadpp"]["consigliato"] == "Kate"
    assert "edge" not in prop                                # WebView2 ignorato
    assert mod_app.comando(prop["chrome"], LINUX)[:3] == ["flatpak", "install", "-y"]

    # report
    assert rep.is_file() and rep.parent == h / "Scrivania"
    testo = rep.read_text()
    assert "Cosa fare adesso" in testo and "com.google.Chrome" in testo
    assert "Gestionale Contabilità XYZ" in testo            # senza equivalente: da verificare


def test_reimportazione_non_duplica(home_windows, home_linux, tmp_path):
    pkg, _ = esporta_tutto(home_windows, tmp_path / "usb")
    importa_tutto(home_linux, pkg)
    ctx, _ = importa_tutto(home_linux, pkg)
    assert not list((home_linux.home / "Scrivania").glob("Preventivo (migrato)*"))
    assert any("già presenti" in e.testo for e in ctx.esiti)


def test_conflitto_file_diverso(home_windows, home_linux, tmp_path):
    scrivi(home_linux.home / "Scrivania" / "Preventivo.docx", "VERSIONE NUOVA")
    pkg, _ = esporta_tutto(home_windows, tmp_path / "usb")
    importa_tutto(home_linux, pkg)
    assert (home_linux.home / "Scrivania" / "Preventivo.docx").read_text() == "VERSIONE NUOVA"
    assert (home_linux.home / "Scrivania" / "Preventivo (migrato).docx").read_text() == "DOCX"


def test_sottocartella(home_windows, home_linux, tmp_path):
    pkg, _ = esporta_tutto(home_windows, tmp_path / "usb")
    importa_tutto(home_linux, pkg, {"sottocartella": "Dal vecchio PC"})
    assert (home_linux.home / "Documenti" / "Dal vecchio PC" / "Fatture").is_dir()


@pytest.mark.skipif(os.name == "nt", reason="i nomi Linux con : e ? non si possono creare su Windows")
def test_linux_verso_windows_nomi(tmp_path):
    src = Profilo(os=LINUX, home=tmp_path / "lin", nome_computer="linuxbox")
    d = src.home / "Documents"
    scrivi(d / "Foto.jpg", "A")
    scrivi(d / "foto.jpg", "B")
    # su macOS/Windows il disco del test non distingue maiuscole: non si può simulare Linux
    fs_sensibile = len(list(d.iterdir())) == 2
    scrivi(d / "nota: importante?.txt", "C")
    scrivi(d / "CON.txt", "D")
    scrivi(d / "fine.", "E")
    scrivi(d / "Sito.desktop", "[Desktop Entry]\nType=Link\nName=Sito\nURL=https://sito.example\n")
    scrivi(d / "Gimp.desktop", "[Desktop Entry]\nType=Application\nExec=gimp\n")
    (d / "link").symlink_to(d / "Foto.jpg")
    pkg, _ = esporta_tutto(src, tmp_path / "usb")

    # nel pacchetto: nomi validi anche su exFAT/NTFS e senza collisioni di maiuscole
    nomi_pkg = [p.name for p in (pkg.dati / "cartelle" / "documenti").iterdir()]
    assert len({n.lower() for n in nomi_pkg}) == len(nomi_pkg)
    assert all(nome_sicuro(n, WINDOWS) == n for n in nomi_pkg)
    assert "link" not in nomi_pkg

    dst = Profilo(os=WINDOWS, home=tmp_path / "win", nome_computer="PC-NUOVO")
    ctx, _ = importa_tutto(dst, pkg)
    out = dst.home / "Documents"
    nomi = sorted(p.name for p in out.iterdir())
    if fs_sensibile:
        assert "Foto.jpg" in nomi and "foto (2).jpg" in nomi
        assert sorted([(out / "Foto.jpg").read_text(), (out / "foto (2).jpg").read_text()]) == ["A", "B"]
    assert "nota_ importante_.txt" in nomi
    assert "_CON.txt" in nomi and "fine" in nomi
    assert (out / "Sito.url").read_text().startswith("[InternetShortcut]")
    assert "Gimp.desktop" not in nomi
    assert any("nomi adattati" in e.testo for e in ctx.esiti)


def test_mac_verso_linux(tmp_path, home_linux):
    src = Profilo(os=MAC, home=tmp_path / "mac", nome_computer="MacBook-di-Luca")
    scrivi(src.home / "Movies" / "film.mov", "MOV")
    with open(scrivi(src.home / "Desktop" / "x.webloc", "").parent / "Apple.webloc", "wb") as f:
        plistlib.dump({"URL": "https://apple.example"}, f)
    (src.home / "Desktop" / "x.webloc").unlink()
    scrivi(src.home / "Desktop" / ".DS_Store", "junk")
    scrivi(src.home / "Desktop" / "._Apple.webloc", "junk")
    sf = src.home / "Library" / "Safari" / "Bookmarks.plist"
    sf.parent.mkdir(parents=True)
    with open(sf, "wb") as f:
        plistlib.dump({"WebBookmarkType": "WebBookmarkTypeList", "Children": [
            {"WebBookmarkType": "WebBookmarkTypeList", "Title": "BookmarksBar", "Children": [
                {"WebBookmarkType": "WebBookmarkTypeLeaf", "URLString": "https://comune.example",
                 "URIDictionary": {"title": "Comune"}}]},
            {"WebBookmarkType": "WebBookmarkTypeList", "Title": "com.apple.ReadingList", "Children": []}]},
            f, fmt=plistlib.FMT_BINARY)
    pkg, ris = esporta_tutto(src, tmp_path / "usb")
    assert any(e.nome == "Safari – 1 preferiti" for e in ris["browser"])
    ctx, _ = importa_tutto(home_linux, pkg)
    h = home_linux.home
    assert (h / "Video" / "film.mov").is_file()
    assert "URL=https://apple.example" in (h / "Scrivania" / "Apple.desktop").read_text()
    assert not (h / "Scrivania" / ".DS_Store").exists()
    assert "https://comune.example" in (h / "Documenti" / "Preferiti dal vecchio PC" / "Safari.html").read_text()
    prop = {p["id"]: p for p in ctx.programmi}
    assert prop["archivi"]["consigliato"] == "PeaZip"


def test_linux_verso_mac_xdg(tmp_path, home_linux):
    scrivi(home_linux.home / "Scrivania" / "promemoria.txt", "ciao")
    scrivi(home_linux.home / "Video" / "clip.mp4", "MP4")
    pkg, _ = esporta_tutto(home_linux, tmp_path / "usb")
    dst = Profilo(os=MAC, home=tmp_path / "mac2", nome_computer="iMac")
    importa_tutto(dst, pkg)
    assert (dst.home / "Desktop" / "promemoria.txt").read_text() == "ciao"
    assert (dst.home / "Movies" / "clip.mp4").is_file()


def test_spazio_insufficiente(home_windows, tmp_path, monkeypatch):
    monkeypatch.setattr(motore, "spazio_libero", lambda p: 10)
    with pytest.raises(ErroreSpazio):
        esporta_tutto(home_windows, tmp_path / "usb")


def test_annullamento(home_windows, tmp_path):
    ris = motore.scansiona(home_windows)
    ctx = Contesto()
    ctx.annulla_evento.set()
    (tmp_path / "usb").mkdir()
    with pytest.raises(Annullato):
        motore.esporta(home_windows, ris, tmp_path / "usb", ctx)


def test_pacchetto_non_valido(tmp_path):
    from umt.pacchetto import ErrorePacchetto
    with pytest.raises(ErrorePacchetto):
        Pacchetto.apri(tmp_path)


def test_onedrive_windows(tmp_path):
    h = tmp_path / "u"
    scrivi(h / "OneDrive" / "Desktop" / "a.txt")
    p = Profilo(os=WINDOWS, home=h)
    el = next(e for e in motore.scansiona(p)["cartelle"] if e.id == "desktop")
    assert "OneDrive" in el.dettagli["percorso"] and "OneDrive" in el.nota


def test_catalogo_valido():
    for v in mod_app.catalogo():
        assert v["riconosci"] and v["categoria"]
        for os_ in (WINDOWS, MAC, LINUX):
            assert v.get(os_, {}).get("nome"), f"{v['id']} senza nome per {os_}"


# ---------------------------------------------------------------------------
# Cifratura
# ---------------------------------------------------------------------------
def test_cifratura_blocchi():
    import io, os as _os
    from umt.cifratura import Cifratore, FileDanneggiato, BLOCCO, dimensione_chiaro
    c = Cifratore.nuovo("password-lunga", n=2 ** 10)
    for n in (0, 1, BLOCCO - 1, BLOCCO, BLOCCO + 1, 3 * BLOCCO + 5):
        dati = _os.urandom(n)
        enc = c.cifra_bytes(dati)
        assert c.decifra_bytes(enc) == dati
        assert dimensione_chiaro(len(enc)) == n
    enc = c.cifra_bytes(b"x" * (2 * BLOCCO + 10))
    with pytest.raises(FileDanneggiato):                 # troncato
        c.decifra_bytes(enc[:BLOCCO + 16 + 12])
    manomesso = bytearray(enc); manomesso[100] ^= 1
    with pytest.raises(FileDanneggiato):
        c.decifra_bytes(bytes(manomesso))


def test_password_corta():
    from umt.cifratura import Cifratore
    with pytest.raises(ValueError):
        Cifratore.nuovo("corta")


def test_pacchetto_cifrato(home_windows, home_linux, tmp_path, monkeypatch):
    from umt import cifratura
    from umt.cifratura import PasswordErrata
    from umt.pacchetto import ErrorePacchetto
    monkeypatch.setattr(cifratura.Cifratore, "nuovo.__defaults__", None, raising=False)
    orig = cifratura.Cifratore.nuovo.__func__
    monkeypatch.setattr(cifratura.Cifratore, "nuovo", classmethod(lambda cls, pw, n=2 ** 10: orig(cls, pw, n)))
    ris = motore.scansiona(home_windows)
    (tmp_path / "usb").mkdir()
    pkg = motore.esporta(home_windows, ris, tmp_path / "usb", Contesto(), password="Segreta!2026")

    # sul disco non si legge nulla: né contenuti né nomi
    tutto = b"".join(p.read_bytes() for p in pkg.cartella.rglob("*") if p.is_file())
    for parola in (b"Preventivo", b"fattura", b"banca.example", b"DOCX", b"Mario", b"Natale"):
        assert parola not in tutto, parola
    assert not any("Preventivo" in str(p) or "Fatture" in str(p) for p in pkg.cartella.rglob("*"))
    assert "CIFRATO" in (pkg.cartella / "LEGGIMI.txt").read_text()

    p2 = Pacchetto.apri(pkg.cartella)
    assert p2.bloccato and p2.manifest["origine"]["computer"] == "PC-UFFICIO"
    assert "moduli" not in p2.manifest
    with pytest.raises(PasswordErrata):
        p2.sblocca("sbagliata!!")
    with pytest.raises(ErrorePacchetto):
        motore.importa(home_linux, p2, {}, Contesto())
    p2.sblocca("Segreta!2026")
    scelte = {m: {e.id for e in els} for m, els in motore.contenuto(p2).items()}
    ctx = Contesto()
    rep = motore.importa(home_linux, p2, scelte, ctx)
    h = home_linux.home
    assert (h / "Scrivania" / "Preventivo.docx").read_text() == "DOCX"
    assert (h / "Documenti" / "Fatture" / "2025" / "fattura 001.pdf").read_text() == "PDF" * 100
    assert "URL=https://mail.google.com/" in (h / "Scrivania" / "Gmail.desktop").read_text()
    assert (h / "Documenti" / "Posta Outlook dal vecchio PC" / "Archivio 2024.pst").is_file()
    assert (h / ".local/share/fonts/Logo Aziendale.ttf").read_text() == "TTF"
    assert "banca.example" in (h / "Documenti/Preferiti dal vecchio PC/Google Chrome - Mario.html").read_text()
    assert rep.is_file()
    # la cartella temporanea di decifratura è stata cancellata e il pacchetto è intatto
    assert not list(h.glob(".umt-decifra-*"))
    assert any((pkg.cartella / "dati").rglob("*"))
    # i file conservano la data di modifica originale
    src = home_windows.home / "Desktop" / "Preventivo.docx"
    assert abs((h / "Scrivania" / "Preventivo.docx").stat().st_mtime - src.stat().st_mtime) < 1
