"""Report finale in HTML da lasciare al cliente (stampabile)."""
from __future__ import annotations
from .i18n import _
from . import i18n

import datetime as dt
import html
import json
from pathlib import Path

from .sistema import NOMI_OS
from .compat import nome_libero

MARCHIO = Path(__file__).resolve().parent / "dati" / "marchio.json"


def marchio() -> dict:
    try:
        return json.loads(MARCHIO.read_text(encoding="utf-8"))
    except Exception:
        return {}


CSS = """
:root{--ink:#0B1F3A;--muted:#4F5B70;--line:#DCE3EC;--ok:#1F7A4D;--warn:#8A3A00;--err:#A32A15;--acc:#1C74BD}
*{box-sizing:border-box}body{font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);
max-width:880px;margin:32px auto;padding:0 20px}
h1{font-size:26px;margin:0}h2{font-size:18px;margin:28px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line)}
.sub{color:var(--muted)}.card{border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:8px 0}
.azione{border-left:4px solid var(--acc)}.ok{border-left:4px solid var(--ok)}
.avviso{border-left:4px solid var(--warn)}.errore{border-left:4px solid var(--err)}
.tag{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
label{display:flex;gap:10px;align-items:flex-start;cursor:pointer}input[type=checkbox]{margin-top:4px;transform:scale(1.2)}
details{margin-top:6px}summary{cursor:pointer;color:var(--muted)}ul{margin:6px 0 0 18px;padding:0}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{text-align:left;padding:7px 6px;border-bottom:1px solid var(--line);vertical-align:top}
code{background:#f3f5f9;padding:1px 5px;border-radius:4px;font-size:12.5px;word-break:break-all}
.brand{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap}
footer{margin-top:36px;color:var(--muted);font-size:13px}
@media print{input[type=checkbox]{transform:none}details{display:block}details>*{display:block}}
"""


def genera_html(profilo, pkg, ctx) -> str:
    o = pkg.manifest.get("origine", {})
    m = marchio()
    e = html.escape
    oggi = dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    parti = [f"<!DOCTYPE html><html lang='{i18n.LINGUA}'><head><meta charset='utf-8'>"
             f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
             f"<title>{_('Report di migrazione')}</title><style>{CSS}</style></head><body>",
             _("<div class='brand'><div><h1>Report di migrazione</h1>"),
             _(f"<div class='sub'>Da <b>{e(o.get('computer') or _('vecchio PC'))}</b> "
             f"({e(o.get('nome_os', ''))}) a <b>{e(profilo.nome_computer or _('nuovo PC'))}</b> "
             f"({e(NOMI_OS[profilo.os])}) · {oggi}</div></div>")]
    if m.get("nome"):
        parti.append(f"<div class='sub' style='text-align:right'><b>{e(m['nome'])}</b><br>"
                     f"{e(m.get('contatti', ''))}</div>")
    parti.append("</div>")

    def blocco(es, con_check=False):
        det = ""
        if es.dettagli:
            det = (_("<details><summary>Dettagli ({})</summary><ul>").format(len(es.dettagli))
                   + "".join(f"<li>{e(str(d))}</li>" for d in es.dettagli) + "</ul></details>")
        testo = f"<span class='tag'>{e(es.modulo)}</span><div>{e(es.testo)}</div>{det}"
        if con_check:
            testo = f"<label><input type='checkbox'><div>{testo}</div></label>"
        return f"<div class='card {es.livello}'>{testo}</div>"

    azioni = [x for x in ctx.esiti if x.livello == "azione" and x.modulo != _("Programmi")]
    if azioni:
        parti.append(_("<h2>Cosa fare adesso</h2>"))
        parti += [blocco(x, True) for x in azioni]

    progr = [p for p in ctx.programmi if not p["installato"]]
    if progr:
        from .moduli.app import comando
        parti.append(_(f"<h2>Programmi da installare su {e(NOMI_OS[profilo.os])}</h2>"
                     "<table><tr><th></th><th>Sul vecchio PC</th><th>Sul nuovo</th><th>Come</th></tr>"))
        for p in progr:
            c = comando(p, profilo.os)
            come = f"<code>{e(' '.join(c))}</code>" if c else (
                f"<a href='{e(p['dest']['url'])}'>{e(p['dest']['url'])}</a>" if p["dest"].get("url") else "")
            nota = f"<div class='sub'>{e(p['nota'])}</div>" if p["nota"] else ""
            parti.append(f"<tr><td><input type='checkbox'></td><td>{e(p['origine'])}</td>"
                         f"<td><b>{e(p['consigliato'])}</b>{nota}</td><td>{come}</td></tr>")
        parti.append("</table>")

    problemi = [x for x in ctx.esiti if x.livello in ("avviso", "errore")]
    if problemi:
        parti.append(_("<h2>Da verificare</h2>"))
        parti += [blocco(x) for x in problemi]
    fatti = [x for x in ctx.esiti if x.livello == "ok"]
    if fatti:
        parti.append(_("<h2>Trasferito</h2>"))
        parti += [blocco(x) for x in fatti]
    if ctx.programmi_origine:
        parti.append(_("<h2>Tutti i programmi del vecchio PC</h2><details><summary>Mostra elenco "
                     f"({len(ctx.programmi_origine)})</summary><ul>")
                     + "".join(f"<li>{e(n)}</li>" for n in ctx.programmi_origine) + "</ul></details>")
    parti.append(_("<footer>Quando hai verificato che tutto funziona, cancella il pacchetto di "
                 "migrazione dal disco esterno: contiene i tuoi dati personali.</footer></body></html>"))
    return "\n".join(parti)


def salva(profilo, pkg, ctx) -> Path:
    try:
        dest_dir = profilo.cartella("desktop")
        dest_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        dest_dir = profilo.home
    f = nome_libero(dest_dir, _("Report migrazione.html"), "nuovo")
    f.write_text(genera_html(profilo, pkg, ctx), encoding="utf-8")
    return f
