"""Crea file di prova nelle cartelle VERE dell'utente del computer (runner di GitHub)."""
import hashlib, json, os, platform, plistlib, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from umt.sistema import Profilo

p = Profilo.corrente()
s = {"Windows": "windows", "Darwin": "mac"}.get(platform.system(), "linux")
base = p.cartella("documenti") / f"UMT-prova-{s}"
base.mkdir(parents=True, exist_ok=True)
(base / "rapporto.txt").write_text(f"creato su {s}", encoding="utf-8")
(base / "àèìòù € ü.txt").write_text("unicode", encoding="utf-8")
(base / "sotto" / "cartella" / "profonda").mkdir(parents=True, exist_ok=True)
(base / "sotto" / "cartella" / "profonda" / "dato.csv").write_text("a;b\n1;2\n", encoding="utf-8")
grande = os.urandom(30 * 1024 * 1024)
(base / "file grande.bin").write_bytes(grande)
attesi = {"sha_grande": hashlib.sha256(grande).hexdigest(), "os": s}
if s == "linux":
    (base / "Foto.jpg").write_text("A"); (base / "foto.jpg").write_text("B")
    (base / "nota: importante?.txt").write_text("C")
    (base / "Sito.desktop").write_text("[Desktop Entry]\nType=Link\nName=Sito\nURL=https://wolmuti.com\n")
elif s == "mac":
    with open(base / "Sito.webloc", "wb") as f:
        plistlib.dump({"URL": "https://wolmuti.com"}, f)
else:
    (base / "Sito.url").write_text("[InternetShortcut]\r\nURL=https://wolmuti.com\r\n")
(p.cartella("desktop")).mkdir(parents=True, exist_ok=True)
(p.cartella("desktop") / f"UMT-desktop-{s}.txt").write_text("scrivania", encoding="utf-8")
Path("attesi.json").write_text(json.dumps(attesi))
print("Dati di prova creati in", base)
