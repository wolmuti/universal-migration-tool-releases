"""Genera le schermate per manuali e sito (senza schermo, con dati di prova).
Uso: UMT_LINGUA=it|en python tools/schermate.py CARTELLA_USCITA"""
import json, os, shutil, sys, tempfile
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R), str(R / "tests")]
from PySide6.QtWidgets import QApplication, QMessageBox, QInputDialog, QDialog
from PySide6.QtCore import QTimer
import test_migrazione as T
from test_programmi_anteprima import prepara_win
from umt import gui, gui_beta, gui_dominio, i18n
from umt.moduli import app as mod_app, impostazioni_app as imp
from umt.moduli import base as B

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
mod_app.inventario = lambda p: T.APP_FINTE[p.os] + ["Adobe Acrobat Reader DC", "Spotify", "AnyDesk", "Microsoft Teams"]
mod_app.winget_export = lambda p: []
imp.leggi_sessioni_putty = lambda p: [{"nome": "Server", "host": "10.0.0.5", "utente": "admin"}] if p.os == "windows" else []
base = Path(tempfile.mkdtemp())
win = prepara_win(base); win.utente = "mario"
(base / "Users").mkdir(); shutil.move(str(win.home), str(base / "Users" / "mario")); win.home = base / "Users" / "mario"; win._cache.clear()
lin = T.crea_home_linux(base); lin.utente = "anna"; lin.nome_computer = "portatile-anna"
T.scrivi(lin.home / "Scrivania" / "Preventivo.docx", "diverso")
usb = base / "usb"; usb.mkdir()
app = QApplication(sys.argv); app.setStyle("Fusion")
from umt import gui_tema
gui_tema.carica_caratteri(); app.setFont(gui_tema.font_app())
TEMA = os.environ.get("UMT_TEMA", "chiaro")
gui_tema.applica(app, TEMA)
def attendi(w):
    while w.lavoro and w.lavoro.isRunning(): app.processEvents()
    for _ in range(20): app.processEvents()
def foto(w, n): w.grab().save(str(out / f"{n}.png"))

class PSF:
    def __call__(self, s, timeout=0):
        if "Win32_ComputerSystem" in s:
            return json.dumps({"nome": "PC-MARIO", "in_dominio": False, "dominio": "WORKGROUP", "entra": False,
                               "admin": True, "utente": "PC-MARIO\\tecnico", "suffisso_dns": "studio.local"})
        if "Win32_UserProfile" in s:
            return json.dumps([{"sid": "S-1-5-21-1-2-3-1001", "percorso": "C:\\Users\\mario", "caricato": False,
                                "account": "PC-MARIO\\mario", "ultimo_uso": "2026-12-20"}])
        if "DirectorySearcher" in s: return "S-1-5-21-111-222-333-1105"
        return "ok"

d = gui_beta.DialogoCondizioni(); d.ck_accetto.setChecked(True); d.ck_clausole.setChecked(True); d.show(); app.processEvents(); foto(d, "01_condizioni"); d.close()
w = gui.Finestra(win, ps_dominio=PSF(), dominio=True); w.tema = TEMA; w._colora_icone(); w.resize(1100, 740); w.show(); app.processEvents(); foto(w, "02_benvenuto")
w.avvia_scansione(); attendi(w)
a = w.albero_exp
for i in range(a.topLevelItemCount()):
    a.topLevelItem(i).setExpanded(i < 3)
foto(w, "03_scelta")
w.ed_dest.setText(str(usb)); w.ed_pw1.setText("Password-2026"); w.ed_pw2.setText("Password-2026"); w._aggiorna_spazio()
w.vai(w.p_dest); app.processEvents(); foto(w, "04_destinazione")
w._anteprima_esportazione(); app.processEvents(); foto(w, "05_anteprima_export")
vero = B._copia_file
def finto(src, dst, ctx):
    if src.name == "Preventivo.docx": raise PermissionError(13, "in uso")
    return vero(src, dst, ctx)
B._copia_file = finto
def cattura():
    for tl in app.topLevelWidgets():
        if isinstance(tl, QMessageBox) and tl.isVisible():
            tl.grab().save(str(out / "06_errore_copia.png")); tl.buttons()[1].click(); return
    QTimer.singleShot(100, cattura)
QTimer.singleShot(300, cattura)
w.avvia_esportazione(); attendi(w); foto(w, "07_fine_export")
B._copia_file = vero
from umt import registro
registro.operazione("raccolta", "ok", "0 avvisi"); registro.operazione("importazione", "avvisi", "212 riuscite · 2 avvisi · 0 errori")
w.vai_sezione("assistenza"); w.modulo_feedback.messaggio.setPlainText("…"); app.processEvents(); foto(w, "08_feedback")
w.vai_sezione("guida"); app.processEvents(); foto(w, "15_guida")
w.vai_sezione("impostazioni"); app.processEvents(); foto(w, "16_impostazioni")
w.vai_sezione("registro"); app.processEvents(); foto(w, "17_registro")
w.dominio.apri(); app.processEvents(); foto(w, "09_dominio")
gui_dominio.DialogoCredenziali.exec = lambda self: (self.utente.setText("administrator"), self.password.setText("x" * 10), QDialog.Accepted)[2]
w.dominio._mostra_piano(); app.processEvents(); foto(w, "10_dominio_anteprima")
QInputDialog.getText = staticmethod(lambda *a, **k: ("Password-2026", True))
w2 = gui.Finestra(lin, dominio=False); w2.tema = TEMA; w2._colora_icone(); w2.resize(1100, 740); w2.show()
w2.vai(w2.p_pkg); w2.carica_pacchetti(usb); app.processEvents(); foto(w2, "11_pacchetto")
w2._apri_pkg(); app.processEvents(); foto(w2, "12_scelta_import")
w2._anteprima_importazione(); app.processEvents(); foto(w2, "13_anteprima_import")
w2.avvia_importazione(); attendi(w2); foto(w2, "14_fine_import")
print("Schermate in", out)
shutil.rmtree(base, ignore_errors=True)
