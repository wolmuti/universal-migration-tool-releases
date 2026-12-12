"""Browser: preferiti di Chrome/Edge/Brave/Vivaldi/Opera/Safari (convertiti in HTML,
importabili in qualunque browser) e profilo completo di Firefox."""
from __future__ import annotations
from ..i18n import _

import html
import json
import plistlib
import shutil
from pathlib import Path

from .base import Modulo, Elemento, scrivi_nel_pacchetto
from . import mozilla
from ..sistema import WINDOWS, MAC, LINUX

CHROMIUM = {
    "chrome": ("Google Chrome", {
        WINDOWS: lambda p: [p.localappdata / "Google/Chrome/User Data"],
        MAC: lambda p: [p.app_support / "Google/Chrome"],
        LINUX: lambda p: [p.config / "google-chrome"]}),
    "chromium": ("Chromium", {
        WINDOWS: lambda p: [p.localappdata / "Chromium/User Data"],
        MAC: lambda p: [p.app_support / "Chromium"],
        LINUX: lambda p: [p.config / "chromium", p.home / "snap/chromium/common/chromium",
                          p.home / ".var/app/org.chromium.Chromium/config/chromium"]}),
    "edge": ("Microsoft Edge", {
        WINDOWS: lambda p: [p.localappdata / "Microsoft/Edge/User Data"],
        MAC: lambda p: [p.app_support / "Microsoft Edge"],
        LINUX: lambda p: [p.config / "microsoft-edge"]}),
    "brave": ("Brave", {
        WINDOWS: lambda p: [p.localappdata / "BraveSoftware/Brave-Browser/User Data"],
        MAC: lambda p: [p.app_support / "BraveSoftware/Brave-Browser"],
        LINUX: lambda p: [p.config / "BraveSoftware/Brave-Browser"]}),
    "vivaldi": ("Vivaldi", {
        WINDOWS: lambda p: [p.localappdata / "Vivaldi/User Data"],
        MAC: lambda p: [p.app_support / "Vivaldi"],
        LINUX: lambda p: [p.config / "vivaldi"]}),
    "opera": ("Opera", {
        WINDOWS: lambda p: [p.appdata / "Opera Software/Opera Stable"],
        MAC: lambda p: [p.app_support / "com.operasoftware.Opera"],
        LINUX: lambda p: [p.config / "opera"]}),
}

NOTA_PASSWORD = (_("Le password di {b} sono cifrate dal sistema operativo e non si possono copiare: "
                 "sul vecchio PC esportale in CSV (Gestore password › Impostazioni › Esporta) "
                 "oppure attiva la sincronizzazione con l'account."))

ISTRUZIONI_IMPORT = {
    "Google Chrome": _("Chrome: menu ⋮ › Preferiti ed elenchi › Importa preferiti e impostazioni › File HTML"),
    "Microsoft Edge": _("Edge: edge://settings/importData › Importa da: File HTML preferiti"),
    "Firefox": _("Firefox: Ctrl/Cmd+Maiusc+O › Importa e backup › Importa segnalibri da HTML"),
    "Safari": _("Safari: Archivio › Importa da › File HTML dei segnalibri"),
}


# ---------------------------------------------------------------------------
def _profili_chromium(radice: Path) -> list[tuple[str, str, Path]]:
    """[(cartella_profilo, nome_visualizzato, file Bookmarks)]"""
    out = []
    if (radice / "Bookmarks").is_file():                 # Opera: niente sottoprofili
        out.append(("Default", "Predefinito", radice / "Bookmarks"))
    nomi = {}
    try:
        ls = json.loads((radice / "Local State").read_text(encoding="utf-8"))
        nomi = {k: v.get("name", k) for k, v in ls.get("profile", {}).get("info_cache", {}).items()}
    except Exception:
        pass
    if radice.is_dir():
        for d in sorted(radice.iterdir()):
            if d.is_dir() and (d.name == "Default" or d.name.startswith("Profile ")) \
                    and (d / "Bookmarks").is_file():
                out.append((d.name, nomi.get(d.name, d.name), d / "Bookmarks"))
    return out


def _conta_chromium(nodo: dict) -> int:
    if nodo.get("type") == "url":
        return 1
    return sum(_conta_chromium(c) for c in nodo.get("children", []))


def _albero_chromium(dati: dict) -> list[dict]:
    """Normalizza in [{'titolo', 'url'} | {'titolo', 'figli'}]."""
    def conv(n):
        if n.get("type") == "url":
            return {"titolo": n.get("name", ""), "url": n.get("url", "")}
        return {"titolo": n.get("name", ""), "figli": [conv(c) for c in n.get("children", [])]}
    radici = dati.get("roots", {})
    etichette = {"bookmark_bar": _("Barra dei preferiti"), "other": _("Altri preferiti"),
                 "synced": _("Preferiti sul cellulare")}
    out = []
    for k, et in etichette.items():
        if k in radici and radici[k].get("children"):
            nodo = conv(radici[k])
            nodo["titolo"] = et
            nodo["barra"] = k == "bookmark_bar"
            out.append(nodo)
    return out


def _albero_safari(pl: dict) -> list[dict]:
    def conv(n):
        t = n.get("WebBookmarkType")
        if t == "WebBookmarkTypeLeaf":
            return {"titolo": n.get("URIDictionary", {}).get("title", ""), "url": n.get("URLString", "")}
        if t == "WebBookmarkTypeList":
            if n.get("Title") == "com.apple.ReadingList":
                titolo = _("Elenco lettura")
            else:
                titolo = {"BookmarksBar": _("Barra dei preferiti"), "BookmarksMenu": _("Menu preferiti")}.get(
                    n.get("Title", ""), n.get("Title", ""))
            return {"titolo": titolo, "figli": [c for c in map(conv, n.get("Children", [])) if c],
                    "barra": n.get("Title") == "BookmarksBar"}
        return None
    radice = conv(pl)
    return [c for c in (radice or {}).get("figli", []) if c.get("figli") or c.get("url")]


def _conta(albero: list[dict]) -> int:
    return sum(1 if "url" in n else _conta(n.get("figli", [])) for n in albero)


def html_preferiti(albero: list[dict], titolo: str = "Preferiti") -> str:
    """Formato 'Netscape Bookmark File', lo standard che tutti i browser sanno importare."""
    righe = ["<!DOCTYPE NETSCAPE-Bookmark-file-1>",
             '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
             f"<TITLE>{html.escape(titolo)}</TITLE>", f"<H1>{html.escape(titolo)}</H1>", "<DL><p>"]

    def scrivi(nodi, liv):
        ind = "    " * liv
        for n in nodi:
            if "url" in n:
                righe.append(f'{ind}<DT><A HREF="{html.escape(n["url"], quote=True)}">'
                             f'{html.escape(n["titolo"] or n["url"])}</A>')
            else:
                extra = ' PERSONAL_TOOLBAR_FOLDER="true"' if n.get("barra") else ""
                righe.append(f"{ind}<DT><H3{extra}>{html.escape(n['titolo'])}</H3>")
                righe.append(f"{ind}<DL><p>")
                scrivi(n.get("figli", []), liv + 1)
                righe.append(f"{ind}</DL><p>")
    scrivi(albero, 1)
    righe.append("</DL><p>")
    return "\n".join(righe) + "\n"


# ---------------------------------------------------------------------------
class ModuloBrowser(Modulo):
    id = "browser"
    nome = _("Browser")
    descrizione = _("Preferiti di tutti i browser; profilo completo di Firefox (anche password)")

    def rileva(self, profilo) -> list[Elemento]:
        out: list[Elemento] = []
        for bid, (bnome, radici) in CHROMIUM.items():
            for radice in radici[profilo.os](profilo):
                for cart, nome_prof, f in _profili_chromium(radice):
                    try:
                        n = _conta_chromium({"children": list(
                            json.loads(f.read_text(encoding="utf-8"))["roots"].values())})
                    except Exception:
                        continue
                    suff = "" if nome_prof in ("Default", "Predefinito", "Persona 1", "Person 1") \
                        else f" ({nome_prof})"
                    out.append(Elemento(
                        id=f"{bid}-{len(out)}", nome=_(f"{bnome}{suff} – {n} preferiti"),
                        dimensione=f.stat().st_size, n_file=1, predefinito=n > 0,
                        nota=NOTA_PASSWORD.format(b=bnome),
                        dettagli={"tipo": "chromium", "browser": bnome, "profilo": nome_prof,
                                  "file": str(f)}))
        if profilo.os == MAC:
            f = profilo.home / "Library/Safari/Bookmarks.plist"
            try:
                with open(f, "rb") as fh:
                    albero = _albero_safari(plistlib.load(fh))
                out.append(Elemento(id="safari", nome=_(f"Safari – {_conta(albero)} preferiti"),
                                    dimensione=f.stat().st_size, n_file=1,
                                    nota=_("Le password di Safari restano nel Portachiavi iCloud."),
                                    dettagli={"tipo": "safari", "browser": "Safari", "file": str(f)}))
            except PermissionError:
                out.append(Elemento(id="safari", nome=_("Safari – preferiti"), predefinito=False,
                                    nota=_("macOS blocca l'accesso: concedi a Universal Migration Tool "
                                         "'Accesso completo al disco' in Impostazioni › Privacy e sicurezza."),
                                    dettagli={"tipo": "safari", "browser": "Safari", "file": str(f),
                                              "bloccato": True}))
            except (FileNotFoundError, Exception):
                pass
        out += mozilla.rileva("firefox", profilo,
                              _("Preferiti, password, cronologia, estensioni e impostazioni."))
        return out

    def esporta(self, profilo, elementi, pacchetto, ctx) -> dict:
        base = pacchetto.dati_modulo(self.id)
        sez = {"elementi": []}
        for el in elementi:
            ctx.controlla()
            ctx.messaggio(el.nome)
            if el.dettagli.get("app") == "firefox":
                sez["elementi"].append(mozilla.esporta(el, base / el.id, ctx))
                ctx.esito("ok", _(f"{el.nome}: profilo esportato"))
                continue
            try:
                if el.dettagli["tipo"] == "chromium":
                    dati = json.loads(Path(el.dettagli["file"]).read_text(encoding="utf-8"))
                    albero = _albero_chromium(dati)
                else:
                    with open(el.dettagli["file"], "rb") as fh:
                        albero = _albero_safari(plistlib.load(fh))
            except Exception as e:
                ctx.esito("errore", _(f"{el.nome}: impossibile leggere i preferiti ({e})"))
                continue
            scrivi_nel_pacchetto(base / f"{el.id}.html", html_preferiti(
                albero, _(f"Preferiti {el.dettagli['browser']}")).encode("utf-8"), ctx)
            scrivi_nel_pacchetto(base / f"{el.id}.json",
                                 json.dumps(albero, ensure_ascii=False).encode("utf-8"), ctx)
            ctx.avanza(el.dimensione)
            sez["elementi"].append(el.to_dict())
            ctx.esito("ok", _(f"{el.nome}: esportati"))
        return sez

    def anteprima(self, profilo, sezione, scelti, pacchetto, opzioni) -> list[str]:
        righe = []
        dest_html = profilo.cartella("documenti") / _("Preferiti dal vecchio PC")
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            if el.dettagli.get("app") == "firefox":
                righe.append(_(f"{el.nome} → nuovo profilo predefinito in "
                             f"{mozilla.radice_destinazione('firefox', profilo)} "
                             "(l'eventuale profilo attuale resta disponibile in about:profiles)"))
            else:
                righe.append(_(f"{el.nome} → file HTML in {dest_html}, da importare nel browser"))
        return righe

    def importa(self, profilo, sezione, scelti, pacchetto, ctx, opzioni) -> None:
        base = pacchetto.dati / self.id
        dest_html = profilo.cartella("documenti") / _("Preferiti dal vecchio PC")
        file_html = []
        password_chromium = set()
        for el in self.elementi_importabili(sezione):
            if el.id not in scelti:
                continue
            ctx.controlla()
            if el.dettagli.get("app") == "firefox":
                dest = mozilla.installa_profilo(el, base / el.id, profilo, ctx,
                                                pacchetto.manifest["origine"].get("computer", ""))
                ctx.esito("ok", _(f"{el.nome}: installato come profilo predefinito di Firefox"),
                          [str(dest)])
                ctx.esito("azione", _("Firefox: apri Firefox, preferiti, password e estensioni sono già lì. "
                          "Se vedi un profilo vuoto, vai su about:profiles e scegli «Imposta come "
                          "profilo predefinito» sul profilo «Migrato da…»."))
                continue
            src = base / f"{el.id}.html"
            if not src.is_file():
                ctx.esito("errore", _(f"{el.nome}: dati mancanti nel pacchetto"))
                continue
            dest_html.mkdir(parents=True, exist_ok=True)
            nome = f"{el.dettagli['browser']}"
            if el.dettagli.get("profilo") not in (None, "Default", "Predefinito", "Persona 1", "Person 1"):
                nome += f" - {el.dettagli['profilo']}"
            dest = dest_html / f"{nome}.html".replace("/", "_")
            shutil.copyfile(src, dest)
            ctx.avanza(el.dimensione)
            file_html.append(str(dest))
            if el.dettagli["tipo"] == "chromium":
                password_chromium.add(el.dettagli["browser"])
        if file_html:
            ctx.esito("ok", _(f"Preferiti salvati in «{dest_html}»"), file_html)
            ctx.esito("azione", _("Importa i preferiti nel browser che userai: ")
                      + " · ".join(ISTRUZIONI_IMPORT.values()))
        for b in sorted(password_chromium):
            ctx.esito("azione", _(f"Password di {b}: ") + NOTA_PASSWORD.format(b=b).split(": ", 1)[1]
                      + _(" Poi importa il CSV nel gestore password del nuovo browser."))
