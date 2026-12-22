"""Apre l'interfaccia (senza schermo) e attraversa le pagine principali."""
import os, sys, tempfile
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from PySide6.QtWidgets import QApplication
from umt import gui, gui_beta, wolmuti
app = QApplication(sys.argv)
app.setStyle("Fusion"); app.setStyleSheet(gui.foglio_di_stile())
d = gui_beta.DialogoCondizioni(); d.ck_accetto.setChecked(True); d.ck_clausole.setChecked(True)
assert d.si.isEnabled()
gui_beta.DialogoFeedback()
w = gui.Finestra(dominio=False); w.show()
w.avvia_scansione()
while w.lavoro.isRunning():
    app.processEvents()
for _ in range(20):
    app.processEvents()
assert w.stack.currentWidget() is w.p_scelta_exp, "scansione non arrivata alla scelta"
n = sum(len(v) for v in w.albero_exp.scelte().values())
w.grab().save(str(Path(tempfile.gettempdir()) / "umt-gui.png"))
print("Interfaccia OK, elementi preselezionati:", n)
