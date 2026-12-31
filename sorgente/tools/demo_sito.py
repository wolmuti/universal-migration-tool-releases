"""Immagini della demo sul sito, in cinque lingue, dalle schermate vere del programma.
Uso: QT_SCALE_FACTOR=2 UMT_LINGUA=<lingua> python tools/schermate.py CARTELLA/<lingua>   (una volta per lingua)
     python tools/demo_sito.py CARTELLA [USCITA]      (di solito docs/sito/demo)
Le immagini vanno nella libreria media di wolmuti.com: demo-wmt-<schermata>-<lingua>.webp."""
import sys
from pathlib import Path
from PIL import Image

SCHERMATE = {"start": "02_benvenuto", "choose": "03_scelta", "save": "04_destinazione", "prev": "05_anteprima_export",
             "pack": "11_pacchetto", "imp": "12_scelta_import", "prev2": "13_anteprima_import", "done": "14_fine_import",
             "dom": "09_dominio", "dom2": "10_dominio_anteprima"}
da = Path(sys.argv[1])
a = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[1] / "docs" / "sito" / "demo"
a.mkdir(parents=True, exist_ok=True)
for lingua in ("it", "en", "fr", "pt", "es"):
    for k, nome in SCHERMATE.items():
        Image.open(da / lingua / f"{nome}.png").convert("RGB").save(a / f"demo-wmt-{k}-{lingua}.webp", quality=84, method=6)
print("Demo in", a)
