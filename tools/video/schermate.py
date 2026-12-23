"""Schermate del programma per i video: una migrazione vera, da un PC Windows a un portatile Linux, con dati di fantasia.
Per ogni schermata salva l'immagine e, in riquadri.json, la posizione di pulsanti e voci: la regia li usa per il
cursore, gli ingrandimenti e le evidenziazioni.

Uso: UMT_LINGUA=it|en python tools/video/schermate.py <cartella>
Le finestre sono quelle vere; di finto ci sono i file (home simulate dei test), le dimensioni e i percorsi mostrati.
"""
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_SCALE_FACTOR", "2")
os.environ.setdefault("UMT_LINGUA", "it")
R = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(R), str(R / "tests")]
from PySide6.QtCore import QPoint, QRect, QTimer, Qt                                                 # noqa: E402
from PySide6.QtGui import QColor, QPainter, QPixmap                                                  # noqa: E402
from PySide6.QtWidgets import (QApplication, QInputDialog, QLabel, QLineEdit, QListWidget, QMessageBox,  # noqa: E402
                               QPushButton, QTreeWidget)
import test_migrazione as T                                                                          # noqa: E402
from test_programmi_anteprima import prepara_win                                                     # noqa: E402
from umt import gui, i18n, motore                                                                          # noqa: E402
from umt.moduli import app as mod_app, base as B, impostazioni_app as imp                            # noqa: E402

EN = i18n.LINGUA == "en"


def D(it, en):
    """Dati di esempio nella lingua delle schermate."""
    return en if EN else it


L, A = 1088, 680                       # finestra: 1360×850 nel video, con le scritte più grandi del 25%
MB, GB = 1024 ** 2, 1024 ** 3
PASSWORD = "Password-2026"
DIMENSIONI = [("profilo completo", 52.4 * GB), ("full profile", 52.4 * GB), ("wallpaper", 3 * MB), ("signatures", 2 * MB), ("music", 3.2 * GB), ("sfondo", 3 * MB), ("firme", 2 * MB), ("desktop", 1.2 * GB), ("scrivania", 1.2 * GB), ("document", 4.6 * GB), ("immagin", 18.3 * GB), ("pictures", 18.3 * GB),
              ("download", 2.1 * GB), ("scaricati", 2.1 * GB), ("video", 7.4 * GB), ("musica", 3.2 * GB), ("thunderbird", 2.4 * GB),
              ("outlook", 1.7 * GB), ("pst", 1.7 * GB), ("firefox", 310 * MB), ("font", 12 * MB)]

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
base = Path(tempfile.mkdtemp())
riquadri = {}

T.APP_FINTE["windows"] = ["Google Chrome", D("Mozilla Firefox (x64 it)", "Mozilla Firefox (x64 en-US)"), "Microsoft Office Professional Plus 2019",
                          "7-Zip 23.01", "VLC media player", "Notepad++ (64-bit x64)", "Adobe Acrobat Reader DC", "Zoom Workplace",
                          "WhatsApp", D("Gestionale Magazzino", "Warehouse Manager")]
mod_app.inventario = lambda p: T.APP_FINTE[p.os]
mod_app.winget_export = lambda p: []
imp.leggi_sessioni_putty = lambda p: []
motore.spazio_libero = lambda d: int(812.4 * GB)
mod_app.gestore_disponibile = lambda so: (True, "")
scansiona, contenuto, anteprima_imp = motore.scansiona, motore.contenuto, motore.anteprima_importazione


def ingrandisci(ris):
    for elementi in ris.values():
        for e in elementi:
            if e.dimensione:
                nome = e.nome.lower()
                e.dimensione = int(next((d for c, d in DIMENSIONI if c in nome), 2 * MB))
    return ris


def anteprima_con_dimensioni(*a, **k):
    """«Immagini → /home/mario/Immagini (1 file, 6 B)» con numeri da computer vero."""
    sezioni, proposte = anteprima_imp(*a, **k)
    finti = {"scrivania": (38, "1,2 GB"), "documenti": (1204, "4,6 GB"), "immagini": (3875, "18,3 GB"), "video": (61, "7,4 GB")}
    if EN:
        finti = {"desktop": (38, "1.2 GB"), "documents": (1204, "4.6 GB"), "pictures": (3875, "18.3 GB"), "videos": (61, "7.4 GB")}

    def riga(r):
        n = next((v for c, v in finti.items() if r.lower().startswith(c)), None)
        return re.sub(r"\(\d+ files?, [^)]+\)", f"({n[0]} {D('file', 'files')}, {n[1]})", r) if n else r
    return [(t, [riga(r) for r in righe]) for t, righe in sezioni], proposte


motore.scansiona = lambda *a, **k: ingrandisci(scansiona(*a, **k))
motore.contenuto = lambda *a, **k: ingrandisci(contenuto(*a, **k))
motore.anteprima_importazione = anteprima_con_dimensioni

win = prepara_win(base)
(base / "Users").mkdir()
shutil.move(str(win.home), str(base / "Users" / "mario"))
win.home, win.utente = base / "Users" / "mario", "mario"
win._cache.clear()
PREV = D("Preventivo.docx", "Quote.docx")
(win.home / "Desktop" / "Preventivo.docx").rename(win.home / "Desktop" / PREV)
win.nome_computer = D("PC-UFFICIO", "OFFICE-PC")
T.scrivi(win.home / "Videos" / D("Vacanze.mp4", "Holidays.mp4"), "MP4")
T.scrivi(win.home / "Music" / D("Brano.mp3", "Song.mp3"), "MP3")
lin = T.crea_home_linux(base)
(base / "home").mkdir()
shutil.move(str(lin.home), str(base / "home" / "mario"))
lin.home, lin.utente, lin.nome_computer = base / "home" / "mario", "mario", D("portatile", "laptop")
if EN:                                                               # cartelle di un Linux in inglese
    dirs = lin.home / ".config" / "user-dirs.dirs"
    testo = dirs.read_text()
    for it, en in [("Scrivania", "Desktop"), ("Documenti", "Documents"), ("Scaricati", "Downloads"), ("Immagini", "Pictures"), ("Musica", "Music"), ("Video", "Videos")]:
        (lin.home / it).rename(lin.home / en)
        testo = testo.replace(f"/{it}\"", f"/{en}\"")
    dirs.write_text(testo)
lin._cache.clear()
T.scrivi(lin.home / D("Scrivania", "Desktop") / PREV, "diverso")     # un file con lo stesso nome c'è già
usb = base / "usb"
usb.mkdir()

app = QApplication(sys.argv)
app.setStyle("Fusion")
app.setStyleSheet(gui.foglio_di_stile())


def pulito(testo: str, windows: bool) -> str:
    """I percorsi temporanei diventano quelli che si vedrebbero sui due computer."""
    if EN:                         # parti che il programma oggi lascia in italiano (da togliere quando saranno tradotte)
        testo = re.sub(r"(\d),(\d+ [KMGT]?B)\b", r"\1.\2", testo).replace("Percorso:", "Path:").replace(" 1 files", " 1 file")
        testo = re.sub(r"^Da <b>(.*?)</b> a <b>", r"From <b>\1</b> to <b>", testo)
    if str(base) not in testo:
        return testo
    fuori = []
    for riga in testo.split("\n"):
        if str(base) in riga:
            if windows:
                a, b = riga.split(str(base), 1)
                b = b.replace("/usb", "E:\\" if not b.startswith("/usb/") else "E:", 1) if b.startswith("/usb") else "C:" + b
                riga = a + b.replace("/", "\\")
            else:
                riga = riga.replace(str(usb), D("/media/mario/DISCO", "/media/mario/DRIVE")).replace(str(base), "")
        fuori.append(riga)
    return "\n".join(fuori)


def sistema_testi(w, windows):
    """Sostituisce i percorsi in quello che si vede; restituisce come rimettere tutto a posto."""
    indietro = []

    def cambia(leggi, scrivi, *arg):
        v = leggi(*arg)
        n = pulito(v, windows)
        if n != v:
            scrivi(*arg, n)
            indietro.append(lambda: scrivi(*arg, v))
    for c in w.findChildren(QLabel) + w.findChildren(QLineEdit):
        c.blockSignals(True)
        cambia(c.text, c.setText)
        indietro.append(lambda c=c: c.blockSignals(False))
    for b in w.findChildren(QPushButton):
        if EN and b.text() == "Support & feedback":             # «&» da sola diventa la scorciatoia da tastiera
            b.setText("Support && feedback")
    for li in w.findChildren(QListWidget):
        for i in range(li.count()):
            cambia(li.item(i).text, li.item(i).setText)
    for al in w.findChildren(QTreeWidget):
        al.blockSignals(True)                                   # cambiare una voce farebbe riscrivere il totale
        indietro.insert(0, lambda al=al: al.blockSignals(False))
        for i in range(al.topLevelItemCount()):
            for j in range(al.topLevelItem(i).childCount()):
                it = al.topLevelItem(i).child(j)
                cambia(it.text, it.setText, 0)
                cambia(it.text, it.setText, 1)
    return lambda: [f() for f in reversed(indietro)]


def rett(w, c, r=None):
    r = r or c.rect()
    p = c.mapTo(w, r.topLeft())
    return [p.x(), p.y(), r.width(), r.height()]


def voce(w, elenco, testo):
    """Riquadro della prima voce visibile che contiene il testo."""
    if isinstance(elenco, QListWidget):
        voci = [elenco.item(i) for i in range(elenco.count())]
        it = next(i for i in voci if testo.lower() in i.text().lower())
    else:
        tutte = [x for i in range(elenco.topLevelItemCount()) for t in [elenco.topLevelItem(i)]
                 for x in [t] + [t.child(j) for j in range(t.childCount())]]
        it = next(i for i in tutte if testo.lower() in i.text(0).lower() and not i.isHidden())
    r = elenco.visualItemRect(it).intersected(elenco.viewport().rect())
    r.setLeft(max(0, r.left() - (22 if not isinstance(elenco, QListWidget) else 0)))
    return rett(w, elenco.viewport(), r)


def foto(w, nome, windows, sopra=None, **cose):
    ripristina = sistema_testi(w, windows)
    for _i in range(5):
        app.processEvents()
    boxes = {}
    for k, v in cose.items():
        if isinstance(v, str):
            v = next(b for b in w.findChildren(QPushButton) if b.isVisible() and b.text().startswith(v))
        boxes[k] = voce(w, *v) if isinstance(v, tuple) else rett(w, v)
    img = w.grab()
    if sopra is not None:                                  # una finestra di dialogo sopra quella principale
        rip2 = sistema_testi(sopra, windows)
        app.processEvents()
        d = sopra.grab()
        dw, dh = sopra.width(), sopra.height()
        x, y = (L - dw) // 2, (A - dh) // 2
        p = QPainter(img)
        p.fillRect(QRect(0, 0, L, A), QColor(20, 28, 50, 90))
        for i in range(14, 0, -1):
            p.setPen(Qt.NoPen); p.setBrush(QColor(10, 18, 40, 7)); p.drawRoundedRect(x - i, y - 34 - i + 6, dw + 2 * i, dh + 34 + 2 * i, 10, 10)
        p.setBrush(QColor("#ffffff")); p.drawRoundedRect(x - 1, y - 35, dw + 2, dh + 36, 6, 6)
        p.setPen(QColor("#1d2433")); p.drawText(QRect(x + 14, y - 34, dw, 34), Qt.AlignVCenter, sopra.windowTitle())
        p.drawPixmap(QPoint(x, y), d)
        p.end()
        for b in sopra.findChildren(QPushButton) + sopra.findChildren(QLineEdit):
            if b.isVisible():
                q = b.mapTo(sopra, QPoint(0, 0))
                k = (b.text().replace("&", "") if isinstance(b, QPushButton) else "campo").lower()
                boxes[{"retry": "riprova", "skip": "ignora"}.get(k, k)] = [x + q.x(), y + q.y(), b.width(), b.height()]
        boxes["finestra"] = [x, y - 34, dw, dh + 34]
        rip2()
    img.save(str(out / f"{nome}.png"))
    riquadri[nome] = {"h": A, "boxes": boxes}
    ripristina()
    print(nome, *boxes)


def attendi(w):
    while w.lavoro and w.lavoro.isRunning():
        app.processEvents()
    for _i in range(20):
        app.processEvents()


def finestra(profilo, **k):
    w = gui.Finestra(profilo, **k)
    w.setMinimumSize(0, 0)
    w.resize(L, A)
    w.show()
    app.processEvents()
    assert (w.width(), w.height()) == (L, A), (w.width(), w.height())
    return w


class PowerShellFinto:
    def __call__(self, s, timeout=0):
        if "Win32_ComputerSystem" in s:
            return json.dumps({"nome": D("PC-NUOVO", "NEW-PC"), "in_dominio": False, "dominio": "WORKGROUP", "entra": False, "admin": True,
                               "utente": D("PC-NUOVO\\tecnico", "NEW-PC\\technician"), "suffisso_dns": D("studio.local", "office.local")})
        if "Win32_UserProfile" in s:
            return json.dumps([{"sid": "S-1-5-21-1-2-3-1001", "percorso": "C:\\Users\\mario", "caricato": False,
                                "account": D("PC-NUOVO\\mario", "NEW-PC\\mario"), "ultimo_uso": "2026-12-20"}])
        return "ok"


# ---------- computer vecchio (Windows) ----------
w = finestra(win, ps_dominio=PowerShellFinto(), dominio=True)
foto(w, "win-inizio", True, vecchio="①", nuovo="②", disco="③", dominio="④")
w._mostra_avanzamento(D("Analisi del computer…", "Analyzing the computer…"), D("Cerco file, browser, posta e programmi.", "Looking for files, browsers, email and programs."), annullabile=False)
w.barra.setRange(0, 100); w.barra.setValue(62); w.lbl_avanz.setText(D("Browser", "Browsers"))
foto(w, "win-analisi", True, barra=w.barra)
w.avvia_scansione(); attendi(w)
a = w.albero_exp
for i in range(a.topLevelItemCount()):
    a.topLevelItem(i).setExpanded(i < 2)
nomi = [a.topLevelItem(i).text(0) for i in range(a.topLevelItemCount())]
print("aree:", nomi)
tutto = dict(cerca=w.ed_cerca, avanti=w.btn_avanti_exp, totale=w.lbl_tot_exp, elenco=a)
foto(w, "win-scelta", True, profilo=(a, D("Profilo completo", "Full profile")), file=(a, D("File personali", "Personal files")), documenti=(a, D("Documenti", "Documents")), foto=(a, D("Immagini", "Pictures")), musica=(a, D("Musica", "Music")),
     browser=(a, "Browser"), posta=(a, D("Posta", "Email")), programmi=(a, D("Programmi", "Programs")), impostazioni=(a, D("Impostazioni dei", "Program settings")), **tutto)
for i in range(a.topLevelItemCount()):
    a.topLevelItem(i).setExpanded(False)
foto(w, "win-aree", True, **{f"a{i}": (a, n) for i, n in enumerate(nomi)}, **tutto)
for i in range(a.topLevelItemCount()):
    a.topLevelItem(i).setExpanded(i < 2)
t = a.topLevelItem(1)
next(t.child(j) for j in range(t.childCount()) if t.child(j).text(0) == D("Musica", "Music")).setCheckState(0, Qt.Unchecked)
foto(w, "win-scelta-meno", True, musica=(a, D("musica", "music")), **tutto)
w.ed_cerca.setText("vlc"); app.processEvents()
foto(w, "win-cerca", True, voce=(a, "vlc"), **tutto)
w.ed_cerca.clear()
w._aggiorna_spazio(); w.vai(w.p_dest)
foto(w, "win-dest-0", True, campo=w.ed_dest, sfoglia=D("Sfoglia", "Browse"), pw1=w.ed_pw1, pw2=w.ed_pw2, spazio=w.lbl_spazio, avanti=w.btn_via)
w.ed_dest.setText(str(usb))
foto(w, "win-dest-1", True, campo=w.ed_dest, sfoglia=D("Sfoglia", "Browse"), pw1=w.ed_pw1, pw2=w.ed_pw2, spazio=w.lbl_spazio, avanti=w.btn_via)
w.ed_pw1.setText(PASSWORD); w.ed_pw2.setText(PASSWORD)
foto(w, "win-dest-2", True, campo=w.ed_dest, pw1=w.ed_pw1, pw2=w.ed_pw2, cifra=w.ck_cifra, spazio=w.lbl_spazio, avanti=w.btn_via)
w._anteprima_esportazione()
foto(w, "win-anteprima", True, elenco=w.albero_ant, via=w.btn_ant_via)

vero = B._copia_file


def bloccato(src, dst, ctx):
    if src.name == PREV:
        raise PermissionError(13, "Il file è aperto in un altro programma")
    return vero(src, dst, ctx)


B._copia_file = bloccato


def quando_chiede():
    for tl in app.topLevelWidgets():
        if isinstance(tl, QMessageBox) and tl.isVisible():
            tl.setStyleSheet("QPushButton{padding:7px 9px;font-size:13px}")      # senza, i pulsanti lunghi risultano tagliati
            app.processEvents()
            w._progresso(int(9.4 * GB), int(34.2 * GB), "Desktop\\" + PREV)
            foto(w, "win-errore", True, sopra=tl)
            next(b for b in tl.buttons() if b.text().replace("&", "") == D("Ignora", "Skip")).click()
            return
    QTimer.singleShot(50, quando_chiede)


QTimer.singleShot(50, quando_chiede)
w.avvia_esportazione()
w._progresso(int(9.4 * GB), int(34.2 * GB), D("Immagini\\Natale", "Pictures\\Christmas") + "\\IMG_0001.JPG")
attendi(w)
B._copia_file = vero
foto(w, "win-fine", True, testo=w.lbl_fine_exp)
w._mostra_avanzamento(D("Raccolta dei dati…", "Collecting data…"), D(f"Salvataggio in {usb} · cifrato", f"Saving to {usb} · encrypted"))
w._progresso(int(21.8 * GB), int(34.2 * GB), D("Immagini\\Natale", "Pictures\\Christmas") + "\\IMG_0001.JPG")
foto(w, "win-raccolta", True, barra=w.barra)
w.dominio.apri(); app.processEvents()
foto(w, "win-dominio", True)

# ---------- computer nuovo (Linux) ----------
w2 = finestra(lin, dominio=False)
foto(w2, "lin-inizio", False, vecchio="①", nuovo="②", disco="③")
w2.vai(w2.p_pkg); w2.carica_pacchetti(usb)
# il pacchetto è cifrato: la riga «Da … a …» si completa solo dopo la password
w2.lbl_pkg.setText(w2.lbl_pkg.text().replace(" ()", ""))
foto(w2, "lin-pacchetto", False, voce=(w2.lista_pkg, D("cifrato", "encrypted")), sfoglia=D("Sfoglia", "Browse"), avanti=w2.btn_avanti_pkg)
d = QInputDialog(w2)
d.setWindowTitle(D("Pacchetto protetto", "Protected package")); d.setLabelText(D("Questo pacchetto è cifrato. Inserisci la password:", "This package is encrypted. Enter the password:"))
d.setTextEchoMode(QLineEdit.Password); d.setOkButtonText("OK"); d.setCancelButtonText(D("Annulla", "Cancel")); d.resize(420, 120); d.show()
foto(w2, "lin-password-0", False, sopra=d)
d.setTextValue(PASSWORD)
foto(w2, "lin-password-1", False, sopra=d)
d.close()
QInputDialog.getText = staticmethod(lambda *a, **k: (PASSWORD, True))
w2._apri_pkg(); app.processEvents()
a = w2.albero_imp
for i in range(a.topLevelItemCount()):
    a.topLevelItem(i).setExpanded(i < 2)
foto(w2, "lin-scelta", False, elenco=a, unisci=w2.rb_unisci, avanti=D("Avanti", "Next"))
w2._anteprima_importazione(); app.processEvents()
lp = w2.lista_ant_prog
foto(w2, "lin-anteprima", False, elenco=w2.albero_ant, programmi=lp, via=w2.btn_ant_via, primo=(lp, D("al posto di", "instead of")))
w2._mostra_avanzamento(D("Importazione in corso…", "Importing…"), D("Copio i dati sul nuovo computer.", "Copying the data to the new computer."))
w2._progresso(int(24.9 * GB), int(34.2 * GB), D("Documenti/Fatture/2025/fattura 001.pdf", "Documents/Invoices/2025/invoice 001.pdf"))
foto(w2, "lin-importa", False, barra=w2.barra)
w2.albero_ant.clear()
w2._anteprima_importazione()
w2.avvia_importazione(); attendi(w2)
foto(w2, "lin-fine", False, testo=w2.lbl_fine_imp, elenco=w2.lista_prog, report=D("Apri il report", "Open the report"))
rep = w2._report
shutil.copy(rep, out / "report.html")
(out / "riquadri.json").write_text(json.dumps(riquadri, ensure_ascii=False, indent=1), encoding="utf-8")
print("Schermate in", out)
shutil.rmtree(base, ignore_errors=True)
os._exit(0)
