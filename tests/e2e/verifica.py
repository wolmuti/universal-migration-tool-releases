"""Controlla, sul computer di arrivo, i file arrivati da un pacchetto di un altro sistema."""
import hashlib, json, platform, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from umt.sistema import Profilo

origine, sotto, attesi_f = sys.argv[1], sys.argv[2], sys.argv[3]
attesi = json.loads(Path(attesi_f).read_text())
p = Profilo.corrente()
dest = {"Windows": "windows", "Darwin": "mac"}.get(platform.system(), "linux")
doc = p.cartella("documenti") / sotto / f"UMT-prova-{origine}"
err = []
def ok(c, m):
    if not c: err.append(m)
ok((doc / "rapporto.txt").read_text(encoding="utf-8") == f"creato su {origine}", "rapporto.txt")
ok((doc / "àèìòù € ü.txt").is_file(), "nome unicode")
ok((doc / "sotto/cartella/profonda/dato.csv").is_file(), "sottocartelle")
ok(hashlib.sha256((doc / "file grande.bin").read_bytes()).hexdigest() == attesi["sha_grande"], "file grande integro")
ok((p.cartella("desktop") / sotto / f"UMT-desktop-{origine}.txt").is_file(), "scrivania")
nomi = {x.name for x in doc.iterdir()}
link = {"windows": "Sito.url", "mac": "Sito.webloc", "linux": "Sito.desktop"}[dest]
ok(link in nomi, f"collegamento web convertito in {link} (trovati: {sorted(nomi)})")
if origine == "linux":
    # Foto.jpg e foto.jpg non possono convivere: uno dei due diventa «… (2).jpg» (l'ordine dipende dal disco)
    foto = sorted(n for n in nomi if n.lower() in ("foto.jpg", "foto (2).jpg"))
    ok(len(foto) == 2 and sorted((doc / n).read_text() for n in foto) == ["A", "B"],
       f"maiuscole/minuscole (trovati: {sorted(nomi)})")
    atteso = "nota_ importante_.txt" if dest == "windows" else "nota_ importante?.txt"
    ok(atteso in nomi, f"nome adattato {atteso}")
print(f"{origine} -> {dest}:", "OK" if not err else "ERRORI")
for e in err:
    print("  -", e)
sys.exit(1 if err else 0)
