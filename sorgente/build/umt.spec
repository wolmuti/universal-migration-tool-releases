# PyInstaller: eseguire dalla radice del progetto con  pyinstaller --noconfirm build/umt.spec
# Windows/Linux: un unico file eseguibile portatile (si può tenere sulla chiavetta).
# macOS: WolmutiMigrationTool.app (universal2 se UMT_ARCH=universal2, con Python universal2)
import os
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

radice = Path(SPECPATH).parent
# Moduli Qt che Wolmuti Migration Tool non usa: escluderli dimezza la dimensione
QT_INUTILI = ["QtWebEngineCore", "QtWebEngineWidgets", "QtWebEngineQuick", "QtWebChannel",
              "QtQuick", "QtQuick3D", "QtQml", "QtQuickWidgets", "Qt3DCore", "Qt3DRender",
              "QtMultimedia", "QtMultimediaWidgets", "QtCharts", "QtDataVisualization",
              "QtPdf", "QtPdfWidgets", "QtSql", "QtTest", "QtBluetooth", "QtNfc",
              "QtPositioning", "QtLocation", "QtSensors", "QtSerialPort", "QtDesigner",
              "QtOpenGL", "QtOpenGLWidgets", "QtNetwork", "QtXml"]

a = Analysis([str(radice / "build" / "avvio.py")], pathex=[str(radice)],
             datas=[(str(radice / "umt" / "dati"), "umt/dati")],
             hiddenimports=["umt.gui", "umt.gui_beta", "umt.offline", "umt.wolmuti", "umt.registro"]
                           + collect_submodules("regipy") + collect_submodules("umt"),
             excludes=["tkinter"] + [f"PySide6.{m}" for m in QT_INUTILI])
pyz = PYZ(a.pure)

NOME = "WolmutiMigrationTool"
ICONA = str(radice / "umt" / "dati" / "marchio" / "logo.png")
if sys.platform == "darwin":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=NOME, console=False,
              target_arch=os.environ.get("UMT_ARCH") or None, icon=ICONA)
    coll = COLLECT(exe, a.binaries, a.datas, name=NOME)
    app = BUNDLE(coll, name=f"{NOME}.app", icon=ICONA, bundle_identifier="com.wolmuti.migrationtool",
                 info_plist={"NSHighResolutionCapable": True, "CFBundleDisplayName": "Wolmuti Migration Tool",
                             "NSHumanReadableCopyright": "© 2026 Fly System di Toto Alex – wolmuti",
                             "NSAppleEventsUsageDescription":
                                 "Wolmuti Migration Tool legge e imposta lo sfondo della scrivania."})
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name=NOME, icon=ICONA,
              console=False, upx=False, runtime_tmpdir=None)
