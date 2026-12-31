"""Controllo delle traduzioni: elenca i testi da tradurre (in _() o N_()) e quelli che mancano
in ogni file di lingua. Uso: python tools/traduzioni.py [--json mancanti.json]"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
DATI = RADICE / "umt" / "dati"


def _modello(n):
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return n.value
    if isinstance(n, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values)
    return None


def testi() -> dict[str, str]:
    """{testo italiano: file in cui compare}"""
    out = {}
    for f in sorted((RADICE / "umt").rglob("*.py")):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("_", "N_") and n.args:
                t = _modello(n.args[0])
                if t and t.strip():
                    out.setdefault(t, f.relative_to(RADICE).as_posix())
    return out


# errori scritti negli script PowerShell: throw 'testo' oppure throw ('testo' + $valore + 'testo')
_THROW = re.compile(r"throw\s+(\((?:'(?:[^']|'')*'|[^()'])*\)|'(?:[^']|'')*')")


def testi_powershell() -> list[str]:
    """Messaggi d'errore degli script PowerShell, che la finestra mostra con _(): {} = valore."""
    out = []
    for f in sorted((RADICE / "umt" / "windows").glob("*.py")):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            for m in _THROW.finditer(_modello(n) or ""):
                pezzi = [p.strip() for p in re.split(r"('(?:[^']|'')*')", m.group(1).strip("()")) if p.strip()]
                t = "".join(p[1:-1].replace("''", "'") if p[0] == "'" else "{}" for p in pezzi if p != "+")
                if t not in out:
                    out.append(t)
    return out


def testi_catalogo() -> list[str]:
    """Note e nomi con una spiegazione tra parentesi nel catalogo dei programmi."""
    out = []
    for v in json.loads((DATI / "equivalenti.json").read_text(encoding="utf-8"))["app"]:
        out += (v.get("nota") or {}).values()
        out += [n for o in ("windows", "mac", "linux") if "(" in (n := (v.get(o) or {}).get("nome", ""))]
    return list(dict.fromkeys(out))


def mancanti() -> dict[str, list[str]]:
    from umt.i18n import LINGUE
    tutti = [*testi(), *testi_powershell(), *testi_catalogo()]
    out = {}
    for lingua in LINGUE:
        if lingua == "it":
            continue
        try:
            tab = json.loads((DATI / f"{lingua}.json").read_text(encoding="utf-8"))["testi"]
        except (OSError, ValueError, KeyError):
            tab = {}
        out[lingua] = [t for t in tutti if t not in tab]
    return out


if __name__ == "__main__":
    sys.path.insert(0, str(RADICE))
    m = mancanti()
    for l, v in m.items():
        print(l, len(v))
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if any(m.values()) else 0)
