# PyInstaller: eseguire dalla radice del progetto con  pyinstaller --noconfirm build/umt.spec
# Windows/Linux: un unico file eseguibile portatile (si può tenere sulla chiavetta).
# macOS: UniversalMigrationTool.app
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

radice = Path(SPECPATH).parent
# Moduli Qt che Universal Migration Tool non usa: escluderli dimezza la dimensione
QT_INUTILI = ["QtWebEngineCore", "QtWebEngineWidgets", "QtWebEngineQuick", "QtWebChannel",
              "QtQuick", "QtQuick3D", "QtQml", "QtQuickWidgets", "Qt3DCore", "Qt3DRender",
              "QtMultimedia", "QtMultimediaWidgets", "QtCharts", "QtDataVisualization",
              "QtPdf", "QtPdfWidgets", "QtSql", "QtTest", "QtBluetooth", "QtNfc",
              "QtPositioning", "QtLocation", "QtSensors", "QtSerialPort", "QtDesigner",
              "QtOpenGL", "QtOpenGLWidgets", "QtSvg", "QtNetwork", "QtXml"]

a = Analysis([str(radice / "build" / "avvio.py")], pathex=[str(radice)],
             datas=[(str(radice / "umt" / "dati"), "umt/dati")],
             hiddenimports=["umt.gui", "umt.gui_beta", "umt.offline", "umt.wolmuti", "umt.registro"]
                           + collect_submodules("regipy") + collect_submodules("umt"),
             excludes=["tkinter"] + [f"PySide6.{m}" for m in QT_INUTILI])
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="UniversalMigrationTool", console=False)
    coll = COLLECT(exe, a.binaries, a.datas, name="UniversalMigrationTool")
    app = BUNDLE(coll, name="UniversalMigrationTool.app", bundle_identifier="com.universalmigrationtool.app",
                 info_plist={"NSHighResolutionCapable": True,
                             "NSAppleEventsUsageDescription":
                                 "Universal Migration Tool legge e imposta lo sfondo della scrivania."})
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="UniversalMigrationTool",
              console=False, upx=False, runtime_tmpdir=None)
