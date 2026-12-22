"""Procedura guidata (PySide6 / Qt): stesso aspetto su Windows, macOS e Linux."""
from __future__ import annotations
from .i18n import _

import sys
import time
import traceback
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QActionGroup, QAction
from PySide6.QtWidgets import (
    QApplication, QWidget, QMainWindow, QStackedWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTreeWidget, QTreeWidgetItem, QProgressBar, QFileDialog, QLineEdit,
    QMessageBox, QRadioButton, QButtonGroup, QHeaderView, QListWidget, QListWidgetItem,
    QFrame, QSizePolicy, QCheckBox, QInputDialog, QDialog)

from . import __version__, NOME_APP, motore
from .sistema import Profilo, NOMI_OS, formato_byte
from .pacchetto import Pacchetto, ErrorePacchetto
from .cifratura import PasswordErrata, LUNGHEZZA_MINIMA
from .moduli import tutti
import threading

from .moduli.base import Contesto, Annullato, ErroreSpazio, RIPROVA, IGNORA, IGNORA_TUTTI, ANNULLA
from .moduli import app as mod_app

STILE = """
QMainWindow, QWidget#pagina { background: #f6f7fb; }
QLabel#titolo { font-size: 24px; font-weight: 600; color: #1d2433; }
QLabel#sottotitolo { font-size: 14px; color: #5d6778; }
QLabel#nota { font-size: 12px; color: #5d6778; }
QPushButton { padding: 8px 18px; border-radius: 8px; border: 1px solid #cfd5e1; background: white; font-size: 14px; }
QPushButton:hover { border-color: #2f5bea; }
QPushButton:disabled { color: #a0a7b4; }
QPushButton#primario { background: #2f5bea; color: white; border: none; font-weight: 600; }
QPushButton#primario:hover { background: #2549c4; }
QPushButton#primario:disabled { background: #a9b9ef; }
QPushButton#grande { text-align: left; padding: 18px 22px; font-size: 16px; background: white;
                     border: 1px solid #dde2ec; border-radius: 12px; }
QPushButton#grande:hover { border: 2px solid #2f5bea; }
QTreeWidget, QListWidget { background: white; border: 1px solid #dde2ec; border-radius: 10px; font-size: 13px; padding: 4px; }
QTreeWidget::item { padding: 5px 2px; }
QProgressBar { border: none; background: #e3e7ee; border-radius: 6px; height: 12px; text-align: center; }
QProgressBar::chunk { background: #2f5bea; border-radius: 6px; }
QLineEdit { padding: 7px; border: 1px solid #cfd5e1; border-radius: 8px; background: white; font-size: 13px; }
QFrame#riquadro { background: white; border: 1px solid #dde2ec; border-radius: 12px; }
"""

# Caselle di spunta disegnate da noi: con un foglio di stile alcuni stili di Windows
# non disegnano più il segno di spunta nelle liste. Così sono uguali ovunque.
STILE_CASELLE = """
QTreeView::indicator, QListView::indicator, QCheckBox::indicator { width: 18px; height: 18px; }
QTreeView::indicator:unchecked, QListView::indicator:unchecked, QCheckBox::indicator:unchecked { image: url("{d}/vuota.png"); }
QTreeView::indicator:checked, QListView::indicator:checked, QCheckBox::indicator:checked { image: url("{d}/spunta.png"); }
QTreeView::indicator:indeterminate, QListView::indicator:indeterminate, QCheckBox::indicator:indeterminate { image: url("{d}/parziale.png"); }
QCheckBox::indicator:disabled:unchecked { image: url("{d}/vuota_disattiva.png"); }
QRadioButton::indicator { width: 18px; height: 18px; }
QRadioButton::indicator:checked { image: url("{d}/radio_on.png"); }
QRadioButton::indicator:unchecked { image: url("{d}/radio_off.png"); }
"""


def foglio_di_stile() -> str:
    d = (Path(__file__).resolve().parent / "dati" / "icone").as_posix()
    return STILE + STILE_CASELLE.replace("{d}", d)


# ---------------------------------------------------------------------------
class Lavoro(QThread):
    """Esegue una funzione lunga fuori dal thread dell'interfaccia."""
    progresso = Signal(object, object, str)
    finito = Signal(object)
    errore = Signal(str)
    domanda = Signal(str, str)

    def __init__(self, fn, *args):
        super().__init__()
        self.fn, self.args = fn, args
        self._ultimo = 0.0
        self._risposta_pronta = threading.Event()
        self._risposta = ANNULLA

    def chiedi(self, nome: str, messaggio: str) -> str:
        """Chiamata dal thread di lavoro: mostra la finestra nel thread grafico e aspetta."""
        self._risposta_pronta.clear()
        self.domanda.emit(nome, messaggio)
        self._risposta_pronta.wait()
        return self._risposta

    def rispondi(self, scelta: str) -> None:
        self._risposta = scelta
        self._risposta_pronta.set()

    def emetti(self, fatti, totale, msg):
        ora = time.monotonic()
        if ora - self._ultimo > 0.08 or fatti >= totale:
            self._ultimo = ora
            self.progresso.emit(fatti, totale, msg)

    def run(self):
        try:
            self.finito.emit(self.fn(*self.args, self.emetti))
        except Annullato:
            self.errore.emit("__annullato__")
        except (ErroreSpazio, ErrorePacchetto) as e:
            self.errore.emit(str(e))
        except Exception as e:
            traceback.print_exc()
            self.errore.emit(_(f"Errore imprevisto: {e}"))


def etichetta(testo, nome=None, a_capo=True):
    l = QLabel(testo)
    if nome:
        l.setObjectName(nome)
    l.setWordWrap(a_capo)
    return l


class Pagina(QWidget):
    def __init__(self, titolo, sottotitolo=""):
        super().__init__()
        self.setObjectName("pagina")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(36, 28, 36, 24)
        self.lay.setSpacing(12)
        self.titolo = etichetta(titolo, "titolo")
        self.lay.addWidget(self.titolo)
        self.sotto = etichetta(sottotitolo, "sottotitolo")
        self.lay.addWidget(self.sotto)
        self.pulsanti = QHBoxLayout()

    def chiudi(self):
        self.lay.addLayout(self.pulsanti)


def pulsante(testo, primario=False, nome=None):
    b = QPushButton(testo)
    if primario:
        b.setObjectName("primario")
    if nome:
        b.setObjectName(nome)
    b.setCursor(Qt.PointingHandCursor)
    return b


# ---------------------------------------------------------------------------
class AlberoScelte(QTreeWidget):
    """Moduli → elementi con caselle di spunta e dimensioni."""
    cambiato = Signal()

    def __init__(self):
        super().__init__()
        self.setColumnCount(2)
        self.setHeaderLabels([_("Cosa trasferire"), _("Dimensione")])
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.itemChanged.connect(lambda *_args: self.cambiato.emit())
        self.setUniformRowHeights(False)

    def carica(self, moduli: dict, dati: dict, predefiniti=True):
        self.blockSignals(True)
        self.clear()
        for mid, elementi in dati.items():
            if not elementi:
                continue
            m = moduli[mid]
            top = QTreeWidgetItem([m.nome if len(elementi) <= 12 else f"{m.nome} ({len(elementi)})", ""])
            f = top.font(0); f.setBold(True); top.setFont(0, f)
            top.setToolTip(0, m.descrizione)
            top.setFlags(top.flags() | Qt.ItemIsAutoTristate | Qt.ItemIsUserCheckable)
            top.setData(0, Qt.UserRole, ("modulo", mid))
            self.addTopLevelItem(top)
            for el in elementi:
                # _() anche qui: un pacchetto creato in un'altra lingua viene tradotto
                testo = _(el.nome) + (f"\n{_(el.nota)}" if el.nota else "")
                it = QTreeWidgetItem([testo, formato_byte(el.dimensione) if el.dimensione else ""])
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(0, Qt.Checked if (el.predefinito or not predefiniti) else Qt.Unchecked)
                it.setData(0, Qt.UserRole, ("elemento", mid, el))
                it.setToolTip(0, _(el.nota or el.nome))
                it.setTextAlignment(1, Qt.AlignRight | Qt.AlignTop)
                top.addChild(it)
            top.setExpanded(top.childCount() <= 12)   # i programmi possono essere tanti
        self.blockSignals(False)
        self.cambiato.emit()

    def filtra(self, testo: str):
        """Mostra solo le voci che contengono il testo cercato."""
        t = testo.strip().lower()
        for i in range(self.topLevelItemCount()):
            top = self.topLevelItem(i)
            visibili = 0
            for j in range(top.childCount()):
                c = top.child(j)
                ok = not t or t in c.text(0).lower()
                c.setHidden(not ok)
                visibili += ok
            top.setHidden(bool(t) and visibili == 0)
            if t and visibili:
                top.setExpanded(True)

    def scelte(self) -> dict:
        out = {}
        for i in range(self.topLevelItemCount()):
            top = self.topLevelItem(i)
            mid = top.data(0, Qt.UserRole)[1]
            out[mid] = [top.child(j).data(0, Qt.UserRole)[2] for j in range(top.childCount())
                        if top.child(j).checkState(0) == Qt.Checked]
        return out

    def totale(self) -> int:
        return sum(e.dimensione for els in self.scelte().values() for e in els)


# ---------------------------------------------------------------------------
class Finestra(QMainWindow):
    def __init__(self, profilo: Profilo | None = None, ps_dominio=None, dominio: bool | None = None):
        super().__init__()
        self._ps_dominio = ps_dominio
        self._con_dominio = (self.__class__._os_windows(profilo)) if dominio is None else dominio
        self.profilo = profilo or Profilo.corrente()
        self.sorgente = self.profilo          # da dove si esporta: questo PC o un disco esterno
        self.moduli = {m.id: m for m in tutti()}
        self.ctx: Contesto | None = None
        self.lavoro: Lavoro | None = None
        self.pkg: Pacchetto | None = None
        self.setWindowTitle(f"{NOME_APP} BETA · by wolmuti")
        self.resize(900, 660)
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.p_benvenuto = self._benvenuto()
        self.p_scelta_exp = self._scelta_esportazione()
        self.p_dest = self._destinazione()
        self.p_avanz = self._avanzamento()
        self.p_fine_exp = self._fine_esportazione()
        self.p_pkg = self._scelta_pacchetto()
        self.p_scelta_imp = self._scelta_importazione()
        self.p_fine_imp = self._fine_importazione()
        self.p_anteprima = self._anteprima()
        for p in [self.p_benvenuto, self.p_scelta_exp, self.p_dest, self.p_avanz, self.p_fine_exp,
                  self.p_pkg, self.p_scelta_imp, self.p_fine_imp, self.p_anteprima]:
            self.stack.addWidget(p)
        self._menu_lingua()
        self._menu_aiuto()
        self.dominio = None
        if self._con_dominio:
            from .gui_dominio import PagineDominio
            self.dominio = PagineDominio(self, self._ps_dominio)

    # ---- statistiche anonime ------------------------------------------------------
    # ---- beta: condizioni, statistiche, segnalazioni, aggiornamenti ------------------
    def controlli_avvio(self):
        """Al primo avvio: condizioni della beta da accettare. Poi statistiche e nuove versioni."""
        from . import wolmuti
        if not wolmuti.condizioni_accettate():
            from .gui_beta import DialogoCondizioni
            d = DialogoCondizioni(self)
            if d.exec() != QDialog.Accepted:
                QApplication.quit()
                return
            wolmuti.accetta_condizioni(d.ck_uso.isChecked())
            self.az_uso.setChecked(wolmuti.statistiche_uso_attive())
        wolmuti.all_avvio()
        self._controlla_versione(silenzioso=True)

    def _controlla_versione(self, silenzioso: bool = False):
        from . import wolmuti
        lav = Lavoro(lambda cb: wolmuti.nuova_versione())
        lav.finito.connect(lambda r: self._mostra_versione(r, silenzioso))
        self._lav_versione = lav
        lav.start()

    def _mostra_versione(self, r, silenzioso):
        from . import wolmuti
        if r:
            if QMessageBox.question(self, NOME_APP, _(f"È disponibile la versione {r['versione']}. "
                                                      "Vuoi aprire la pagina di download su wolmuti.com?")) == QMessageBox.Yes:
                QDesktopServices.openUrl(QUrl(wolmuti.pagina()))
        elif not silenzioso:
            QMessageBox.information(self, NOME_APP, _("Stai usando l'ultima versione."))

    def apri_feedback(self):
        from .gui_beta import DialogoFeedback
        DialogoFeedback(self).exec()

    def _menu_aiuto(self):
        from . import wolmuti
        menu = self.menuBar().addMenu("?")
        a = QAction(_("Assistenza e feedback…"), self)
        a.triggered.connect(self.apri_feedback)
        menu.addAction(a)
        a = QAction(_("Verifica aggiornamenti"), self)
        a.triggered.connect(lambda: self._controlla_versione(False))
        menu.addAction(a)
        menu.addSeparator()
        self.az_inst = QAction(_("Statistiche anonime di installazione"), self, checkable=True)
        self.az_inst.setChecked(wolmuti.statistiche_installazione_attive())
        self.az_inst.toggled.connect(wolmuti.imposta_statistiche_installazione)
        menu.addAction(self.az_inst)
        self.az_uso = QAction(_("Statistiche d'uso giornaliere (facoltative)"), self, checkable=True)
        self.az_uso.setChecked(wolmuti.statistiche_uso_attive())
        self.az_uso.toggled.connect(wolmuti.imposta_statistiche_uso)
        menu.addAction(self.az_uso)
        menu.addSeparator()
        a = QAction(_("Condizioni d'uso della beta"), self)
        a.triggered.connect(lambda: __import__("umt.gui_beta", fromlist=["x"]).DialogoCondizioni(self, sola_lettura=True).exec())
        menu.addAction(a)
        if wolmuti.config().get("privacy"):
            a = QAction(_("Informativa sulla privacy"), self)
            a.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(wolmuti.config()["privacy"])))
            menu.addAction(a)
        a = QAction(_("Pagina del programma su wolmuti.com"), self)
        a.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(wolmuti.pagina())))
        menu.addAction(a)
        menu.addSeparator()
        info = QAction(_(f"Informazioni su {NOME_APP}"), self)
        info.triggered.connect(lambda: QMessageBox.about(
            self, NOME_APP, f"<b>{NOME_APP} BETA</b> · by wolmuti<br>" + _(f"Versione {__version__}") + "<br><br>"
            + _("Software libero e gratuito (GPL v3) per la migrazione tra Windows, macOS e Linux.") + "<br>"
            + _("Versione beta: eseguibili non ancora firmati digitalmente; la firma arriverà con la "
                "versione definitiva.") + "<br><br>support@wolmuti.com · wolmuti.com"))
        menu.addAction(info)

    # ---- lingua ----------------------------------------------------------------
    def _menu_lingua(self):
        from . import i18n
        menu = self.menuBar().addMenu("Lingua / Language")
        gruppo = QActionGroup(self)
        scelta = i18n.scelta_utente()
        voci = [("auto", _("Automatica (lingua del sistema)"))] + list(i18n.LINGUE.items())
        for codice, nome in voci:
            a = QAction(nome, self, checkable=True)
            a.setChecked(codice == scelta)
            a.triggered.connect(lambda _c=False, c=codice: self._cambia_lingua(c))
            gruppo.addAction(a)
            menu.addAction(a)

    def _cambia_lingua(self, codice: str):
        from . import i18n
        if self.lavoro and self.lavoro.isRunning():
            QMessageBox.information(self, NOME_APP, _("Non puoi cambiare lingua mentre un'operazione è in corso."))
            return
        i18n.salva_impostazione("lingua", codice)
        nuova = codice if codice != "auto" else (i18n.lingua_sistema() if i18n.lingua_sistema() in i18n.LINGUE
                                                 else i18n.PREDEFINITA_ESTERO)
        if nuova == i18n.LINGUA:
            return
        if QMessageBox.question(self, NOME_APP, _("La lingua cambia al riavvio del programma. Riavviare ora?")) \
                == QMessageBox.Yes:
            i18n.riavvia_programma()
            QApplication.quit()

    @staticmethod
    def _os_windows(profilo) -> bool:
        from .sistema import os_corrente, WINDOWS
        return (profilo.os if profilo else os_corrente()) == WINDOWS

    def vai(self, p):
        self.stack.setCurrentWidget(p)

    # ---- 0. benvenuto -------------------------------------------------------
    def _benvenuto(self):
        nome_os = NOMI_OS[self.profilo.os]
        p = Pagina(_(f"Benvenuto in {NOME_APP}") + "  ·  BETA",
                   _(f"Trasferisci file, preferiti, posta e impostazioni tra Windows, Mac e Linux. "
                   f"Questo computer: <b>{nome_os}</b> · utente <b>{self.profilo.utente}</b>"))
        p.sotto.setTextFormat(Qt.RichText)
        p.lay.addSpacing(16)
        b1 = pulsante(_(f"①  Questo è il computer VECCHIO\n      Raccogli i dati su un disco esterno o in rete"),
                      nome="grande")
        b2 = pulsante(_(f"②  Questo è il computer NUOVO\n      Importa i dati raccolti dal vecchio computer"),
                      nome="grande")
        b1.clicked.connect(lambda: (setattr(self, "sorgente", self.profilo), self.avvia_scansione()))
        b2.clicked.connect(lambda: self.vai(self.p_pkg))
        b4 = pulsante(_("③  Il vecchio PC non si avvia più\n      Leggi i dati dal suo disco collegato a questo computer"),
                      nome="grande")
        b4.clicked.connect(self._scegli_disco)
        p.lay.addWidget(b1)
        p.lay.addWidget(b2)
        p.lay.addWidget(b4)
        if self._con_dominio:
            b3 = pulsante(_("④  Account e dominio di questo PC\n      Join ad Active Directory / Entra ID e "
                          "trasferimento del profilo utente"), nome="grande")
            b3.clicked.connect(lambda: self.dominio.apri())
            p.lay.addWidget(b3)
        p.lay.addStretch()
        p.lay.addWidget(etichetta(_("Come funziona: 1) avvia Universal Migration Tool sul vecchio computer e crea il "
                                  "pacchetto su un disco esterno; 2) collega il disco al nuovo computer "
                                  "e avvia Universal Migration Tool anche lì. I dati originali non vengono mai "
                                  "modificati."), "nota"))
        piede = QHBoxLayout()
        piede.addWidget(etichetta(_(f"Versione {__version__} BETA · eseguibile non ancora firmato digitalmente: "
                                    "Windows e macOS possono mostrare un avviso. La firma arriverà con la "
                                    "versione definitiva."), "nota"), 1)
        fb = pulsante(_("Assistenza e feedback"))
        fb.clicked.connect(self.apri_feedback)
        piede.addWidget(fb)
        p.lay.addLayout(piede)
        return p

    # ---- 1. scelta esportazione --------------------------------------------
    def _scelta_esportazione(self):
        p = Pagina(_("Cosa vuoi portare sul nuovo computer?"),
                   _("Togli la spunta a ciò che non serve. Passa il mouse su una voce per i dettagli."))
        self.albero_exp = AlberoScelte()
        self.albero_exp.cambiato.connect(self._aggiorna_tot_exp)
        self.ed_cerca = QLineEdit()
        self.ed_cerca.setPlaceholderText(_("Cerca (es. un programma)…"))
        self.ed_cerca.setClearButtonEnabled(True)
        self.ed_cerca.textChanged.connect(self.albero_exp.filtra)
        p.lay.addWidget(self.ed_cerca)
        p.lay.addWidget(self.albero_exp, 1)
        self.lbl_tot_exp = etichetta("", "sottotitolo")
        p.lay.addWidget(self.lbl_tot_exp)
        indietro, extra = pulsante(_("Indietro")), pulsante(_("Aggiungi cartella…"))
        avanti = pulsante(_("Avanti"), True)
        indietro.clicked.connect(lambda: self.vai(self.p_benvenuto))
        extra.clicked.connect(self._aggiungi_cartella)
        avanti.clicked.connect(lambda: (self._aggiorna_spazio(), self.vai(self.p_dest)))
        p.pulsanti.addWidget(indietro); p.pulsanti.addWidget(extra)
        p.pulsanti.addStretch(); p.pulsanti.addWidget(avanti)
        self.btn_avanti_exp = avanti
        p.chiudi()
        return p

    def _scegli_disco(self):
        """Il vecchio PC non funziona: si sceglie il suo disco (o la cartella Utenti / di un utente)."""
        from . import offline
        d = QFileDialog.getExistingDirectory(self, _("Scegli il disco del vecchio computer (o la cartella dell'utente)"))
        if not d:
            return
        os_, utenti = offline.utenti_su_disco(Path(d))
        if not os_ or not utenti:
            QMessageBox.warning(self, NOME_APP, _("Su questo disco non ho trovato un sistema Windows, macOS o Linux "
                                                  "con cartelle utente. Scegli la radice del disco (es. E:\\) "
                                                  "oppure la cartella dell'utente."))
            return
        if len(utenti) == 1:
            u = utenti[0]
        else:
            scelta, ok = QInputDialog.getItem(self, NOME_APP, _(f"Utenti trovati sul disco ({NOMI_OS[os_]}):"),
                                              [x.etichetta for x in utenti], 0, False)
            if not ok:
                return
            u = next(x for x in utenti if x.etichetta == scelta)
        radice = offline.radice_da_home(u.home) if os_ == "windows" else offline.radice_unix(u.home, os_)
        self.sorgente = Profilo.da_disco(u.home, os_, radice)
        self.avvia_scansione()

    def avvia_scansione(self):
        self._mostra_avanzamento(_("Analisi del computer…"), _("Cerco file, browser, posta e programmi."),
                                 annullabile=False)
        self.lavoro = Lavoro(lambda cb: motore.scansiona(self.sorgente, list(self.moduli.values()), cb))
        self.lavoro.progresso.connect(self._progresso)
        self.lavoro.finito.connect(self._scansione_finita)
        self.lavoro.errore.connect(self._errore)
        self.lavoro.start()

    def _scansione_finita(self, ris):
        self.albero_exp.carica(self.moduli, ris)
        self.vai(self.p_scelta_exp)

    def _aggiorna_tot_exp(self):
        tot = self.albero_exp.totale()
        n = sum(len(v) for v in self.albero_exp.scelte().values())
        self.lbl_tot_exp.setText(_(f"Selezionati: {n} elementi · {formato_byte(tot)}"))
        self.btn_avanti_exp.setEnabled(n > 0)

    def _aggiungi_cartella(self):
        d = QFileDialog.getExistingDirectory(self, _("Scegli una cartella da aggiungere"), str(self.sorgente.home))
        if d:
            self.moduli["cartelle"].extra.append(Path(d))
            self.avvia_scansione()

    # ---- 2. destinazione ----------------------------------------------------
    def _destinazione(self):
        p = Pagina(_("Dove salvo il pacchetto?"),
                   _("Scegli un disco esterno (consigliato exFAT o NTFS) oppure una cartella di rete "
                   "raggiungibile anche dal nuovo computer."))
        riga = QHBoxLayout()
        self.ed_dest = QLineEdit()
        self.ed_dest.setPlaceholderText(_("Nessuna cartella scelta"))
        self.ed_dest.textChanged.connect(self._aggiorna_spazio)
        sfoglia = pulsante(_("Sfoglia…"))
        sfoglia.clicked.connect(self._scegli_dest)
        riga.addWidget(self.ed_dest, 1); riga.addWidget(sfoglia)
        p.lay.addLayout(riga)
        self.lbl_spazio = etichetta("", "sottotitolo")
        self.lbl_spazio.setTextFormat(Qt.RichText)
        p.lay.addWidget(self.lbl_spazio)
        riq = QFrame(); riq.setObjectName("riquadro")
        rv = QVBoxLayout(riq)
        self.ck_cifra = QCheckBox(_("Proteggi il pacchetto con una password (consigliato)"))
        self.ck_cifra.setChecked(True)
        self.ed_pw1, self.ed_pw2 = QLineEdit(), QLineEdit()
        for e, ph in ((self.ed_pw1, _(f"Password (almeno {LUNGHEZZA_MINIMA} caratteri)")), (self.ed_pw2, _("Ripeti la password"))):
            e.setEchoMode(QLineEdit.Password); e.setPlaceholderText(ph)
            e.textChanged.connect(self._aggiorna_spazio)
        self.ck_cifra.toggled.connect(lambda on: (self.ed_pw1.setEnabled(on), self.ed_pw2.setEnabled(on),
                                                  self._aggiorna_spazio()))
        riga_pw = QHBoxLayout(); riga_pw.addWidget(self.ed_pw1); riga_pw.addWidget(self.ed_pw2)
        rv.addWidget(self.ck_cifra); rv.addLayout(riga_pw)
        rv.addWidget(etichetta(_("Cifratura AES-256: senza la password nessuno può leggere i file né vederne "
                               "i nomi. Se la password viene persa, i dati non sono recuperabili."), "nota"))
        p.lay.addWidget(riq)
        p.lay.addWidget(etichetta(_("Prima di continuare chiudi browser, programma di posta e Outlook: "
                                  "così i loro dati vengono copiati in modo coerente."), "nota"))
        p.lay.addStretch()
        indietro, via = pulsante(_("Indietro")), pulsante(_("Avanti"), True)
        indietro.clicked.connect(lambda: self.vai(self.p_scelta_exp))
        via.clicked.connect(self._anteprima_esportazione)
        self.btn_via = via
        p.pulsanti.addWidget(indietro); p.pulsanti.addStretch(); p.pulsanti.addWidget(via)
        p.chiudi()
        return p

    def _scegli_dest(self):
        d = QFileDialog.getExistingDirectory(self, _("Scegli dove salvare il pacchetto"))
        if d:
            self.ed_dest.setText(d)

    def _aggiorna_spazio(self):
        tot = self.albero_exp.totale() * motore.MARGINE
        d = Path(self.ed_dest.text()) if self.ed_dest.text() else None
        if not d or not d.is_dir():
            self.lbl_spazio.setText(_(f"Spazio necessario: <b>{formato_byte(tot)}</b>"))
            self.btn_via.setEnabled(False)
            return
        libero = motore.spazio_libero(d)
        ok = libero >= tot
        colore = "#1f8a4c" if ok else "#c0392b"
        self.lbl_spazio.setText(_(f"Spazio necessario: <b>{formato_byte(tot)}</b> · libero: "
                                f"<b style='color:{colore}'>{formato_byte(libero)}</b>")
                                + ("" if ok else _(" — non basta: scegli un altro disco o togli qualcosa")))
        pw_ok = True
        if self.ck_cifra.isChecked():
            a, b = self.ed_pw1.text(), self.ed_pw2.text()
            if len(a) < LUNGHEZZA_MINIMA:
                pw_ok = False
            elif a != b:
                pw_ok = False
                self.lbl_spazio.setText(self.lbl_spazio.text() + _("<br><span style='color:#c0392b'>"
                                        "Le due password non coincidono</span>"))
        self.btn_via.setEnabled(ok and pw_ok)

    def _password_export(self):
        return self.ed_pw1.text() if self.ck_cifra.isChecked() else None

    def _anteprima_esportazione(self):
        sez = motore.anteprima_esportazione(self.sorgente, self.albero_exp.scelte(), Path(self.ed_dest.text()),
                                            bool(self._password_export()), list(self.moduli.values()))
        self._mostra_anteprima(_("Anteprima: cosa verrà raccolto"), sez, None, _("Avvia esportazione"),
                               self.avvia_esportazione, self.p_dest)

    def avvia_esportazione(self):
        scelte = self.albero_exp.scelte()
        dest = Path(self.ed_dest.text())
        password = self._password_export()
        self.ctx = Contesto()
        self._mostra_avanzamento(_("Raccolta dei dati…"), _(f"Salvataggio in {dest}")
                                 + (_(" · cifrato") if password else ""))

        def fn(cb):
            self.ctx._cb = cb
            return motore.esporta(self.sorgente, scelte, dest, self.ctx, list(self.moduli.values()),
                                  password=password)
        self._avvia(fn, self._esportazione_finita)

    def _esportazione_finita(self, pkg):
        problemi = [e for e in self.ctx.esiti if e.livello in ("avviso", "errore")]
        testo = (_(f"Il pacchetto è in:\n{pkg.cartella}\n\nOra collega il disco al nuovo computer, "
                 f"avvia {NOME_APP} e scegli «Questo è il computer NUOVO»."))
        self.lbl_fine_exp.setText(testo)
        self.lista_fine_exp.clear()
        for e in problemi:
            self.lista_fine_exp.addItem(f"⚠ {e.modulo}: {e.testo}")
        self.lista_fine_exp.setVisible(bool(problemi))
        self._cartella_pkg = pkg.cartella
        self.btn_importa_ora.setVisible(self.sorgente.offline)
        self.vai(self.p_fine_exp)

    def _fine_esportazione(self):
        p = Pagina(_("Raccolta completata ✓"))
        self.lbl_fine_exp = etichetta("", "sottotitolo")
        p.lay.addWidget(self.lbl_fine_exp)
        self.lista_fine_exp = QListWidget()
        p.lay.addWidget(self.lista_fine_exp, 1)
        p.lay.addStretch()
        self.btn_importa_ora = pulsante(_("Importa subito su questo computer"))
        self.btn_importa_ora.clicked.connect(lambda: (self.carica_pacchetti(self._cartella_pkg), self._apri_pkg()))
        p.pulsanti.addWidget(self.btn_importa_ora)
        apri, esci = pulsante(_("Apri cartella")), pulsante(_("Fine"), True)
        apri.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._cartella_pkg))))
        esci.clicked.connect(self.close)
        p.pulsanti.addWidget(apri); p.pulsanti.addStretch(); p.pulsanti.addWidget(esci)
        p.chiudi()
        return p

    # ---- anteprima (esportazione e importazione) ------------------------------
    def _anteprima(self):
        p = Pagina(_("Anteprima"), _("Controlla prima di partire: finché non confermi non viene fatto nulla."))
        self.albero_ant = QTreeWidget()
        self.albero_ant.setHeaderHidden(True)
        self.albero_ant.setWordWrap(True)
        p.lay.addWidget(self.albero_ant, 3)
        self.lbl_ant_prog = etichetta(_("<b>Programmi</b> — spunta quelli da installare automaticamente "
                                      "durante l'importazione:"))
        self.lbl_ant_prog.setTextFormat(Qt.RichText)
        p.lay.addWidget(self.lbl_ant_prog)
        self.lista_ant_prog = QListWidget()
        p.lay.addWidget(self.lista_ant_prog, 2)
        self.lbl_ant_gestore = etichetta("", "nota")
        p.lay.addWidget(self.lbl_ant_gestore)
        self.btn_ant_indietro, self.btn_ant_via = pulsante(_("Indietro")), pulsante(_("Avvia"), True)
        self.btn_ant_indietro.clicked.connect(lambda: self.vai(self._ant_indietro))
        self.btn_ant_via.clicked.connect(lambda: self._ant_azione())
        p.pulsanti.addWidget(self.btn_ant_indietro); p.pulsanti.addStretch(); p.pulsanti.addWidget(self.btn_ant_via)
        p.chiudi()
        return p

    def _mostra_anteprima(self, titolo, sezioni, proposte, testo_via, azione, indietro):
        self.p_anteprima.titolo.setText(titolo)
        self._ant_azione, self._ant_indietro = azione, indietro
        self.btn_ant_via.setText(testo_via)
        self.albero_ant.clear()
        for nome, righe in sezioni:
            top = QTreeWidgetItem([nome])
            f = top.font(0); f.setBold(True); top.setFont(0, f)
            self.albero_ant.addTopLevelItem(top)
            for r in righe:
                it = QTreeWidgetItem([r])
                it.setToolTip(0, r)
                top.addChild(it)
            top.setExpanded(True)
        self.lista_ant_prog.clear()
        mostra = proposte is not None and any(not p["installato"] for p in proposte)
        self.lbl_ant_prog.setVisible(mostra); self.lista_ant_prog.setVisible(mostra)
        self.lbl_ant_gestore.setText("")
        if mostra:
            ok, info = mod_app.gestore_disponibile(self.profilo.os)
            if not self.profilo.reale:
                ok = True
            for pr in proposte:
                if pr["installato"]:
                    continue
                auto = mod_app.comando(pr, self.profilo.os) is not None
                testo = (_(f"{pr['consigliato']}   (come sul vecchio computer)")
                         if pr["consigliato"].lower() in pr["origine"].lower()
                         else _(f"{pr['consigliato']}   (al posto di: {pr['origine']})"))
                if not auto:
                    testo += _("   — da installare a mano")
                it = QListWidgetItem(testo)
                it.setToolTip(pr["nota"] or "")
                it.setData(Qt.UserRole, pr)
                if auto and ok:
                    it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                    it.setCheckState(Qt.Checked if not pr["id"].startswith("winget:") else Qt.Unchecked)
                self.lista_ant_prog.addItem(it)
            if not ok:
                self.lbl_ant_gestore.setText(info + _(" Senza, i programmi andranno installati a mano "
                                             "(l'elenco sarà nel report)."))
        self.vai(self.p_anteprima)

    def _programmi_spuntati(self) -> set[str]:
        out = set()
        for i in range(self.lista_ant_prog.count()):
            it = self.lista_ant_prog.item(i)
            if it.flags() & Qt.ItemIsUserCheckable and it.checkState() == Qt.Checked:
                out.add(it.data(Qt.UserRole)["id"])
        return out

    # ---- avanzamento --------------------------------------------------------
    def _avanzamento(self):
        p = Pagina("")
        self.barra = QProgressBar()
        self.barra.setTextVisible(False)
        self.lbl_avanz = etichetta("", "nota", a_capo=False)
        self.lbl_avanz.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        p.lay.addSpacing(30)
        p.lay.addWidget(self.barra)
        p.lay.addWidget(self.lbl_avanz)
        p.lay.addStretch()
        self.btn_annulla = pulsante(_("Annulla"))
        self.btn_annulla.clicked.connect(self._annulla)
        p.pulsanti.addStretch(); p.pulsanti.addWidget(self.btn_annulla)
        p.chiudi()
        return p

    def _mostra_avanzamento(self, titolo, sotto, annullabile=True):
        self.p_avanz.titolo.setText(titolo)
        self.p_avanz.sotto.setText(sotto)
        self.barra.setRange(0, 0)
        self.lbl_avanz.setText("")
        self.btn_annulla.setVisible(annullabile)
        self.btn_annulla.setEnabled(True)
        self._t0 = time.monotonic()
        self.vai(self.p_avanz)

    def _progresso(self, fatti, totale, msg):
        if totale:
            self.barra.setRange(0, 1000)
            self.barra.setValue(int(fatti * 1000 / max(totale, 1)))
            trascorso = time.monotonic() - self._t0
            resto = ""
            if fatti and trascorso > 5 and totale > fatti:
                sec = trascorso * (totale - fatti) / fatti
                resto = _(f" · circa {int(sec // 60)} min rimanenti") if sec >= 60 else _(" · meno di un minuto")
            self.lbl_avanz.setText(_(f"{formato_byte(fatti)} di {formato_byte(totale)}{resto}   {msg}"))
        else:
            self.lbl_avanz.setText(msg)

    def _avvia(self, fn, al_termine):
        self.lavoro = Lavoro(fn)
        if self.ctx:
            self.ctx.chiedi = self.lavoro.chiedi
        self.lavoro.domanda.connect(self._chiedi_errore)
        self.lavoro.progresso.connect(self._progresso)
        self.lavoro.finito.connect(al_termine)
        self.lavoro.errore.connect(self._errore)
        self.lavoro.start()

    def _chiedi_errore(self, nome: str, messaggio: str):
        """Popup per l'operatore quando un file non si riesce a copiare."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle(_("Impossibile copiare un file"))
        box.setText(f"<b>{Path(nome).name or nome}</b>")
        box.setInformativeText(f"{messaggio}\n\nPercorso: {nome}")
        b_rip = box.addButton(_("Riprova"), QMessageBox.AcceptRole)
        b_ign = box.addButton(_("Ignora"), QMessageBox.AcceptRole)
        b_tut = box.addButton(_("Ignora tutti"), QMessageBox.AcceptRole)
        b_ann = box.addButton(_("Annulla operazione"), QMessageBox.RejectRole)
        box.setDefaultButton(b_ign)
        box.setEscapeButton(b_ign)
        box.setToolTip(_("«Ignora tutti» salta senza chiedere anche i prossimi file con errori; "
                       "l'elenco completo sarà nel report."))
        box.exec()
        scelta = {b_rip: RIPROVA, b_ign: IGNORA, b_tut: IGNORA_TUTTI}.get(box.clickedButton(), ANNULLA)
        if scelta == ANNULLA and QMessageBox.question(
                self, NOME_APP, _("Vuoi davvero interrompere? Quanto già copiato resta al suo posto.")) != QMessageBox.Yes:
            scelta = IGNORA
        self.lavoro.rispondi(scelta)

    def _annulla(self):
        if self.ctx and QMessageBox.question(self, _("Annullare?"), _("Vuoi interrompere l'operazione? "
                                             "Quanto già copiato resta al suo posto.")) == QMessageBox.Yes:
            self.ctx.annulla_evento.set()
            self.btn_annulla.setEnabled(False)

    def _errore(self, msg):
        if msg == "__annullato__":
            QMessageBox.information(self, NOME_APP, _("Operazione annullata."))
        else:
            QMessageBox.warning(self, NOME_APP, _(msg))
        self.vai(self.p_benvenuto)

    # ---- 5. scelta pacchetto ------------------------------------------------
    def _scelta_pacchetto(self):
        p = Pagina(_("Dove si trova il pacchetto?"),
                   _("Collega il disco esterno e scegli la cartella del pacchetto (o la radice del disco)."))
        riga = QHBoxLayout()
        self.ed_pkg = QLineEdit()
        self.ed_pkg.setReadOnly(True)
        sfoglia = pulsante(_("Sfoglia…"))
        sfoglia.clicked.connect(self._scegli_pkg)
        riga.addWidget(self.ed_pkg, 1); riga.addWidget(sfoglia)
        p.lay.addLayout(riga)
        self.lista_pkg = QListWidget()
        self.lista_pkg.currentItemChanged.connect(self._pkg_selezionato)
        p.lay.addWidget(self.lista_pkg, 1)
        self.lbl_pkg = etichetta("", "sottotitolo")
        self.lbl_pkg.setTextFormat(Qt.RichText)
        p.lay.addWidget(self.lbl_pkg)
        indietro, avanti = pulsante(_("Indietro")), pulsante(_("Avanti"), True)
        indietro.clicked.connect(lambda: self.vai(self.p_benvenuto))
        avanti.clicked.connect(self._apri_pkg)
        avanti.setEnabled(False)
        self.btn_avanti_pkg = avanti
        p.pulsanti.addWidget(indietro); p.pulsanti.addStretch(); p.pulsanti.addWidget(avanti)
        p.chiudi()
        return p

    def _scegli_pkg(self):
        d = QFileDialog.getExistingDirectory(self, _("Scegli il disco o la cartella del pacchetto"))
        if d:
            self.carica_pacchetti(Path(d))

    def carica_pacchetti(self, d: Path):
        self.ed_pkg.setText(str(d))
        self.lista_pkg.clear()
        for c in Pacchetto.cerca(d):
            try:
                pk = Pacchetto.apri(c)
            except ErrorePacchetto:
                continue
            o = pk.manifest["origine"]
            it = QListWidgetItem(f"{o.get('computer') or 'PC'}  ·  {o.get('nome_os', '')}  ·  "
                                 f"{pk.manifest['creato'].replace('T', ' ')}"
                                 + (_("  ·  🔒 cifrato") if pk.cifrato else "")
                                 + ("" if pk.manifest.get("completo") else _("  ·  ⚠ incompleto")))
            it.setData(Qt.UserRole, pk)
            self.lista_pkg.addItem(it)
        if self.lista_pkg.count():
            self.lista_pkg.setCurrentRow(0)
        else:
            self.lbl_pkg.setText(_("Nessun pacchetto Universal Migration Tool trovato qui."))
            self.btn_avanti_pkg.setEnabled(False)

    def _pkg_selezionato(self, it, _prec=None):
        self.btn_avanti_pkg.setEnabled(it is not None)
        if it:
            pk = it.data(Qt.UserRole)
            o = pk.manifest["origine"]
            self.lbl_pkg.setText(f"Da <b>{o.get('nome_os')}</b> ({o.get('utente', '')}) a "
                                 f"<b>{NOMI_OS[self.profilo.os]}</b> ({self.profilo.utente})")

    def _apri_pkg(self):
        it = self.lista_pkg.currentItem()
        if not it:
            return
        self.pkg = it.data(Qt.UserRole)
        while self.pkg.bloccato:
            pw, ok = QInputDialog.getText(self, _("Pacchetto protetto"),
                                          _("Questo pacchetto è cifrato. Inserisci la password:"),
                                          QLineEdit.Password)
            if not ok:
                return
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                self.pkg.sblocca(pw)
            except PasswordErrata:
                QMessageBox.warning(self, NOME_APP, _("Password errata."))
            except Exception as e:
                QMessageBox.warning(self, NOME_APP, _(f"Impossibile aprire il pacchetto: {e}"))
                return
            finally:
                QApplication.restoreOverrideCursor()
        self.albero_imp.carica(self.moduli, motore.contenuto(self.pkg, list(self.moduli.values())),
                               predefiniti=False)
        self.vai(self.p_scelta_imp)

    # ---- 6. scelta importazione --------------------------------------------
    def _scelta_importazione(self):
        p = Pagina(_("Cosa vuoi importare su questo computer?"),
                   _("Nessun file esistente viene sovrascritto: in caso di nomi uguali la copia "
                   "migrata viene rinominata."))
        self.albero_imp = AlberoScelte()
        p.lay.addWidget(self.albero_imp, 1)
        riquadro = QFrame(); riquadro.setObjectName("riquadro")
        rl = QHBoxLayout(riquadro)
        rl.addWidget(etichetta(_("File personali:"), a_capo=False))
        self.rb_unisci = QRadioButton(_("Unisci nelle cartelle (Documenti, Immagini…)"))
        self.rb_sotto = QRadioButton(_("Metti in una sottocartella «Dal vecchio PC»"))
        self.rb_unisci.setChecked(True)
        g = QButtonGroup(self); g.addButton(self.rb_unisci); g.addButton(self.rb_sotto)
        rl.addWidget(self.rb_unisci); rl.addWidget(self.rb_sotto); rl.addStretch()
        p.lay.addWidget(riquadro)
        indietro, via = pulsante(_("Indietro")), pulsante(_("Avanti"), True)
        indietro.clicked.connect(lambda: self.vai(self.p_pkg))
        via.clicked.connect(self._anteprima_importazione)
        p.pulsanti.addWidget(indietro); p.pulsanti.addStretch(); p.pulsanti.addWidget(via)
        p.chiudi()
        return p

    def _scelte_import(self):
        scelte = {m: {e.id for e in els} for m, els in self.albero_imp.scelte().items()}
        opz = {"sottocartella": _("Dal vecchio PC") if self.rb_sotto.isChecked() else None}
        return scelte, opz

    def _anteprima_importazione(self):
        scelte, opz = self._scelte_import()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            sez, proposte = motore.anteprima_importazione(self.profilo, self.pkg, scelte, opz,
                                                          list(self.moduli.values()))
        finally:
            QApplication.restoreOverrideCursor()
        self._mostra_anteprima(_("Anteprima: cosa verrà fatto su questo computer"), sez, proposte,
                               _("Avvia importazione"), self.avvia_importazione, self.p_scelta_imp)

    def avvia_importazione(self):
        scelte, opz = self._scelte_import()
        opz["installa"] = self._programmi_spuntati()
        self.ctx = Contesto()
        self._mostra_avanzamento(_("Importazione in corso…"), _("Copio i dati sul nuovo computer."))

        def fn(cb):
            self.ctx._cb = cb
            return motore.importa(self.profilo, self.pkg, scelte, self.ctx, opz,
                                  list(self.moduli.values()))
        self._avvia(fn, self._importazione_finita)

    # ---- 7. fine importazione ----------------------------------------------
    def _fine_importazione(self):
        p = Pagina(_("Importazione completata ✓"))
        self.lbl_fine_imp = etichetta("", "sottotitolo")
        p.lay.addWidget(self.lbl_fine_imp)
        self.lbl_prog = etichetta(_("<b>Programmi da installare</b> — spunta quelli che vuoi installare adesso:"))
        self.lbl_prog.setTextFormat(Qt.RichText)
        p.lay.addWidget(self.lbl_prog)
        self.lista_prog = QListWidget()
        p.lay.addWidget(self.lista_prog, 1)
        self.lbl_gestore = etichetta("", "nota")
        p.lay.addWidget(self.lbl_gestore)
        self.btn_associa = pulsante(_("Associa il profilo a un account…"), True)
        self.btn_associa.clicked.connect(lambda: self.dominio and self.dominio.apri(self.ctx.profili_da_associare))
        p.pulsanti.addWidget(self.btn_associa)
        report = pulsante(_("Apri il report"))
        self.btn_installa = pulsante(_("Installa selezionati"))
        fine = pulsante(_("Fine"), True)
        report.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._report))))
        self.btn_installa.clicked.connect(self._installa)
        fine.clicked.connect(self.close)
        p.pulsanti.addWidget(report); p.pulsanti.addStretch()
        p.pulsanti.addWidget(self.btn_installa); p.pulsanti.addWidget(fine)
        p.chiudi()
        return p

    def _importazione_finita(self, report_path):
        self._report = report_path
        c = {k: sum(1 for e in self.ctx.esiti if e.livello == k) for k in ("ok", "avviso", "errore", "azione")}
        self.lbl_fine_imp.setText(
            _(f"{c['ok']} operazioni riuscite · {c['avviso']} avvisi · {c['errore']} errori · "
            f"{c['azione']} cose da fare.\nIl report completo è sulla Scrivania: «{report_path.name}»."))
        self.btn_associa.setVisible(bool(self.ctx.profili_da_associare and self.dominio))
        self.lista_prog.clear()
        ok, info = mod_app.gestore_disponibile(self.profilo.os)
        da_fare = [p for p in self.ctx.programmi if not p["installato"]]
        for pr in da_fare:
            auto = mod_app.comando(pr, self.profilo.os) is not None
            if pr["consigliato"].lower() in pr["origine"].lower():
                testo = _(f"{pr['consigliato']}   (come sul vecchio computer)")
            else:
                testo = _(f"{pr['consigliato']}   (al posto di: {pr['origine']})")
            if pr["nota"]:
                testo += f"\n    {pr['nota']}"
            if not auto:
                testo += _("\n    Installazione manuale") + (f": {pr['dest']['url']}" if pr["dest"].get("url") else "")
            it = QListWidgetItem(testo)
            it.setData(Qt.UserRole, pr)
            if auto and ok:
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(Qt.Unchecked)
            self.lista_prog.addItem(it)
        visibile = bool(da_fare)
        self.lbl_prog.setVisible(visibile); self.lista_prog.setVisible(visibile)
        self.btn_installa.setVisible(visibile and ok)
        self.lbl_gestore.setText("" if ok else info)
        self.vai(self.p_fine_imp)

    def _installa(self):
        voci = [self.lista_prog.item(i) for i in range(self.lista_prog.count())]
        scelte = [it for it in voci if it.flags() & Qt.ItemIsUserCheckable and it.checkState() == Qt.Checked]
        if not scelte:
            return
        os_dest = self.profilo.os
        self.btn_installa.setEnabled(False)

        coppie = [(it, it.data(Qt.UserRole)) for it in scelte]

        def fn(cb):
            mod_app.prepara_gestore(os_dest)
            esiti = []
            for i, (it, pr) in enumerate(coppie):
                cb(i, len(scelte), _(f"Installo {pr['consigliato']}…"))
                esiti.append((it, *mod_app.installa(pr, os_dest)))
            return esiti

        def fatto(esiti):
            for it, ok, log in esiti:
                it.setText(("✓ " if ok else "✗ ") + it.text().lstrip("✓✗ "))
                it.setToolTip(log)
                if ok:
                    it.setCheckState(Qt.Unchecked)
            self.btn_installa.setEnabled(True)
            self.lbl_gestore.setText(_("Installazione terminata. Passa il mouse su ✗ per vedere l'errore."))
        self.lavoro = Lavoro(fn)
        self.lavoro.progresso.connect(lambda f, t, m: self.lbl_gestore.setText(m))
        self.lavoro.finito.connect(fatto)
        self.lavoro.errore.connect(lambda m: (self.lbl_gestore.setText(m), self.btn_installa.setEnabled(True)))
        self.lavoro.start()

    def closeEvent(self, ev):
        if self.lavoro and self.lavoro.isRunning():
            if QMessageBox.question(self, NOME_APP, _("Un'operazione è in corso. Vuoi interromperla e uscire?")) \
                    != QMessageBox.Yes:
                ev.ignore()
                return
            if self.ctx:
                self.ctx.annulla_evento.set()
            self.lavoro.rispondi(ANNULLA)          # sblocca un'eventuale domanda in attesa
            self.lavoro.wait(5000)
        ev.accept()


def avvia(profilo: Profilo | None = None, dominio: bool = False) -> int:
    from . import registro
    registro.avvia()
    registro.info(f"Avvio {NOME_APP} {__version__}")
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName(NOME_APP)
    f = app.font(); f.setPointSize(max(f.pointSize(), 10)); app.setFont(f)
    app.setStyle("Fusion")             # aspetto identico su Windows, macOS e Linux
    app.setStyleSheet(foglio_di_stile())
    w = Finestra(profilo)
    w.show()
    from PySide6.QtCore import QTimer
    QTimer.singleShot(300, w.controlli_avvio)
    if dominio and w.dominio:
        w.dominio.apri()
    return app.exec()
