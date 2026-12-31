"""Grafica comune dei programmi Wolmuti (policy 11, 12, 16): colori, caratteri, tema chiaro e scuro."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QColor, QFontDatabase, QFont, QPalette, QGuiApplication
from PySide6.QtCore import Qt

DATI = Path(__file__).resolve().parent / "dati"

COLORI = {
    "chiaro": {"fondo": "#F3F5F8", "carta": "#FFFFFF", "testo": "#0B1F3A", "tenue": "#4F5B70",
               "linea": "#DCE3EC", "bordo": "#8A94A6", "scelto": "#E6F2FC", "blu": "#1C74BD",
               "link": "#155C96", "chiaro": "#5BB8FF", "ok": "#1F7A4D", "okf": "#E6F5EC",
               "av": "#8A3A00", "avf": "#FFF0D6", "er": "#A32A15", "erf": "#FDECEA", "rosso": "#A32A15"},
    "scuro": {"fondo": "#081629", "carta": "#0D213D", "testo": "#F3F7FC", "tenue": "#B4C6DE",
              "linea": "#23416B", "bordo": "#5B7BA6", "scelto": "#12305A", "blu": "#1C74BD",
              "link": "#8CCBFF", "chiaro": "#5BB8FF", "ok": "#7BD6A3", "okf": "#123A2A",
              "av": "#FFD08A", "avf": "#4A3510", "er": "#FF9A85", "erf": "#4A1D17", "rosso": "#A32A15"},
}

TITOLI = "Montserrat"
TESTI = "Inter"


def carica_caratteri() -> None:
    for f in (DATI / "caratteri").glob("*.*tf"):
        QFontDatabase.addApplicationFont(str(f))


def tema_effettivo(scelta: str) -> str:
    """'chiaro', 'scuro' o 'auto' (come il computer)."""
    if scelta in ("chiaro", "scuro"):
        return scelta
    try:
        return "scuro" if QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark else "chiaro"
    except Exception:
        return "chiaro"


def logo(tema: str) -> str:
    return str(DATI / "marchio" / ("logo-scuro.png" if tema == "scuro" else "logo.png"))


def tavolozza(c: dict) -> QPalette:
    p = QPalette()
    for ruolo, chiave in ((QPalette.Window, "fondo"), (QPalette.Base, "carta"), (QPalette.AlternateBase, "fondo"),
                          (QPalette.WindowText, "testo"), (QPalette.Text, "testo"), (QPalette.Button, "carta"),
                          (QPalette.ButtonText, "testo"), (QPalette.ToolTipBase, "carta"),
                          (QPalette.ToolTipText, "testo"), (QPalette.Highlight, "blu"),
                          (QPalette.Link, "link"), (QPalette.PlaceholderText, "tenue")):
        p.setColor(ruolo, QColor(c[chiave]))
    p.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    p.setColor(QPalette.Disabled, QPalette.Text, QColor(c["tenue"]))
    p.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(c["tenue"]))
    return p


STILE = """
* {{ font-family: "{testi}"; }}
QMainWindow, QDialog, QWidget#pagina, QWidget#app, QScrollArea, QScrollArea > QWidget > QWidget {{ background: {fondo}; color: {testo}; }}
QLabel {{ color: {testo}; }}
QLabel#titolo {{ font-family: "{titoli}"; font-size: 24px; font-weight: 800; color: {testo}; }}
QLabel#sottotitolo {{ font-size: 14px; color: {tenue}; }}
QLabel#nota {{ font-size: 13px; color: {tenue}; }}
QLabel#h2 {{ font-family: "{titoli}"; font-size: 16px; font-weight: 700; }}
QLabel#beta {{ background: {chiaro}; color: #0B1F3A; font-family: "{titoli}"; font-weight: 800; font-size: 11px;
              border-radius: 5px; padding: 3px 8px; }}
QLabel#avviso {{ background: {avf}; color: {av}; border-radius: 8px; padding: 10px 14px; font-weight: 600; }}
QLabel#riuscito {{ background: {okf}; color: {ok}; border-radius: 8px; padding: 10px 14px; font-weight: 600; }}
QLabel#errore {{ background: {erf}; color: {er}; border-radius: 8px; padding: 10px 14px; font-weight: 600; }}
QFrame#barra {{ background: {carta}; border: none; border-right: 1px solid {linea}; }}
QLabel#nomeapp {{ font-family: "{titoli}"; font-size: 15px; font-weight: 800; color: {testo}; }}
QPushButton#voce {{ text-align: left; border: none; border-radius: 8px; padding: 10px 12px; min-height: 22px;
                   background: transparent; color: {tenue}; font-family: "{testi}"; font-weight: 400; font-size: 14px; }}
QPushButton#voce:hover {{ background: {fondo}; }}
QPushButton#voce:checked {{ background: {scelto}; color: {testo}; font-weight: 600; }}
QFrame#separatore {{ background: {linea}; max-height: 1px; min-height: 1px; border: none; }}
QFrame#piede {{ background: {carta}; border: none; border-top: 1px solid {linea}; }}
QFrame#piede QLabel {{ color: {tenue}; font-size: 13px; }}
QPushButton {{ font-family: "{titoli}"; font-weight: 700; font-size: 14px; padding: 9px 16px; min-height: 22px;
              border-radius: 8px; border: none; background: {scelto}; color: {link}; }}
QPushButton:hover {{ background: {linea}; }}
QPushButton:focus {{ outline: none; border: 2px solid {chiaro}; padding: 7px 14px; }}
QPushButton:disabled {{ color: {tenue}; background: {fondo}; }}
QPushButton#primario {{ background: {blu}; color: white; }}
QPushButton#primario:hover {{ background: #155C96; }}
QPushButton#primario:disabled {{ background: {linea}; color: {tenue}; }}
QPushButton#pericolo {{ background: {rosso}; color: white; }}
QPushButton#grande {{ text-align: left; padding: 16px 20px; font-family: "{testi}"; font-weight: 600; font-size: 15px;
                     background: {carta}; color: {testo}; border: 1px solid {linea}; border-radius: 12px; }}
QPushButton#grande:hover {{ border: 1px solid {blu}; background: {scelto}; }}
QPushButton#video {{ background: #0B1F3A; color: white; border-radius: 12px; min-height: 180px; font-size: 18px; }}
QTreeWidget, QListWidget, QTableWidget, QPlainTextEdit, QTextBrowser {{ background: {carta}; color: {testo};
    border: 1px solid {linea}; border-radius: 12px; font-size: 13px; padding: 4px; }}
QTreeWidget::item, QListWidget::item {{ padding: 5px 2px; }}
QTreeWidget::item:selected, QListWidget::item:selected, QTableWidget::item:selected {{ background: {scelto}; color: {testo}; }}
QHeaderView::section {{ background: {carta}; color: {tenue}; border: none; border-bottom: 1px solid {linea}; padding: 6px; }}
QProgressBar {{ border: none; background: {linea}; border-radius: 5px; max-height: 10px; text-align: center; }}
QProgressBar::chunk {{ background: {blu}; border-radius: 5px; }}
QLineEdit, QComboBox {{ padding: 8px 10px; border: 1px solid {bordo}; border-radius: 8px; background: {carta};
                       color: {testo}; font-size: 14px; min-height: 22px; }}
QComboBox::drop-down {{ border: none; width: 30px; }}
QComboBox QAbstractItemView {{ background: {carta}; color: {testo}; selection-background-color: {scelto}; }}
QFrame#riquadro {{ background: {carta}; border: 1px solid {linea}; border-radius: 12px; }}
QCheckBox, QRadioButton {{ color: {testo}; spacing: 8px; }}
QMenu {{ background: {carta}; color: {testo}; }}
QToolTip {{ background: {carta}; color: {testo}; border: 1px solid {linea}; }}
QScrollArea {{ border: none; }}
"""

STILE_CASELLE = """
QTreeView::indicator, QListView::indicator, QCheckBox::indicator { width: 18px; height: 18px; }
QTreeView::indicator:unchecked, QListView::indicator:unchecked, QCheckBox::indicator:unchecked { image: url("{d}/vuota.png"); }
QTreeView::indicator:checked, QListView::indicator:checked, QCheckBox::indicator:checked { image: url("{d}/spunta.png"); }
QTreeView::indicator:indeterminate, QListView::indicator:indeterminate, QCheckBox::indicator:indeterminate { image: url("{d}/parziale.png"); }
QCheckBox::indicator:disabled:unchecked { image: url("{d}/vuota_disattiva.png"); }
QRadioButton::indicator { width: 18px; height: 18px; }
QRadioButton::indicator:checked { image: url("{d}/radio_on.png"); }
QRadioButton::indicator:unchecked { image: url("{d}/radio_off.png"); }
QComboBox::down-arrow { image: url("{d}/{freccia}.png"); width: 12px; height: 12px; }
"""


def foglio_di_stile(tema: str = "chiaro") -> str:
    c = COLORI.get(tema, COLORI["chiaro"])
    d = (DATI / "icone").as_posix()
    return STILE.format(titoli=TITOLI, testi=TESTI, **c) + STILE_CASELLE.replace("{d}", d).replace(
        "{freccia}", "freccia_scura" if tema == "scuro" else "freccia")


def applica(app, scelta: str) -> str:
    """Applica il tema all'applicazione; restituisce 'chiaro' o 'scuro'."""
    t = tema_effettivo(scelta)
    app.setPalette(tavolozza(COLORI[t]))
    app.setStyleSheet(foglio_di_stile(t))
    return t


def font_app() -> QFont:
    f = QFont(TESTI)
    f.setPointSize(10)
    return f
