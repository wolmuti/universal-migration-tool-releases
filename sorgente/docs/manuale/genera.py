"""Crea i manuali PDF nelle cinque lingue del sito (it, en, fr, pt, es).
Uso: python docs/manuale/genera.py CARTELLA_SCHERMATE CARTELLA_USCITA
(le schermate si fanno con tools/schermate.py, una cartella per lingua)"""
import sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Image,
                                PageBreak, Table, TableStyle, KeepTogether)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from umt import __version__

F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("S", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("SB", F + "DejaVuSans-Bold.ttf"))
BLU = colors.HexColor("#1C74BD")
st = {
    "t": ParagraphStyle("t", fontName="SB", fontSize=24, leading=29, textColor=colors.HexColor("#0B1F3A")),
    "st": ParagraphStyle("st", fontName="S", fontSize=12.5, leading=17, textColor=colors.HexColor("#5b6578")),
    "h1": ParagraphStyle("h1", fontName="SB", fontSize=15.5, leading=20, spaceBefore=10, spaceAfter=6, textColor=BLU, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="SB", fontSize=12, leading=16, spaceBefore=8, spaceAfter=3),
    "p": ParagraphStyle("p", fontName="S", fontSize=10.3, leading=14.6, spaceAfter=5),
    "li": ParagraphStyle("li", fontName="S", fontSize=10.3, leading=14.6, leftIndent=12, bulletIndent=2, spaceAfter=2),
    "cap": ParagraphStyle("cap", fontName="S", fontSize=8.6, leading=11, textColor=colors.HexColor("#5b6578"), spaceAfter=8),
    "box": ParagraphStyle("box", fontName="S", fontSize=9.8, leading=13.6),
}

# ---------------------------------------------------------------- testi
# Un file per lingua in docs/manuale/testi/<lingua>.json, con le stesse chiavi.
import json
T = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (Path(__file__).parent / "testi").glob("*.json")}
NOMI = {"it": "Manuale-Wolmuti-Migration-Tool-{v}-ITA.pdf", "en": "User-Guide-Wolmuti-Migration-Tool-{v}-ENG.pdf",
        "fr": "Guide-Wolmuti-Migration-Tool-{v}-FRA.pdf", "pt": "Manual-Wolmuti-Migration-Tool-{v}-POR.pdf",
        "es": "Manual-Wolmuti-Migration-Tool-{v}-ESP.pdf"}


def crea(lingua, schermate: Path, uscita: Path):
    t = T[lingua]
    v = __version__
    def piede(c, doc):
        c.saveState(); c.setFont("S", 8); c.setFillColor(colors.HexColor("#8a93a5"))
        c.drawCentredString(A4[0] / 2, 12 * mm, t["piede"].format(v=v, p=doc.page)); c.restoreState()
    doc = BaseDocTemplate(str(uscita), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                          topMargin=18 * mm, bottomMargin=20 * mm, title=f"{t['titolo']} – {t['sotto'].format(v=v)}",
                          author="wolmuti")
    doc.addPageTemplates([PageTemplate(frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)],
                                       onPage=piede)])
    logo = Path(__file__).resolve().parents[2] / "umt" / "dati" / "marchio" / "logo.png"
    s = [Spacer(1, 18 * mm), Image(str(logo), width=22 * mm, height=22 * mm, hAlign="LEFT"), Spacer(1, 6 * mm),
         Paragraph(t["titolo"], st["t"]), Spacer(1, 3 * mm),
         Paragraph(t["sotto"].format(v=v), st["st"]), Spacer(1, 10 * mm)]
    box = Table([[Paragraph(t["avviso"], st["box"])]], colWidths=[doc.width])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff4e0")),
                             ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#e0a040")),
                             ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                             ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    s += [box, Spacer(1, 8 * mm)]
    img0 = schermate / "02_benvenuto.png"
    from PIL import Image as PI
    w0, h0 = PI.open(img0).size
    s.append(Image(str(img0), width=doc.width, height=doc.width * h0 / w0))
    s.append(PageBreak())
    for titolo, righe in t["sezioni"]:
        s.append(Paragraph(titolo, st["h1"]))
        for r in righe:
            tipo, testo = r.split(":", 1)
            if tipo == "p":
                s.append(Paragraph(testo, st["p"]))
            elif tipo == "li":
                s.append(Paragraph(testo, st["li"], bulletText="•"))
            elif tipo == "img":
                nome, cap = testo.split("|")
                f = schermate / f"{nome}.png"
                if not f.exists():
                    continue
                from PIL import Image as PI
                w, h = PI.open(f).size
                lw = min(doc.width * 0.86, w * 0.5)
                s.append(KeepTogether([Spacer(1, 2 * mm), Image(str(f), width=lw, height=lw * h / w),
                                       Paragraph(cap, st["cap"])]))
    doc.build(s)


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    v = __version__
    for lingua in ("it", "en", "fr", "pt", "es"):
        crea(lingua, src / lingua, out / NOMI[lingua].format(v=v))
    print("ok")
