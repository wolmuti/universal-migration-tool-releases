"""Finestre della versione beta: condizioni d'uso (al primo avvio) e assistenza/feedback."""
from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextBrowser, QCheckBox,
                               QPushButton, QComboBox, QPlainTextEdit, QLineEdit, QFormLayout,
                               QMessageBox, QApplication, QFileDialog)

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
                                  "disattivare dal menu «?»)"))
        nota = QLabel(_("A ogni installazione o aggiornamento viene inviato un messaggio anonimo per le "
                        "statistiche (versione, sistema, lingua, paese impostato; nessun dato personale né "
                        "indirizzo IP). Si disattiva dal menu «?»."))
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


class DialogoFeedback(QDialog):
    """Assistenza e feedback: problemi, opinioni e idee a support@wolmuti.com."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Assistenza e feedback"))
        self.resize(620, 560)
        v = QVBoxLayout(self)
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
        self.ck_log.setChecked(True)
        f.addRow(_("Tipo:"), self.tipo)
        f.addRow(_("Messaggio:"), self.messaggio)
        f.addRow(_("Nome:"), self.nome)
        f.addRow(_("Email:"), self.email)
        v.addLayout(f, 1)
        v.addWidget(self.ck_log)
        self.errore = QLabel("")
        self.errore.setStyleSheet("color:#c0392b")
        self.errore.setWordWrap(True)
        v.addWidget(self.errore)
        b = QHBoxLayout()
        email = QPushButton(_("Scrivi via email"))
        salva = QPushButton(_("Salva come file"))
        annulla = QPushButton(_("Annulla"))
        invia = QPushButton(_("Invia"))
        invia.setObjectName("primario")
        email.clicked.connect(self._email)
        salva.clicked.connect(self._salva)
        annulla.clicked.connect(self.reject)
        invia.clicked.connect(self._invia)
        for w in (email, salva):
            b.addWidget(w)
        b.addStretch()
        b.addWidget(annulla)
        b.addWidget(invia)
        v.addLayout(b)

    def _dati(self):
        return (self.tipo.currentData(), self.messaggio.toPlainText(), self.nome.text().strip(),
                self.email.text().strip())

    def _valido(self) -> bool:
        if len(self.messaggio.toPlainText().strip()) < 5:
            self.errore.setText(_("Scrivi almeno qualche parola."))
            return False
        self.errore.setText("")
        return True

    def _invia(self):
        if not self._valido():
            return
        tipo, msg, nome, email = self._dati()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            n = wolmuti.invia_segnalazione(tipo, msg, nome, email, self.ck_log.isChecked())
        except Exception:
            QApplication.restoreOverrideCursor()
            self.errore.setText(_("Invio non riuscito (connessione a Internet?). Usa «Scrivi via email» "
                                  "oppure «Salva come file» e inviacelo a support@wolmuti.com."))
            return
        QApplication.restoreOverrideCursor()
        QMessageBox.information(self, NOME_APP, _(f"Grazie! La segnalazione n. {n} è arrivata a wolmuti. "
                                                  "Se hai lasciato l'email ti risponderemo lì."))
        self.accept()

    def _email(self):
        if self._valido():
            QDesktopServices.openUrl(QUrl(wolmuti.mailto_segnalazione(*self._dati())))

    def _salva(self):
        if not self._valido():
            return
        r = wolmuti.componi_segnalazione(*self._dati(), includi_log=self.ck_log.isChecked())
        p, _f = QFileDialog.getSaveFileName(self, _("Salva la segnalazione"), "segnalazione-umt.txt", "*.txt")
        if p:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(r["oggetto"] + "\n\n" + r["testo"])
