"""Prepara i file che accompagnano ogni versione (policy 9):
LICENZA-LICENSE.txt (condizioni in tutte le lingue, componenti, GPL) e SHA256.txt.
Uso: python tools/file_versione.py CARTELLA_VERSIONE"""
import hashlib
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
LEGALE = RADICE / "umt" / "dati" / "legale"
ORDINE = ["CONDIZIONI-IT.txt", "CONDITIONS-EN.txt", "CONDITIONS-FR.txt", "CONDICOES-PT.txt", "CONDICIONES-ES.txt",
          "THIRD-PARTY.txt", "LICENSE-GPL3.txt"]


def licenza(cartella: Path) -> Path:
    parti = ["WOLMUTI MIGRATION TOOL – LICENZA / LICENSE / LICENCE / LICENÇA / LICENCIA\n"
             "© 2026 Fly System di Toto Alex – wolmuti · support@wolmuti.com · https://wolmuti.com\n"
             "In caso di differenze tra le lingue vale il testo italiano. / In case of differences the Italian text prevails.\n"]
    for nome in ORDINE:
        parti.append("\n" + "=" * 78 + f"\n{nome}\n" + "=" * 78 + "\n\n" + (LEGALE / nome).read_text(encoding="utf-8"))
    f = cartella / "LICENZA-LICENSE.txt"
    f.write_text("".join(parti), encoding="utf-8")
    return f


def impronte(cartella: Path) -> Path:
    righe = []
    for f in sorted(cartella.iterdir()):
        if f.is_file() and f.name != "SHA256.txt":
            righe.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}")
    out = cartella / "SHA256.txt"
    out.write_text("\n".join(righe) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    c = Path(sys.argv[1])
    print(licenza(c), impronte(c))
