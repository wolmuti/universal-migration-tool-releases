"""Finestre della versione beta: condizioni d'uso (al primo avvio) e assistenza/feedback."""
from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextBrowser, QCheckBox,
                               QPushButton, QComboBox, QPlainTextEdit, QLineEdit, QFormLayout,
                               QMessageBox, QApplication, QFileDialog, QWidget, QTabWidget)
from pathlib import Path

from . import NOME_APP, wolmuti
from .i18n import _


class DialogoCondizioni(QDialog):
    """Condizioni della beta: si accettano al primo avvio (con approvazione specifica
    delle clausole ex artt. 1341-1342 c.c.), altrimenti il programma si chiude."""

    def __init__(self, parent=None, sola_lettura: bool = False):
        super().__init__(parent)
        self.setWindowTitle(_(f"{NOME_APP} BETA – condizioni d'uso"))
        self.resize(760, 620)
        v = QVBoxLayout(self)
        titolo = QLabel(_("<b>Prima di iniziare</b>: questa è una versione BETA. Leggi le condizioni, in "
                          "particolare l'esclusione di responsabilità e l'obbligo di fare un backup."))
        titolo.setWordWrap(True)
        v.addWidget(titolo)
        testo = QTextBrowser()
        testo.setPlainText(wolmuti.testo_condizioni())
        v.addWidget(testo, 1)
        self.ck_accetto = QCheckBox(_("Ho letto e accetto le condizioni d'uso della versione beta"))
        self.ck_clausole = QCheckBox(_("Approvo specificamente le clausole 3, 4, 5, 6, 7, 8, 11, 12 e 13 "
                                       "(artt. 1341 e 1342 del Codice Civile)"))
        self.ck_uso = QCheckBox(_("Facoltativo: invia statistiche d'uso giornaliere anonime (si possono "
                                  "disattivare in Impostazioni)"))
        nota = QLabel(_("A ogni installazione o aggiornamento viene inviato un messaggio anonimo per le "
                        "statistiche (versione, sistema, lingua, paese impostato; nessun dato personale né "
                        "indirizzo IP). Si disattiva in Impostazioni › Privacy."))
        nota.setWordWrap(True)
        nota.setObjectName("nota")
        bottoni = QHBoxLayout()
        if sola_lettura:
            chiudi = QPushButton(_("Chiudi"))
            chiudi.clicked.connect(self.accept)
            bottoni.addStretch()
            bottoni.addWidget(chiudi)
        else:
            for c in (self.ck_accetto, self.ck_clausole, self.ck_uso):
                v.addWidget(c)
            v.addWidget(nota)
            no = QPushButton(_("Rifiuta ed esci"))
            self.si = QPushButton(_("Accetta e continua"))
            self.si.setObjectName("primario")
            self.si.setEnabled(False)
            no.clicked.connect(self.reject)
            self.si.clicked.connect(self.accept)
            for c in (self.ck_accetto, self.ck_clausole):
                c.toggled.connect(lambda *_a: self.si.setEnabled(self.ck_accetto.isChecked()
                                                                and self.ck_clausole.isChecked()))
            bottoni.addWidget(no)
            bottoni.addStretch()
            bottoni.addWidget(self.si)
        v.addLayout(bottoni)


class ModuloFeedback(QWidget):
    """Assistenza e feedback: problemi, opinioni e idee a support@wolmuti.com.
    L'utente vede sempre che cosa invia («Vedi che cosa invio»)."""

    def __init__(self, parent=None, al_termine=None):
        super().__init__(parent)
        self._al_termine = al_termine
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        intro = QLabel(_("Il programma è in versione BETA: ogni segnalazione ci aiuta a migliorarlo. "
                         "Scrivici problemi, errori, opinioni o idee: arrivano al team wolmuti "
                         "(support@wolmuti.com)."))
        intro.setWordWrap(True)
        v.addWidget(intro)
        f = QFormLayout()
        self.tipo = QComboBox()
        for codice, nome in (("problema", _("Problema o errore")), ("feedback", _("Opinione")),
                             ("idea", _("Idea o richiesta"))):
            self.tipo.addItem(nome, codice)
        self.messaggio = QPlainTextEdit()
        self.messaggio.setPlaceholderText(_("Cosa è successo? Cosa stavi facendo? (per un problema: "
                                            "sistema di partenza e di arrivo, passo in cui si è fermato)"))
        self.nome = QLineEdit()
        self.email = QLineEdit()
        self.email.setPlaceholderText(_("facoltativa, per ricevere una risposta"))
        self.ck_log = QCheckBox(_("Allega il registro degli errori del programma (non contiene i tuoi file)"))
        self.ck_log.setChecked(False)          # si allega solo se l'utente lo sceglie
        f.addRow(_("Tipo:"), self.tipo)
        f.addRow(_("Messaggio:"), self.messaggio)
        f.addRow(_("Nome:"), self.nome)
        f.addRow(_("Email:"), self.email)
        v.addLayout(f, 1)
        v.addWidget(self.ck_log)
        self.errore = QLabel("")
        self.errore.setObjectName("errore")
        self.errore.setWordWrap(True)
        self.errore.hide()
        v.addWidget(self.errore)
        b = QHBoxLayout()
        vedi = QPushButton(_("Vedi che cosa invio"))
        email = QPushButton(_("Scrivi via email"))
        salva = QPushButton(_("Salva come file"))
        self.btn_invia = QPushButton(_("Invia"))
        self.btn_invia.setObjectName("primario")
        vedi.clicked.connect(self._vedi)
        email.clicked.connect(self._email)
        salva.clicked.connect(self._salva)
        self.btn_invia.clicked.connect(self._invia)
        b.addWidget(vedi)
        b.addStretch()
        b.addWidget(self.btn_invia)
        v.addLayout(b)
        b2 = QHBoxLayout()
        b2.addWidget(email); b2.addWidget(salva); b2.addStretch()
        v.addLayout(b2)

    def _dati(self):
        return (self.tipo.currentData(), self.messaggio.toPlainText(), self.nome.text().strip(),
                self.email.text().strip())

    def _mostra_errore(self, testo: str):
        self.errore.setText(testo)
        self.errore.setVisible(bool(testo))

    def _valido(self) -> bool:
        if len(self.messaggio.toPlainText().strip()) < 5:
            self._mostra_errore(_("Manca il messaggio. Scrivi almeno qualche parola e riprova."))
            return False
        self._mostra_errore("")
        return True

    def anteprima(self) -> str:
        r = wolmuti.componi_segnalazione(*self._dati(), includi_log=self.ck_log.isChecked())
        return r["oggetto"] + "\n\n" + r["testo"]

    def _vedi(self):
        d = QDialog(self)
        d.setWindowTitle(_("Che cosa viene inviato"))
        d.resize(640, 520)
        lv = QVBoxLayout(d)
        lv.addWidget(QLabel(_("Questo è tutto ciò che arriva a wolmuti se premi «Invia»:")))
        t = QPlainTextEdit(self.anteprima())
        t.setReadOnly(True)
        lv.addWidget(t, 1)
        ok = QPushButton(_("Chiudi"))
        ok.clicked.connect(d.accept)
        lv.addWidget(ok)
        d.exec()

    def _invia(self):
        if not self._valido():
            return
        tipo, msg, nome, email = self._dati()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            n = wolmuti.invia_segnalazione(tipo, msg, nome, email, self.ck_log.isChecked())
        except Exception:
            QApplication.restoreOverrideCursor()
            self._mostra_errore(_("Invio non riuscito: forse manca Internet. Il messaggio non è andato perso: "
                                  "usa «Scrivi via email» oppure «Salva come file» e mandalo a support@wolmuti.com."))
            return
        QApplication.restoreOverrideCursor()
        QMessageBox.information(self, NOME_APP, _(f"Grazie! La segnalazione n. {n} è arrivata a wolmuti. "
                                                  "Se hai lasciato l'email ti risponderemo lì."))
        self.messaggio.clear()
        if self._al_termine:
            self._al_termine()

    def _email(self):
        if self._valido():
            QDesktopServices.openUrl(QUrl(wolmuti.mailto_segnalazione(*self._dati())))

    def _salva(self):
        if not self._valido():
            return
        p, _f = QFileDialog.getSaveFileName(self, _("Salva la segnalazione"), "segnalazione-wolmuti.txt", "*.txt")
        if p:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(self.anteprima())


class DialogoFeedback(QDialog):
    """Il modulo di assistenza in una finestra a parte."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Assistenza e feedback"))
        self.resize(640, 580)
        v = QVBoxLayout(self)
        self.modulo = ModuloFeedback(self, al_termine=self.accept)
        v.addWidget(self.modulo)
        # compatibilità con chi usa i campi direttamente
        self.messaggio, self.ck_log, self.tipo = self.modulo.messaggio, self.modulo.ck_log, self.modulo.tipo


class DialogoLicenze(QDialog):
    """Licenza del programma, condizioni della beta e componenti di altri (policy 24)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Licenza e componenti"))
        self.resize(760, 600)
        v = QVBoxLayout(self)
        schede = QTabWidget()
        base = Path(__file__).resolve().parent / "dati" / "legale"
        for titolo, testo in ((_("Componenti di altri"), (base / "THIRD-PARTY.txt")),
                              (_("Licenza GPL v3"), (base / "LICENSE-GPL3.txt")),
                              (_("Condizioni della beta"), None)):
            t = QTextBrowser()
            try:
                t.setPlainText(testo.read_text(encoding="utf-8") if testo else wolmuti.testo_condizioni())
            except OSError:
                t.setPlainText("")
            schede.addTab(t, titolo)
        v.addWidget(schede, 1)
        ok = QPushButton(_("Chiudi"))
        ok.setObjectName("primario")
        ok.clicked.connect(self.accept)
        r = QHBoxLayout(); r.addStretch(); r.addWidget(ok)
        v.addLayout(r)
