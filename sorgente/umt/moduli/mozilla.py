"""Profili Mozilla (Firefox e Thunderbird): sono gli unici portabili al 100% tra
Windows, macOS e Linux, password salvate comprese (key4.db + logins.json)."""
from __future__ import annotations
from ..i18n import _

import configparser
import io
import random
import re
import shutil
import string
from pathlib import Path

from .base import Elemento, esporta_albero, importa_albero
from ..sistema import WINDOWS, MAC, LINUX, dimensione_cartella

ESCLUDI_DIR = {"cache2", "startupcache", "thumbnails", "crashes", "minidumps",
               "datareporting", "saved-telemetry-pings", "shader-cache", "jumplistcache",
               "safebrowsing", "offlinecache", "gmp-widevinecdm", "gmp-gmpopenh264",
               "pending pings", "cache"}
ESCLUDI_FILE = {"lock", "parent.lock", ".parentlock", "compatibility.ini",
                "addonstartup.json.lz4", "startupcache"}

APPS = {
    "firefox": {
        "nome": "Firefox",
        WINDOWS: lambda p: [p.appdata / "Mozilla" / "Firefox"],
        MAC: lambda p: [p.app_support / "Firefox"],
        LINUX: lambda p: [p.home / ".mozilla" / "firefox",
                          p.home / "snap" / "firefox" / "common" / ".mozilla" / "firefox",
                          p.home / ".var" / "app" / "org.mozilla.firefox" / ".mozilla" / "firefox"],
    },
    "thunderbird": {
        "nome": "Thunderbird",
        WINDOWS: lambda p: [p.appdata / "Thunderbird"],
        MAC: lambda p: [p.home / "Library" / "Thunderbird"],
        LINUX: lambda p: [p.home / ".thunderbird",
                          p.home / "snap" / "thunderbird" / "common" / ".thunderbird",
                          p.home / ".var" / "app" / "org.mozilla.Thunderbird" / ".thunderbird"],
    },
}


def _leggi_ini(f: Path) -> configparser.ConfigParser:
    c = configparser.ConfigParser(interpolation=None, strict=False)
    c.optionxform = str  # mantiene maiuscole (IsRelative, Path…)
    if f.is_file():
        c.read_string(f.read_text(encoding="utf-8", errors="replace"))
    return c


def _scrivi_ini(c: configparser.ConfigParser, f: Path) -> None:
    buf = io.StringIO()
    c.write(buf, space_around_delimiters=False)
    f.write_text(buf.getvalue(), encoding="utf-8")


def trova_profili(app: str, profilo) -> list[dict]:
    out = []
    for radice in APPS[app][profilo.os](profilo):
        ini = _leggi_ini(radice / "profiles.ini")
        default_install = {ini[s].get("Default") for s in ini.sections() if s.startswith("Install")}
        for s in ini.sections():
            if not s.startswith("Profile"):
                continue
            sec = ini[s]
            rel = sec.get("IsRelative", "1") == "1"
            path = (radice / sec.get("Path", "")) if rel else Path(sec.get("Path", ""))
            if not path.is_dir():
                continue
            out.append({"nome": sec.get("Name", path.name), "percorso": str(path),
                        "predefinito": sec.get("Path") in default_install or sec.get("Default") == "1"})
    return out


def rileva(app: str, profilo, descr: str) -> list[Elemento]:
    out = []
    for i, pr in enumerate(trova_profili(app, profilo)):
        size, n = dimensione_cartella(Path(pr["percorso"]),
                                      lambda nm, d: nm.lower() in (ESCLUDI_DIR if d else ESCLUDI_FILE))
        nome = APPS[app]["nome"]
        out.append(Elemento(
            id=f"{app}-{i}", nome=_(f"{nome} – profilo «{pr['nome']}»"), dimensione=size, n_file=n,
            predefinito=pr["predefinito"] or size > 1_000_000,
            nota=_(f"{descr} Chiudi {nome} prima di procedere."),
            dettagli={"app": app, "percorso": pr["percorso"], "nome_profilo": pr["nome"]}))
    return out


def esporta(el: Elemento, dest: Path, ctx) -> dict:
    r = esporta_albero(Path(el.dettagli["percorso"]), dest, ctx,
                       escludi_dir=lambda n: n.lower() in ESCLUDI_DIR,
                       escludi_file=lambda n: n.lower() in ESCLUDI_FILE)
    d = el.to_dict()
    d["dettagli"] = {**el.dettagli, "mappa_nomi": r["mappa_nomi"]}
    d["dimensione"], d["n_file"] = r["byte"], r["file"]
    return d


_PREF = re.compile(r'^user_pref\("([^"]+)",\s*"(.*)"\);\s*$')
_PREF_ASSOLUTE = {"browser.download.dir", "browser.download.lastDir", "browser.cache.disk.parent_directory"}


def ripulisci_prefs(prefs: Path) -> int:
    """Toglie da prefs.js i percorsi assoluti del vecchio sistema: Firefox/Thunderbird
    useranno le varianti relative al profilo (…-rel) o i valori predefiniti."""
    if not prefs.is_file():
        return 0
    righe = prefs.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    chiavi = {m.group(1) for r in righe if (m := _PREF.match(r))}
    tenute, tolte = [], 0
    for r in righe:
        m = _PREF.match(r)
        if m:
            k = m.group(1)
            if (k + "-rel" in chiavi) or k in _PREF_ASSOLUTE:
                tolte += 1
                continue
        tenute.append(r)
    if tolte:
        shutil.copy2(prefs, prefs.with_name("prefs.js.bak-umt"))
        prefs.write_text("".join(tenute), encoding="utf-8")
    return tolte


def radice_destinazione(app: str, profilo) -> Path:
    radici = APPS[app][profilo.os](profilo)
    for r in radici:                       # preferisce l'installazione già esistente (snap/flatpak)
        if (r / "profiles.ini").is_file():
            return r
    for r in radici:
        if r.is_dir():
            return r
    return radici[0]


def installa_profilo(el: Elemento, src: Path, profilo, ctx, nome_origine: str,
                     predefinito: bool = True) -> Path:
    app = el.dettagli["app"]
    radice = radice_destinazione(app, profilo)
    rnd = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    sotto = "Profiles/" if profilo.os in (WINDOWS, MAC) else ""
    rel = f"{sotto}{rnd}.migrato"
    dest = radice / rel
    r = importa_albero(src, dest, el.dettagli.get("mappa_nomi", {}), ctx)
    ripulisci_prefs(dest / "prefs.js")

    ini_f = radice / "profiles.ini"
    ini = _leggi_ini(ini_f)
    if ini_f.is_file():
        shutil.copy2(ini_f, ini_f.with_name("profiles.ini.bak-umt"))
    if not ini.has_section("General"):
        ini.add_section("General")
    ini["General"]["StartWithLastProfile"] = "1"
    ini["General"].setdefault("Version", "2")
    n = 0
    while ini.has_section(f"Profile{n}"):
        n += 1
    nome = _(f"Migrato da {nome_origine}") if nome_origine else "Migrato"
    if predefinito:
        for s in ini.sections():
            if s.startswith("Profile"):
                ini[s].pop("Default", None)
            if s.startswith("Install"):
                ini[s]["Default"] = rel
    ini[f"Profile{n}"] = {"Name": f"{nome} – {el.dettagli.get('nome_profilo', '')}".strip(" –"),
                          "IsRelative": "1", "Path": rel}
    if predefinito:
        ini[f"Profile{n}"]["Default"] = "1"
    radice.mkdir(parents=True, exist_ok=True)
    _scrivi_ini(ini, ini_f)

    inst_f = radice / "installs.ini"            # Firefox moderno: profilo predefinito per installazione
    if predefinito and inst_f.is_file():
        shutil.copy2(inst_f, inst_f.with_name("installs.ini.bak-umt"))
        inst = _leggi_ini(inst_f)
        for s in inst.sections():
            inst[s]["Default"] = rel
        _scrivi_ini(inst, inst_f)
    return dest
