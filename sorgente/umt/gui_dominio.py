"""Pagine della procedura «Account e dominio» (solo Windows)."""
from __future__ import annotations
from .i18n import _

import threading

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QLineEdit, QComboBox, QCheckBox, QRadioButton,
    QButtonGroup, QFormLayout, QScrollArea, QFrame, QFileDialog, QMessageBox, QListWidget,
    QListWidgetItem, QInputDialog, QDialog, QDialogButtonBox, QApplication)

from . import NOME_APP
from .windows import dominio as D

ICONE = {"": "○", "in corso": "◐", "ok": "✓", "avviso": "⚠", "errore": "✗", "saltato": "–"}


class DialogoCredenziali(QDialog):
    """Chiede utente e password del dominio solo quando servono."""

    def __init__(self, parent, dominio: str, testo: str, utente_predefinito: str = ""):
        super().__init__(parent)
        self.setWindowTitle(_(f"Accesso al dominio {dominio}"))
        self.setMinimumWidth(420)
        v = QVBoxLayout(self)
        l = QLabel(testo); l.setWordWrap(True)
        v.addWidget(l)
        f = QFormLayout()
        self.utente = QLineEdit(utente_predefinito)
        self.utente.setPlaceholderText(_("es. administrator"))
        self.password = QLineEdit(); self.password.setEchoMode(QLineEdit.Password)
        f.addRow(_("Utente:"), self.utente); f.addRow(_("Password:"), self.password)
        v.addLayout(f)
        self.errore = QLabel(""); self.errore.setStyleSheet("color:#c0392b"); self.errore.setWordWrap(True)
        v.addWidget(self.errore)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(_("Continua"))
        bb.button(QDialogButtonBox.Cancel).setText(_("Annulla"))
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)
        (self.password if utente_predefinito else self.utente).setFocus()


class PagineDominio:
    """Aggiunge alla finestra principale le pagine dominio; `f` è la Finestra."""

    def __init__(self, f, ps=None):
        from .gui import Pagina, pulsante, etichetta
        self.f, self.ps = f, ps or D.EsecutorePS()
        self.stato = D.StatoPC()
        self.profili: list[D.ProfiloWin] = []
        self._P, self._b, self._e = Pagina, pulsante, etichetta
        self.p_config = self._configurazione()
        self.p_piano = self._piano()
        self.p_esegui = self._esecuzione()
        for p in (self.p_config, self.p_piano, self.p_esegui):
            f.stack.addWidget(p)

    # ---------------------------------------------------------------------------
    def apri(self, extra: list | None = None):
        """extra: profili completi appena copiati da un altro PC, da associare a un account."""
        try:
            self.stato = D.leggi_stato(self.ps)
            self.profili = D.elenca_profili(self.ps)
            for e in reversed(extra or []):
                self.profili.insert(0, D.ProfiloWin(e.get("sid", ""), e["percorso"], False,
                                                    _(f"copiato da un altro PC: {e.get('account') or ''}")))
        except D.ErroreDominio as e:
            QMessageBox.warning(self.f, NOME_APP, _(str(e)))
            return
        s = self.stato
        testo = (_(f"Computer <b>{s.nome}</b> · attualmente in <b>{s.descrizione}</b> · "
                 f"connesso come <b>{s.utente}</b>"))
        if not s.admin:
            testo += (_("<br><span style='color:#c0392b'>Serve l'avvio come amministratore "
                      "per modificare dominio e profili.</span>"))
        self.lbl_stato.setText(testo)
        self.btn_admin.setVisible(not s.admin)
        self.cb_profilo.clear()
        self.cb_profilo.addItem(_("— nessuno: cambia solo il dominio —"), None)
        self.cb_sid_esistente.clear()
        self.cb_sid_esistente.addItem(_("— no, l'account non ha ancora mai fatto accesso —"), None)
        for p in self.profili:
            self.cb_profilo.addItem(p.etichetta, p)
            self.cb_sid_esistente.addItem(p.etichetta, p)
        # compilazione automatica: dominio dalla rete, profilo più probabile, nome utente
        if not self.ed_dom.text() and s.suffisso_dns and not s.in_dominio:
            self.ed_dom.setText(s.suffisso_dns)
        sug = self.profili[0] if extra else D.profilo_suggerito(self.profili, s)
        if sug:
            self.cb_profilo.setCurrentIndex(self.profili.index(sug) + 1)
        self._dest_modificato = False
        self._proponi_nome()
        if s.in_dominio:
            self.rb_esci.setEnabled(True)
        else:
            self.rb_esci.setEnabled(False)
        self._aggiorna_campi()
        self.f.vai(self.p_config)

    # ---- pagina 1: configurazione ---------------------------------------------------
    def _configurazione(self):
        p = self._P(_("Account e dominio di questo PC"),
                    _("Unisci il PC a un dominio e trasferisci il profilo dell'utente al nuovo account: "
                    "desktop, programmi, impostazioni e file restano come sono."))
        self.lbl_stato = self._e("", "sottotitolo")
        self.lbl_stato.setTextFormat(Qt.RichText)
        p.lay.addWidget(self.lbl_stato)
        self.btn_admin = self._b(_("Riavvia Wolmuti Migration Tool come amministratore"))
        self.btn_admin.clicked.connect(self._come_admin)
        p.lay.addWidget(self.btn_admin)

        area = QScrollArea(); area.setWidgetResizable(True); area.setFrameShape(QFrame.NoFrame)
        corpo = QWidget(); corpo.setObjectName("pagina")
        v = QVBoxLayout(corpo); v.setContentsMargins(0, 0, 8, 0)
        riq = QFrame(); riq.setObjectName("riquadro")
        rv = QVBoxLayout(riq)
        rv.addWidget(self._e(_("<b>Cosa vuoi fare?</b>")))
        self.rb_ad = QRadioButton(_("Unire il PC a un dominio Active Directory (anche cambio di dominio)"))
        self.rb_entra = QRadioButton(_("Unire il PC a Microsoft Entra ID (Microsoft 365)"))
        self.rb_esci = QRadioButton(_("Togliere il PC dal dominio (profilo di dominio → account locale)"))
        self.rb_prof = QRadioButton(_("Solo riassegnare un profilo a un altro account"))
        self.rb_loc = QRadioButton(_("Assegnare il profilo a un nuovo account locale"))
        self.gruppo = QButtonGroup(p)
        for i, rb in enumerate((self.rb_ad, self.rb_entra, self.rb_esci, self.rb_prof, self.rb_loc)):
            self.gruppo.addButton(rb, i)
            rv.addWidget(rb)
            rb.toggled.connect(self._aggiorna_campi)
        self.rb_ad.setChecked(True)
        v.addWidget(riq)

        self.form = QFormLayout()
        self.form.setLabelAlignment(Qt.AlignRight)
        def campo(seg=False, ph=""):
            e = QLineEdit(); e.setPlaceholderText(ph)
            if seg:
                e.setEchoMode(QLineEdit.Password)
            return e
        self.ed_dom = campo(ph=_("es. studio.local"))
        self.ed_ou = campo(ph=_("facoltativo, es. OU=Computer,DC=studio,DC=local"))
        self.ed_adm = campo(ph=_("es. STUDIO\\administrator"))
        self.ed_admpw = campo(True)
        self.ed_vadm = campo(ph=_("utente del dominio attuale (per uscirne in modo pulito)"))
        self.ed_vadmpw = campo(True)
        ppkg = QWidget(); hl = QHBoxLayout(ppkg); hl.setContentsMargins(0, 0, 0, 0)
        self.ed_ppkg = campo(ph=_("facoltativo: pacchetto di provisioning .ppkg"))
        b1, b2 = self._b(_("Sfoglia…")), self._b(_("Apri Impostazioni di Windows"))
        b1.clicked.connect(lambda: self.ed_ppkg.setText(
            QFileDialog.getOpenFileName(self.f, _("Pacchetto di provisioning"), "", "*.ppkg")[0] or self.ed_ppkg.text()))
        b2.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("ms-settings:workplace")))
        hl.addWidget(self.ed_ppkg, 1); hl.addWidget(b1); hl.addWidget(b2)
        self.w_ppkg = ppkg
        self.cb_profilo = QComboBox()
        self.ed_dest = campo(ph="")
        self.cb_sid_esistente = QComboBox()
        self.cb_sid_esistente.currentIndexChanged.connect(self._sid_da_profilo)
        self.ed_oid = campo(ph=_("Object ID dell'utente: portale Entra › Utenti › Panoramica"))
        self.ed_pwloc = campo(True)
        self.ck_locadm = QCheckBox(_("Il nuovo account locale è amministratore"))
        self.ck_disatt = QCheckBox(_("Disattiva il vecchio account locale")); self.ck_disatt.setChecked(True)
        self.ck_login = QCheckBox(_("Proponi il nuovo account nella schermata di accesso")); self.ck_login.setChecked(True)
        self.ck_rip = QCheckBox(_("Crea un punto di ripristino di Windows prima di iniziare")); self.ck_rip.setChecked(True)
        self.righe = {}
        for chiave, etich, w in [
            ("dom", _("Dominio:"), self.ed_dom),
            ("ppkg", "Entra ID:", self.w_ppkg),
            ("prof", _("Profilo da trasferire:"), self.cb_profilo),
            ("dest", _("Nuovo account:"), self.ed_dest),
            ("esist", _("Ha già fatto accesso?"), self.cb_sid_esistente),
            ("oid", "Object ID Entra:", self.ed_oid),
            ("pwloc", _("Password nuovo account:"), self.ed_pwloc), ("locadm", "", self.ck_locadm),
            ("btn_av", "", None),
            ("ou", _("Unità organizzativa:"), self.ed_ou),
            ("disatt", "", self.ck_disatt), ("login", "", self.ck_login), ("rip", "", self.ck_rip)]:
            if chiave == "btn_av":
                w = self.btn_avanzate = self._b(_("▸ Opzioni avanzate"))
                w.setCheckable(True); w.setFlat(True)
                w.setStyleSheet("QPushButton{border:none;background:transparent;color:palette(link);text-align:left;padding:4px 0}")
                w.toggled.connect(lambda on: (self.btn_avanzate.setText(("▾" if on else "▸") + _(" Opzioni avanzate")),
                                              self._aggiorna_campi()))
            self.form.addRow(etich, w)
            self.righe[chiave] = w
        self._dest_modificato = False
        self.ed_dest.textEdited.connect(lambda *_args: setattr(self, "_dest_modificato", True))
        self.cb_profilo.currentIndexChanged.connect(self._proponi_nome)
        self.cb_profilo.currentIndexChanged.connect(self._aggiorna_campi)
        v.addLayout(self.form)
        v.addStretch()
        area.setWidget(corpo)
        p.lay.addWidget(area, 1)

        indietro, ripr, avanti = self._b(_("Indietro")), self._b(_("Annulla una migrazione precedente…")), self._b(_("Avanti"), True)
        indietro.clicked.connect(lambda: self.f.vai(self.f.p_benvenuto))
        ripr.clicked.connect(self._ripristino)
        avanti.clicked.connect(self._mostra_piano)
        p.pulsanti.addWidget(indietro); p.pulsanti.addWidget(ripr)
        p.pulsanti.addStretch(); p.pulsanti.addWidget(avanti)
        p.chiudi()
        return p

    def _op(self) -> str:
        return [D.AD, D.ENTRA, D.ESCI, D.SOLO_PROFILO, D.LOCALE][max(self.gruppo.checkedId(), 0)]

    def _vis(self, chiave, si):
        self.form.setRowVisible(self.righe[chiave], si)

    def _aggiorna_campi(self, *_args):
        if not hasattr(self, "righe"):          # durante la costruzione della pagina
            return
        op = self._op()
        con_profilo = self.cb_profilo.currentData() is not None or op in (D.SOLO_PROFILO, D.LOCALE)
        av = self.btn_avanzate.isChecked()
        self._vis("dom", op == D.AD)
        self._vis("ppkg", op == D.ENTRA)
        self._vis("dest", con_profilo)
        # «ha già fatto accesso?» serve davvero solo per Entra ID; altrove è un'opzione avanzata
        self._vis("esist", con_profilo and (op == D.ENTRA or (av and op != D.ESCI)))
        self._vis("oid", con_profilo and op == D.ENTRA and self.cb_sid_esistente.currentData() is None)
        loc = op in (D.ESCI, D.LOCALE)
        self._vis("pwloc", con_profilo and loc); self._vis("locadm", con_profilo and loc)
        self._vis("ou", av and op == D.AD)
        for k in ("disatt", "login"):
            self._vis(k, av and con_profilo)
        self._vis("rip", av)
        self.ed_dest.setPlaceholderText({
            D.AD: _("utente di dominio, es. mario.rossi"), D.ENTRA: _("email aziendale, es. mario@ditta.it"),
            D.ESCI: _("nome del nuovo account locale, es. mario"), D.SOLO_PROFILO: _("es. STUDIO\\mario"),
            D.LOCALE: _("nome del nuovo account locale, es. mario")}[op])
        self.ck_disatt.setText(_("Disattiva il vecchio account (se locale)") if op == D.ESCI
                               else _("Disattiva il vecchio account locale"))
        self._proponi_nome()

    def _proponi_nome(self, *_args):
        """Il nuovo account si chiama come il vecchio, finché l'operatore non lo cambia."""
        if getattr(self, "_dest_modificato", False) or not hasattr(self, "ed_dest"):
            return
        p = self.cb_profilo.currentData()
        nome = D.nome_utente(p) if p else ""
        if nome and self._op() == D.ENTRA:
            nome = ""                                # per Entra serve l'email: non si indovina
        if nome and self._op() == D.SOLO_PROFILO and self.stato.in_dominio:
            nome = f"{self.stato.dominio.split('.')[0].upper()}\\{nome}"
        self.ed_dest.setText(nome)

    def _sid_da_profilo(self, *_args):
        p = self.cb_sid_esistente.currentData()
        if p and p.account and not self.ed_dest.text():
            self.ed_dest.setText(p.account)
        self._aggiorna_campi()

    def _richiesta(self) -> D.Richiesta:
        esist = self.cb_sid_esistente.currentData()
        op = self._op()
        return D.Richiesta(
            op, dominio=self.ed_dom.text().strip(), ou=self.ed_ou.text().strip(),
            admin_utente=self.ed_adm.text().strip(), admin_password=self.ed_admpw.text(),
            vecchio_admin_utente=self.ed_vadm.text().strip(), vecchio_admin_password=self.ed_vadmpw.text(),
            ppkg=self.ed_ppkg.text().strip(),
            profilo=self.cb_profilo.currentData(), account_dest=self.ed_dest.text().strip(),
            entra_object_id=self.ed_oid.text().strip(),
            sid_dest=esist.sid if (esist and op not in (D.ESCI, D.LOCALE)) else "",
            password_locale=self.ed_pwloc.text(), locale_admin=self.ck_locadm.isChecked(),
            disattiva_vecchio=self.ck_disatt.isChecked(), accesso_predefinito=self.ck_login.isChecked(),
            punto_ripristino=self.ck_rip.isChecked())

    # ---- pagina 2: anteprima dei passi -----------------------------------------------
    def _piano(self):
        p = self._P(_("Anteprima: ecco cosa verrà fatto"),
                    _("Controlla ogni passo. Il registro dei profili viene salvato prima di qualsiasi "
                    "modifica, quindi la riassegnazione si può annullare."))
        self.lista_piano = QListWidget()
        p.lay.addWidget(self.lista_piano, 1)
        self.lbl_piano = self._e("", "nota")
        p.lay.addWidget(self.lbl_piano)
        indietro, via = self._b(_("Indietro")), self._b(_("Esegui"), True)
        indietro.clicked.connect(lambda: self.f.vai(self.p_config))
        via.clicked.connect(self._esegui)
        p.pulsanti.addWidget(indietro); p.pulsanti.addStretch(); p.pulsanti.addWidget(via)
        p.chiudi()
        return p

    def _chiedi_credenziali(self) -> bool:
        """AD: utente/password del nuovo dominio (verificati subito) e, se il PC è già in un
        dominio, di quello attuale. Uscita dal dominio: credenziali del dominio attuale."""
        op = self._op()
        if op == D.AD:
            dom = self.ed_dom.text().strip()
            if not dom:
                QMessageBox.warning(self.f, NOME_APP, _("Scrivi il nome del dominio (es. studio.local)."))
                return False
            dlg = DialogoCredenziali(self.f, dom, _(f"Per unire il PC a <b>{dom}</b> serve un account "
                                     "autorizzato (di solito l'amministratore del dominio)."),
                                     self.ed_adm.text())
            while True:
                if dlg.exec() != QDialog.Accepted:
                    return False
                QApplication.setOverrideCursor(Qt.WaitCursor)
                try:
                    self.ps(D.script_verifica_credenziali(dom, dlg.utente.text().strip(), dlg.password.text()))
                    break
                except D.ErroreDominio as e:
                    dlg.errore.setText(_(str(e)))
                finally:
                    QApplication.restoreOverrideCursor()
            self.ed_adm.setText(dlg.utente.text().strip()); self.ed_admpw.setText(dlg.password.text())
            if self.stato.in_dominio:
                if QMessageBox.question(self.f, NOME_APP, _(f"Il PC è ora nel dominio {self.stato.dominio}. "
                                        "Usare le stesse credenziali per uscirne?")) == QMessageBox.Yes:
                    self.ed_vadm.setText(self.ed_adm.text()); self.ed_vadmpw.setText(self.ed_admpw.text())
                else:
                    d2 = DialogoCredenziali(self.f, self.stato.dominio,
                                            _(f"Credenziali del dominio attuale <b>{self.stato.dominio}</b>."))
                    if d2.exec() != QDialog.Accepted:
                        return False
                    self.ed_vadm.setText(d2.utente.text().strip()); self.ed_vadmpw.setText(d2.password.text())
        elif op == D.ESCI:
            dlg = DialogoCredenziali(self.f, self.stato.dominio,
                                     _(f"Per togliere il PC da <b>{self.stato.dominio}</b> in modo pulito serve "
                                     "un account del dominio. Se il server non è più raggiungibile lascia "
                                     "vuoto e premi Continua."), self.ed_adm.text())
            if dlg.exec() != QDialog.Accepted:
                return False
            self.ed_adm.setText(dlg.utente.text().strip()); self.ed_admpw.setText(dlg.password.text())
        return True

    def _mostra_piano(self):
        if not self.stato.admin:
            QMessageBox.warning(self.f, NOME_APP, _("Riavvia Wolmuti Migration Tool come amministratore."))
            return
        if self._op() in (D.ESCI, D.LOCALE) and self.cb_profilo.currentData() is not None and not self.ed_pwloc.text():
            QMessageBox.warning(self.f, NOME_APP, _("Scegli una password per il nuovo account locale."))
            return
        if not self._chiedi_credenziali():
            return
        r = self._richiesta()
        if r.operazione == D.ESCI and not r.profilo:
            if QMessageBox.question(self.f, NOME_APP, _("Senza trasferire un profilo, dopo l'uscita dal "
                                    "dominio gli utenti di dominio non potranno più accedere. Continuare?")) \
                    != QMessageBox.Yes:
                return
        errori = D.valida(r, self.stato)
        if errori:
            QMessageBox.warning(self.f, _("Mancano alcune informazioni"), "\n\n".join(errori))
            return
        self.richiesta = r
        self.passi = D.pianifica(r, self.stato, self.ps)
        self.lista_piano.clear()
        for i, ps in enumerate(self.passi, 1):
            it = QListWidgetItem(f"{i}. {ps.titolo}\n     {ps.descrizione}"
                                 + ("" if ps.critico else _("\n     (se non riesce si prosegue)")))
            self.lista_piano.addItem(it)
        acc = D.account_accesso(r, self.stato) if r.profilo else ""
        self.lbl_piano.setText(_("Al termine serve un riavvio.")
                               + (_(f" Poi accedi come «{acc}»: troverai il desktop di sempre.") if acc else ""))
        self.f.vai(self.p_piano)

    # ---- pagina 3: esecuzione --------------------------------------------------------
    def _esecuzione(self):
        p = self._P(_("Esecuzione in corso…"))
        self.lista_es = QListWidget()
        p.lay.addWidget(self.lista_es, 1)
        self.lbl_es = self._e("", "sottotitolo")
        p.lay.addWidget(self.lbl_es)
        self.btn_riavvia = self._b(_("Riavvia ora"), True)
        self.btn_riavvia.clicked.connect(D.riavvia)
        self.btn_chiudi_es = self._b(_("Chiudi"))
        self.btn_chiudi_es.clicked.connect(lambda: self.f.vai(self.f.p_benvenuto))
        p.pulsanti.addStretch(); p.pulsanti.addWidget(self.btn_chiudi_es); p.pulsanti.addWidget(self.btn_riavvia)
        p.chiudi()
        return p

    def _esegui(self):
        if QMessageBox.question(self.f, _("Confermi?"), _("Eseguire ora i passi elencati? Durante l'operazione "
                                "non usare il PC e non spegnerlo.")) != QMessageBox.Yes:
            return
        from .gui import Lavoro
        self.p_esegui.titolo.setText(_("Esecuzione in corso…"))
        self.lista_es.clear()
        for ps in self.passi:
            self.lista_es.addItem(f"{ICONE['']}  {ps.titolo}")
        self.btn_riavvia.setVisible(False); self.btn_chiudi_es.setEnabled(False)
        self.lbl_es.setText(_("Non spegnere il computer."))
        self.f.vai(self.p_esegui)

        def fn(cb):
            return D.esegui(self.passi, lambda i, ps: cb(i, len(self.passi), ""))
        self.lavoro = Lavoro(fn)
        self.lavoro.progresso.connect(lambda *_args: self._aggiorna_es())
        self.lavoro.finito.connect(self._fine)
        self.lavoro.errore.connect(lambda m: (self.lbl_es.setText(m), self.btn_chiudi_es.setEnabled(True)))
        self.lavoro.start()

    def _aggiorna_es(self):
        for i, ps in enumerate(self.passi):
            it = self.lista_es.item(i)
            testo = f"{ICONE.get(ps.esito, '•')}  {ps.titolo}"
            if ps.esito in ("errore", "avviso") and ps.messaggio:
                testo += f"\n      {_(ps.messaggio)}"
            it.setText(testo)

    def _fine(self, ok):
        self._aggiorna_es()
        self.btn_chiudi_es.setEnabled(True)
        if ok:
            self.p_esegui.titolo.setText(_("Fatto ✓"))
            acc = D.account_accesso(self.richiesta, self.stato) if self.richiesta.profilo else ""
            self.lbl_es.setText(_("Riavvia il computer per completare.")
                                + (_(f" Alla schermata di accesso usa «{acc}».") if acc else ""))
            self.btn_riavvia.setVisible(True)
        else:
            self.p_esegui.titolo.setText(_("Operazione interrotta"))
            self.lbl_es.setText(_("Un passo non è riuscito e i successivi non sono stati eseguiti. Correggi il "
                                "problema e riprova; se il profilo era già stato associato puoi annullare con "
                                "«Annulla una migrazione precedente»."))

    # ---- ripristino / amministratore ----------------------------------------------------
    def _ripristino(self):
        bk = D.backup_disponibili()
        if not bk:
            QMessageBox.information(self.f, NOME_APP, _("Nessuna migrazione di profilo da annullare."))
            return
        scelta, ok = QInputDialog.getItem(self.f, _("Annulla migrazione"), _("Backup da ripristinare:"),
                                          [b.name for b in bk], 0, False)
        if not ok:
            return
        try:
            D.ripristina(str(next(b for b in bk if b.name == scelta)), self.ps)
            QMessageBox.information(self.f, NOME_APP, _("Profilo ripristinato. Riavvia il computer."))
        except D.ErroreDominio as e:
            QMessageBox.warning(self.f, NOME_APP, _(str(e)))

    def _come_admin(self):
        if D.riavvia_come_admin():
            self.f.close()
