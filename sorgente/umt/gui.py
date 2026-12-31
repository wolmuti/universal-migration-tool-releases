"""Procedura guidata (PySide6 / Qt): stesso aspetto su Windows, macOS e Linux."""
from __future__ import annotations
from .i18n import _, N_

import sys
import time
import traceback
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QUrl, QSize
from PySide6.QtGui import QDesktopServices, QFont, QActionGroup, QAction, QPixmap, QIcon, QPainter, QPen, QColor
from PySide6.QtWidgets import (
    QApplication, QWidget, QMainWindow, QStackedWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTreeWidget, QTreeWidgetItem, QProgressBar, QFileDialog, QLineEdit,
    QMessageBox, QRadioButton, QButtonGroup, QHeaderView, QListWidget, QListWidgetItem,
    QFrame, QSizePolicy, QCheckBox, QInputDialog, QDialog, QComboBox, QScrollArea, QGridLayout,
    QTableWidget, QTableWidgetItem, QAbstractItemView)

from . import __version__, NOME_APP, motore
from .sistema import Profilo, NOMI_OS, formato_byte
from .pacchetto import Pacchetto, ErrorePacchetto
from .cifratura import PasswordErrata, LUNGHEZZA_MINIMA
from .moduli import tutti
import threading

from .moduli.base import Contesto, Annullato, ErroreSpazio, RIPROVA, IGNORA, IGNORA_TUTTI, ANNULLA
from .moduli import app as mod_app

from . import gui_tema


def foglio_di_stile(tema: str = "chiaro") -> str:
    return gui_tema.foglio_di_stile(tema)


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
    def __init__(self, titolo, sottotitolo="", beta=False):
        super().__init__()
        self.setObjectName("pagina")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(28, 24, 28, 20)
        self.lay.setSpacing(12)
        self.titolo = etichetta(titolo, "titolo")
        self.riga_titolo = QHBoxLayout()
        if beta:
            self.titolo.setWordWrap(False)
            etichetta_beta = QLabel("BETA"); etichetta_beta.setObjectName("beta")
            self.riga_titolo.addWidget(self.titolo); self.riga_titolo.addWidget(etichetta_beta)
            self.riga_titolo.addStretch()
        else:
            self.riga_titolo.addWidget(self.titolo, 1)
        self.lay.addLayout(self.riga_titolo)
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
        self.setWindowTitle(f"{NOME_APP} BETA")
        self.setWindowIcon(QIcon(gui_tema.logo("chiaro")))
        self.resize(1100, 740)
        self.tema = "chiaro"
        self._sezione_attuale = "inizio"
        self.stack = QStackedWidget()
        self.p_benvenuto = self._benvenuto()
        self.p_scelta_exp = self._scelta_esportazione()
        self.p_dest = self._destinazione()
        self.p_avanz = self._avanzamento()
        self.p_fine_exp = self._fine_esportazione()
        self.p_pkg = self._scelta_pacchetto()
        self.p_scelta_imp = self._scelta_importazione()
        self.p_fine_imp = self._fine_importazione()
        self.p_anteprima = self._anteprima()
        self.p_registro = self._pagina_registro()
        self.p_guida = self._pagina_guida()
        self.p_impostazioni = self._pagina_impostazioni()
        self.p_assistenza = self._pagina_assistenza()
        for p in [self.p_benvenuto, self.p_scelta_exp, self.p_dest, self.p_avanz, self.p_fine_exp,
                  self.p_pkg, self.p_scelta_imp, self.p_fine_imp, self.p_anteprima, self.p_registro,
                  self.p_guida, self.p_impostazioni, self.p_assistenza]:
            self.stack.addWidget(p)
        # a quale voce del menu appartiene ogni pagina (avanzamento e anteprima: quella di prima)
        self._sezione_di = {self.p_benvenuto: "inizio", self.p_scelta_exp: "raccogli", self.p_dest: "raccogli",
                            self.p_fine_exp: "raccogli", self.p_pkg: "importa", self.p_scelta_imp: "importa",
                            self.p_fine_imp: "importa", self.p_registro: "registro", self.p_guida: "guida",
                            self.p_impostazioni: "impostazioni", self.p_assistenza: "assistenza"}
        self.dominio = None
        if self._con_dominio:
            from .gui_dominio import PagineDominio
            prima = self.stack.count()
            self.dominio = PagineDominio(self, self._ps_dominio)
            for i in range(prima, self.stack.count()):
                self._sezione_di[self.stack.widget(i)] = "dominio"
        centro = QWidget(); centro.setObjectName("app")
        h = QHBoxLayout(centro); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(0)
        h.addWidget(self._barra_laterale())
        destra = QVBoxLayout(); destra.setContentsMargins(0, 0, 0, 0); destra.setSpacing(0)
        destra.addWidget(self.stack, 1)
        destra.addWidget(self._piede())
        h.addLayout(destra, 1)
        self.setCentralWidget(centro)
        self.stack.currentChanged.connect(self._evidenzia)
        self._evidenzia()

    # ---- cornice comune dei programmi Wolmuti: menu a sinistra e piede ----------------
    VOCI = [("inizio", N_("Inizio"), "M3 11 12 4l9 7v9h-6v-6H9v6H3z"),
            ("raccogli", N_("Raccogli i dati"), "M12 3v12m-5-5 5 5 5-5M4 20h16"),
            ("importa", N_("Importa"), "M12 21V9m-5 5 5-5 5 5M4 4h16"),
            ("disco", N_("Dal disco del vecchio PC"), "M4 6h16v12H4zM8 14h.01M12 14h4"),
            ("dominio", N_("Account e dominio"), "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c0-4 4-6 8-6s8 2 8 6"),
            None,
            ("registro", N_("Registro"), "M4 6h16M4 12h16M4 18h10"),
            ("guida", N_("Guida e video"), "M3 5h18v14H3zM10 9l5 3-5 3z"),
            ("impostazioni", N_("Impostazioni"), "M4 7h10m4 0h2M4 17h2m4 0h10M16 5v4M8 15v4"),
            ("assistenza", N_("Assistenza"), "M4 5h16v11H10l-5 4v-4H4z")]

    @staticmethod
    def _icona(percorso: str, colore: str) -> QIcon:
        """Disegna le icone del menu dal tracciato SVG (solo linee M/L/h/v/z, come la finestra di esempio)."""
        from PySide6.QtSvg import QSvgRenderer
        from PySide6.QtCore import QByteArray
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{colore}" '
               f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{percorso}"/></svg>')
        pm = QPixmap(40, 40); pm.fill(Qt.transparent)
        QSvgRenderer(QByteArray(svg.encode())).render(QPainter(pm))
        return QIcon(pm)

    def _barra_laterale(self):
        from . import wolmuti
        barra = QFrame(); barra.setObjectName("barra"); barra.setFixedWidth(250)
        v = QVBoxLayout(barra); v.setContentsMargins(12, 16, 12, 12); v.setSpacing(3)
        testa = QHBoxLayout()
        self.lbl_logo = QLabel(); self.lbl_logo.setFixedSize(36, 36); self.lbl_logo.setScaledContents(True)
        testa.addWidget(self.lbl_logo)
        nome = QLabel(NOME_APP); nome.setObjectName("nomeapp"); nome.setWordWrap(True)
        testa.addWidget(nome, 1)
        v.addLayout(testa); v.addSpacing(14)
        self.voci: dict[str, QPushButton] = {}
        for voce in self.VOCI:
            if voce is None:
                sep = QFrame(); sep.setObjectName("separatore"); v.addSpacing(6); v.addWidget(sep); v.addSpacing(6)
                continue
            chiave, testo, icona = voce
            if chiave == "dominio" and not self._con_dominio:
                continue
            b = QPushButton(_(testo)); b.setObjectName("voce"); b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor); b.setIconSize(QSize(20, 20))
            b.setProperty("tracciato", icona)
            b.clicked.connect(lambda _c=False, k=chiave: self.vai_sezione(k))
            self.voci[chiave] = b
            if chiave == "assistenza":
                v.addStretch()
            v.addWidget(b)
        self._colora_icone()
        return barra

    def _colora_icone(self):
        c = gui_tema.COLORI[getattr(self, "tema", "chiaro")]
        for k, b in getattr(self, "voci", {}).items():
            b.setIcon(self._icona(b.property("tracciato"), c["testo"] if b.isChecked() else c["tenue"]))
        if hasattr(self, "lbl_logo"):
            self.lbl_logo.setPixmap(QPixmap(gui_tema.logo(getattr(self, "tema", "chiaro"))))

    def _piede(self):
        from . import i18n
        piede = QFrame(); piede.setObjectName("piede")
        h = QHBoxLayout(piede); h.setContentsMargins(18, 6, 18, 6)
        self.lbl_versione = QLabel(_(f"Versione {__version__} BETA"))
        h.addWidget(self.lbl_versione, 1)
        h.addWidget(QLabel(_("Lingua:")))
        self.cb_lingua_piede = self._combo_lingua()
        h.addWidget(self.cb_lingua_piede)
        return piede

    def _combo_lingua(self) -> QComboBox:
        from . import i18n
        cb = QComboBox()
        cb.addItem(_("Come il computer"), "auto")
        for codice, nome in i18n.LINGUE.items():
            cb.addItem(nome, codice)
        cb.setCurrentIndex(max(0, cb.findData(i18n.scelta_utente())))
        cb.activated.connect(lambda _i, c=cb: self._cambia_lingua(c.currentData()))
        return cb

    def vai_sezione(self, chiave: str):
        occupato = self.lavoro is not None and self.lavoro.isRunning()
        if occupato and chiave in ("inizio", "raccogli", "importa", "disco", "dominio"):
            QMessageBox.information(self, NOME_APP, _("C'è un'operazione in corso: aspetta che finisca o annullala."))
            self._evidenzia()
            return
        if chiave == "inizio":
            self.vai(self.p_benvenuto)
        elif chiave == "raccogli":
            self.sorgente = self.profilo
            self.avvia_scansione()
        elif chiave == "importa":
            self.vai(self.p_pkg)
        elif chiave == "disco":
            self._scegli_disco()
        elif chiave == "dominio" and self.dominio:
            self.dominio.apri()
        elif chiave == "registro":
            self._aggiorna_registro()
            self.vai(self.p_registro)
        else:
            self.vai({"guida": self.p_guida, "impostazioni": self.p_impostazioni,
                      "assistenza": self.p_assistenza}[chiave])
        self._evidenzia()

    def _evidenzia(self, *_a):
        sez = self._sezione_di.get(self.stack.currentWidget())
        if sez:
            self._sezione_attuale = sez
        sez = getattr(self, "_sezione_attuale", "inizio")
        for k, b in getattr(self, "voci", {}).items():
            b.setChecked(k == sez)
        self._colora_icone()

    def imposta_tema(self, scelta: str):
        from . import wolmuti
        wolmuti.salva("tema", scelta)
        self.tema = gui_tema.applica(QApplication.instance(), scelta)
        self._colora_icone()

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
            self.ck_imp_uso.setChecked(wolmuti.statistiche_uso_attive())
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
        stato = _(f"è disponibile la {r['versione']}") if r else _("aggiornato")
        self.lbl_versione.setText(_(f"Versione {__version__} BETA") + " · " + stato)
        self.lbl_agg.setText(_(f"Versione {__version__} BETA") + " · " + stato)
        if r:
            if QMessageBox.question(self, NOME_APP, _(f"È disponibile la versione {r['versione']}. "
                                                      "Vuoi aprire la pagina di download su wolmuti.com?")) == QMessageBox.Yes:
                QDesktopServices.openUrl(QUrl(wolmuti.pagina()))
        elif not silenzioso:
            QMessageBox.information(self, NOME_APP, _("Stai usando l'ultima versione."))

    # ---- pagine fisse: Registro, Guida e video, Impostazioni, Assistenza ----------------
    def _riquadro(self, titolo: str | None = None):
        r = QFrame(); r.setObjectName("riquadro")
        v = QVBoxLayout(r); v.setContentsMargins(20, 16, 20, 18); v.setSpacing(10)
        if titolo:
            v.addWidget(etichetta(titolo, "h2"))
        return r, v

    def _scorrevole(self, p: "Pagina"):
        """Contenuto della pagina dentro un'area che scorre (testi lunghi e zoom al 200%)."""
        corpo = QWidget(); corpo.setObjectName("pagina")
        lay = QVBoxLayout(corpo); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(16)
        area = QScrollArea(); area.setWidgetResizable(True); area.setWidget(corpo)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        area.setFrameShape(QFrame.NoFrame)
        p.lay.addWidget(area, 1)
        return lay

    def _pagina_registro(self):
        p = Pagina(_("Registro"), _("Le operazioni fatte su questo computer. I nomi dei tuoi file non vengono salvati qui."))
        riga = QHBoxLayout()
        self.cb_filtro = QComboBox()
        for codice, nome in (("", _("Tutte le operazioni")), ("ok", _("Solo riuscite")),
                             ("avvisi", _("Solo con avvisi")), ("errore", _("Solo non riuscite"))):
            self.cb_filtro.addItem(nome, codice)
        self.cb_filtro.currentIndexChanged.connect(self._aggiorna_registro)
        riga.addStretch(); riga.addWidget(self.cb_filtro)
        p.lay.addLayout(riga)
        self.tab_reg = QTableWidget(0, 4)
        self.tab_reg.setHorizontalHeaderLabels([_("Quando"), _("Operazione"), _("Esito"), _("Riepilogo")])
        self.tab_reg.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.tab_reg.verticalHeader().hide()
        self.tab_reg.setShowGrid(False)
        self.tab_reg.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tab_reg.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tab_reg.cellDoubleClicked.connect(self._apri_report_registro)
        p.lay.addWidget(self.tab_reg, 1)
        self.lbl_reg_vuoto = etichetta(_("Ancora nessuna operazione."), "nota")
        p.lay.addWidget(self.lbl_reg_vuoto)
        tecnico = pulsante(_("Apri il registro tecnico"))
        tecnico.clicked.connect(lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(__import__("umt.registro", fromlist=["x"]).file_registro()))))
        p.pulsanti.addWidget(tecnico); p.pulsanti.addStretch()
        p.chiudi()
        return p

    ESITI = {"ok": N_("✓ Riuscita"), "avvisi": N_("! Con avvisi"), "errore": N_("× Non riuscita")}
    TIPI_OP = {"raccolta": N_("Raccolta dei dati"), "importazione": N_("Importazione"),
               "installazione": N_("Installazione programmi"), "account": N_("Account e dominio")}

    def _aggiorna_registro(self, *_a):
        from . import registro
        filtro = self.cb_filtro.currentData()
        voci = [v for v in registro.storico() if not filtro or v.get("esito") == filtro]
        self._voci_reg = voci
        self.tab_reg.setRowCount(len(voci))
        c = gui_tema.COLORI[getattr(self, "tema", "chiaro")]
        for i, v in enumerate(voci):
            esito = v.get("esito", "ok")
            celle = [v.get("quando", "").replace("T", " "), _(self.TIPI_OP.get(v.get("tipo"), v.get("tipo", ""))),
                     _(self.ESITI.get(esito, esito)), v.get("riepilogo", "")]
            for j, t in enumerate(celle):
                it = QTableWidgetItem(t)
                if j == 2:
                    it.setForeground(QColor(c[{"ok": "ok", "avvisi": "av"}.get(esito, "er")]))
                self.tab_reg.setItem(i, j, it)
        self.tab_reg.resizeColumnsToContents()
        self.lbl_reg_vuoto.setVisible(not voci)

    def _apri_report_registro(self, riga, _col):
        r = (self._voci_reg[riga] or {}).get("report") if riga < len(self._voci_reg) else ""
        if r and Path(r).exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(r))

    def _pagina_guida(self):
        from . import wolmuti
        p = Pagina(_("Guida e video"))
        lay = self._scorrevole(p)
        due = QHBoxLayout(); due.setSpacing(18)
        sx = QVBoxLayout(); sx.setSpacing(12)
        video = QPushButton("▶  " + _("Come iniziare") + "\n" + _("Si apre su YouTube solo quando lo premi"))
        video.setObjectName("video"); video.setCursor(Qt.PointingHandCursor)
        video.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(wolmuti.video())))
        sx.addWidget(video)
        az = QHBoxLayout()
        man = pulsante(_("Apri il manuale"), True)
        man.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(wolmuti.manuale())))
        tutti_v = pulsante(_("Tutti i video"))
        tutti_v.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(wolmuti.config().get("canale", "https://www.youtube.com/@wolmuti"))))
        pag = pulsante(_("Pagina del programma"))
        pag.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(wolmuti.pagina())))
        az.addWidget(man); az.addWidget(tutti_v); az.addWidget(pag); az.addStretch()
        sx.addLayout(az); sx.addStretch()
        due.addLayout(sx, 3)
        r, rv = self._riquadro(_("Domande rapide"))
        for d, risp in ((_("Serve Internet?"), _("No. Il pacchetto passa su un disco esterno o in una cartella di rete.")),
                        (_("I miei file restano dove sono?"), _("Sì. Sul vecchio computer non si cancella nulla e sul nuovo "
                                                               "nessun file viene sovrascritto.")),
                        (_("Ho perso la password del pacchetto."), _("Non si può recuperare: rifai la raccolta sul vecchio "
                                                                     "computer.")),
                        (_("Il vecchio PC non si accende."), _("Collega il suo disco al nuovo computer e usa «Dal disco del "
                                                              "vecchio PC»."))):
            rv.addWidget(etichetta(f"<b>{d}</b>"))
            rv.addWidget(etichetta(risp, "nota"))
        due.addWidget(r, 2)
        lay.addLayout(due)
        lay.addStretch()
        return p

    def _pagina_impostazioni(self):
        from . import wolmuti
        p = Pagina(_("Impostazioni"))
        lay = self._scorrevole(p)
        r, rv = self._riquadro(_("Aspetto e lingua"))
        g = QGridLayout(); g.setHorizontalSpacing(14)
        self.cb_tema = QComboBox()
        for codice, nome in (("chiaro", _("Chiaro")), ("scuro", _("Scuro")), ("auto", _("Come il computer"))):
            self.cb_tema.addItem(nome, codice)
        self.cb_tema.setCurrentIndex(max(0, self.cb_tema.findData(wolmuti.imp("tema", "chiaro"))))
        self.cb_tema.activated.connect(lambda _i: self.imposta_tema(self.cb_tema.currentData()))
        g.addWidget(etichetta(_("Tema")), 0, 0); g.addWidget(etichetta(_("Lingua")), 0, 1)
        g.addWidget(self.cb_tema, 1, 0); g.addWidget(self._combo_lingua(), 1, 1)
        rv.addLayout(g)
        lay.addWidget(r)
        r, rv = self._riquadro(_("Aggiornamenti"))
        riga = QHBoxLayout()
        self.lbl_agg = etichetta(_(f"Versione {__version__} BETA"))
        cerca = pulsante(_("Cerca aggiornamenti"))
        cerca.clicked.connect(lambda: self._controlla_versione(False))
        riga.addWidget(self.lbl_agg, 1); riga.addWidget(cerca)
        rv.addLayout(riga)
        lay.addWidget(r)
        r, rv = self._riquadro(_("Privacy"))
        self.ck_imp_inst = QCheckBox(_("Invia un messaggio anonimo quando installo o aggiorno"))
        self.ck_imp_inst.setChecked(wolmuti.statistiche_installazione_attive())
        self.ck_imp_inst.toggled.connect(wolmuti.imposta_statistiche_installazione)
        self.ck_imp_uso = QCheckBox(_("Statistiche d'uso giornaliere (facoltative)"))
        self.ck_imp_uso.setChecked(wolmuti.statistiche_uso_attive())
        self.ck_imp_uso.toggled.connect(wolmuti.imposta_statistiche_uso)
        rv.addWidget(self.ck_imp_inst); rv.addWidget(self.ck_imp_uso)
        rv.addWidget(etichetta(_("Contengono solo versione, sistema, lingua e paese impostato. I tuoi file non vengono "
                                 "mai inviati a wolmuti e l'indirizzo IP non si registra."), "nota"))
        az = QHBoxLayout()
        inf = pulsante(_("Informativa sulla privacy"))
        inf.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(wolmuti.privacy())))
        cond = pulsante(_("Condizioni d'uso della beta"))
        cond.clicked.connect(lambda: __import__("umt.gui_beta", fromlist=["x"]).DialogoCondizioni(self, sola_lettura=True).exec())
        az.addWidget(inf); az.addWidget(cond); az.addStretch()
        rv.addLayout(az)
        lay.addWidget(r)
        lay.addStretch()
        return p

    def _pagina_assistenza(self):
        from .gui_beta import ModuloFeedback, DialogoLicenze
        p = Pagina(_("Assistenza"))
        lay = self._scorrevole(p)
        due = QHBoxLayout(); due.setSpacing(18)
        r, rv = self._riquadro()
        self.modulo_feedback = ModuloFeedback(r)
        rv.addWidget(self.modulo_feedback)
        due.addWidget(r, 3)
        dx = QVBoxLayout(); dx.setSpacing(16)
        r, rv = self._riquadro(_("Contatti"))
        rv.addWidget(etichetta("support@wolmuti.com"))
        rv.addWidget(etichetta(_("Rispondiamo appena possibile."), "nota"))
        dx.addWidget(r)
        r, rv = self._riquadro(_("Informazioni"))
        rv.addWidget(etichetta(f"{NOME_APP} {__version__}"))
        rv.addWidget(etichetta("© 2026 Fly System di Toto Alex – wolmuti. " + _("Versione di prova gratuita, senza "
                               "garanzie. Software libero con licenza GPL v3."), "nota"))
        rv.addWidget(etichetta(_("Gli eseguibili di questa beta non sono ancora firmati digitalmente: la firma per "
                                 "Windows e la notarizzazione per macOS arriveranno con la versione definitiva."), "nota"))
        lic = pulsante(_("Licenza e componenti"))
        lic.clicked.connect(lambda: DialogoLicenze(self).exec())
        rv.addWidget(lic)
        dx.addWidget(r); dx.addStretch()
        due.addLayout(dx, 2)
        lay.addLayout(due)
        return p

    def apri_feedback(self):
        self.vai_sezione("assistenza")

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
        p = Pagina(_("Inizio"),
                   _(f"Porta file, preferiti, posta, programmi e impostazioni dal vecchio al nuovo computer, anche tra "
                     f"Windows, Mac e Linux. Questo computer: <b>{nome_os}</b> · utente <b>{self.profilo.utente}</b>"),
                   beta=True)
        p.sotto.setTextFormat(Qt.RichText)
        p.lay.addSpacing(8)
        b1 = pulsante(_("①  Questo è il computer VECCHIO\n      Raccogli i dati su un disco esterno o in rete"),
                      nome="grande")
        b2 = pulsante(_("②  Questo è il computer NUOVO\n      Importa i dati raccolti dal vecchio computer"),
                      nome="grande")
        b1.clicked.connect(lambda: self.vai_sezione("raccogli"))
        b2.clicked.connect(lambda: self.vai_sezione("importa"))
        b4 = pulsante(_("③  Il vecchio PC non si avvia più\n      Leggi i dati dal suo disco collegato a questo computer"),
                      nome="grande")
        b4.clicked.connect(lambda: self.vai_sezione("disco"))
        for b in (b1, b2, b4):
            p.lay.addWidget(b)
        if self._con_dominio:
            b3 = pulsante(_("④  Account e dominio di questo PC\n      Join ad Active Directory / Entra ID e "
                          "trasferimento del profilo utente"), nome="grande")
            b3.clicked.connect(lambda: self.vai_sezione("dominio"))
            p.lay.addWidget(b3)
        p.lay.addStretch()
        p.lay.addWidget(etichetta(_("Come funziona: 1) avvia Wolmuti Migration Tool sul vecchio computer e crea il "
                                  "pacchetto su un disco esterno; 2) collega il disco al nuovo computer "
                                  "e avvia Wolmuti Migration Tool anche lì. I dati originali non vengono mai "
                                  "modificati."), "nota"))
        p.lay.addWidget(etichetta(_("! Versione BETA: fai sempre un backup prima di usarla. Gli eseguibili non sono ancora "
                                    "firmati digitalmente: Windows e macOS possono mostrare un avviso. La firma arriverà "
                                    "con la versione definitiva."), "avviso"))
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
        from . import registro
        n_err = sum(1 for e in self.ctx.esiti if e.livello == "errore")
        registro.operazione("raccolta", "errore" if n_err else ("avvisi" if problemi else "ok"),
                            _(f"{len(problemi)} avvisi") + (_(" · dal disco di un altro PC") if self.sorgente.offline else ""))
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
        box.setInformativeText(f"{messaggio}\n\n{_('Percorso:')} {nome}")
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
        from . import registro
        if msg != "__annullato__":
            registro.operazione("raccolta" if self._sezione_attuale == "raccogli" else "importazione", "errore", _(msg)[:120])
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
            self.lbl_pkg.setText(_("Nessun pacchetto Wolmuti Migration Tool trovato qui."))
            self.btn_avanti_pkg.setEnabled(False)

    def _pkg_selezionato(self, it, _prec=None):
        self.btn_avanti_pkg.setEnabled(it is not None)
        if it:
            pk = it.data(Qt.UserRole)
            o = pk.manifest["origine"]
            # l'utente di origine manca nei pacchetti cifrati, finché non si inserisce la password
            da = str(o.get("nome_os") or "") + (f" ({o['utente']})" if o.get("utente") else "")
            self.lbl_pkg.setText(_(f"Da <b>{da}</b> a <b>{NOMI_OS[self.profilo.os]} ({self.profilo.utente})</b>"))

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
        from . import registro
        registro.operazione("importazione", "errore" if c["errore"] else ("avvisi" if c["avviso"] else "ok"),
                            _(f"{c['ok']} riuscite · {c['avviso']} avvisi · {c['errore']} errori"), str(report_path))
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
            from . import registro
            ko = sum(1 for _i, ok, _l in esiti if not ok)
            registro.operazione("installazione", "errore" if ko else "ok", _(f"{len(esiti) - ko} installati · {ko} non riusciti"))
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
    app.setStyle("Fusion")             # aspetto identico su Windows, macOS e Linux
    gui_tema.carica_caratteri()
    app.setFont(gui_tema.font_app())
    from . import wolmuti
    tema = gui_tema.applica(app, wolmuti.imp("tema", "chiaro"))
    w = Finestra(profilo)
    w.tema = tema
    w._colora_icone()
    w.show()
    from PySide6.QtCore import QTimer
    QTimer.singleShot(300, w.controlli_avvio)
    if dominio and w.dominio:
        w.dominio.apri()
    return app.exec()
