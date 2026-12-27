"""Immagini usate nel filmato: foto, documenti, scrivania del PC vecchio e del nuovo.
Uso: python texture.py CARTELLA_SCHERMATE CARTELLA_USCITA [it|en]"""
import random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sch, out = Path(sys.argv[1]), Path(sys.argv[2])
EN = sys.argv[3:] == ["en"]
out.mkdir(parents=True, exist_ok=True)
f = lambda peso, dim: ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{peso}.otf", dim)


def sfuma(w, h, colori):
    p = np.linspace(0, len(colori) - 1, h)
    c = np.array(colori, float)
    r = np.stack([np.interp(p, range(len(colori)), c[:, k]) for k in range(3)], -1)
    return Image.fromarray(np.repeat(r[:, None], w, 1).astype(np.uint8))


def monti(d, w, h, base, amp, colore, seme):
    r = random.Random(seme)
    fasi = [(r.uniform(.5, 1.6) * 2 ** k, r.uniform(0, 6), amp / 1.9 ** k) for k in range(5)]
    y = lambda x: base - sum(a * np.sin(q * x / w * 6 + p) for q, p, a in fasi)
    d.polygon([(0, h)] + [(x, y(x)) for x in range(0, w + 4, 4)] + [(w, h)], fill=colore)


def foto(n, cielo, sole, strati):
    w, h = 640, 480
    im = sfuma(w, h, cielo)
    alone = Image.new("RGB", (w, h))
    x, y, r, c = sole
    ImageDraw.Draw(alone).ellipse((x - r * 2, y - r * 2, x + r * 2, y + r * 2), fill=tuple(v // 2 for v in c))
    im = Image.fromarray(np.clip(np.asarray(im).astype(int) + np.asarray(alone.filter(ImageFilter.GaussianBlur(45))), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.ellipse((x - r, y - r, x + r, y + r), fill=c)
    for k, (b, a, col) in enumerate(strati):
        monti(d, w, h, b, a, col, n * 10 + k)
    if n == 1:  # due persone in controluce
        for px, s in ((300, 1), (345, .86)):
            d.ellipse((px - 11 * s, 330 - 95 * s + 40, px + 11 * s, 330 - 73 * s + 40), fill=(28, 18, 34))
            d.rounded_rectangle((px - 14 * s, 330 - 70 * s + 40, px + 14 * s, 420), 10, fill=(28, 18, 34))
    im.save(out / f"foto{n}.png")


foto(1, [(52, 40, 96), (214, 96, 90), (255, 190, 110)], (420, 250, 38, (255, 240, 200)), [(330, 26, (120, 60, 88)), (395, 14, (44, 26, 48))])
foto(2, [(60, 140, 220), (170, 215, 245), (235, 245, 250)], (130, 110, 34, (255, 250, 225)), [(280, 60, (120, 150, 185)), (350, 35, (70, 120, 95)), (420, 18, (45, 92, 60))])
foto(3, [(16, 24, 60), (40, 70, 130), (90, 140, 180)], (480, 120, 26, (240, 244, 255)), [(320, 50, (34, 58, 96)), (400, 22, (14, 28, 52))])
foto(4, [(250, 190, 140), (250, 220, 180), (120, 190, 200)], (320, 210, 40, (255, 250, 230)), [(330, 5, (40, 130, 150)), (420, 9, (232, 206, 160))])

# documento
im = Image.new("RGB", (480, 640), (250, 250, 252)); d = ImageDraw.Draw(im); r = random.Random(4)
d.rounded_rectangle((48, 52, 270, 82), 6, fill=(47, 91, 234))
for y in range(125, 580, 32):
    if 300 < y < 420: continue
    d.rounded_rectangle((48, y, r.randint(330, 432), y + 12), 6, fill=(176, 184, 200))
for k, hh in enumerate((40, 70, 55, 90)):
    d.rectangle((60 + k * 90, 415 - hh, 120 + k * 90, 415), fill=(47, 91, 234) if k % 2 else (246, 201, 69))
im.save(out / "documento.png")

# scrivania del PC vecchio
im = Image.new("RGB", (1024, 768), (22, 92, 104)); d = ImageDraw.Draw(im)
def cartella(d, x, y, s=1.0, testo=""):
    d.rectangle((x, y, x + 34 * s, y + 14 * s), fill=(214, 160, 50))
    d.rectangle((x, y + 9 * s, x + 84 * s, y + 64 * s), fill=(246, 201, 90), outline=(120, 86, 20), width=2)
    d.text((x + 42 * s, y + 70 * s), testo, font=f("Medium", 21), fill="white", anchor="ma")
for k, t in enumerate(("Documents", "Photos", "Mail", "Music", "Work") if EN else ("Documenti", "Foto", "Posta", "Musica", "Lavoro")):
    cartella(d, 60, 40 + k * 130, 1, t)
d.rectangle((250, 110, 960, 610), fill=(200, 200, 196), outline=(245, 245, 240), width=4)
d.rectangle((258, 118, 952, 154), fill=(24, 44, 120)); d.text((272, 123), "My life" if EN else "La mia vita", font=f("Bold", 23), fill="white")
d.rectangle((262, 164, 948, 600), fill=(252, 252, 250))
for k, t in enumerate(("Holidays", "Family", "Invoices", "Thesis", "Recipes", "Wedding", "Projects", "Letters") if EN else ("Vacanze", "Famiglia", "Fatture", "Tesi", "Ricette", "Matrimonio", "Progetti", "Lettere")):
    x, y = 310 + (k % 4) * 160, 200 + (k // 4) * 190
    cartella(d, x, y); d.text((x + 42, y + 72), t, font=f("Medium", 21), fill=(20, 20, 30), anchor="ma")
d.rectangle((0, 722, 1024, 768), fill=(192, 192, 188)); d.text((965, 732), "10:24", font=f("Medium", 22), fill=(20, 20, 20), anchor="ma")
a = np.asarray(im).astype(float); a[::3] *= .72
Image.fromarray(a.astype(np.uint8)).save(out / "vecchio.png")

# scrivania del PC nuovo + finestra vera del programma
w, h = 1600, 1000
yy, xx = np.mgrid[0:h, 0:w]
t = np.clip(.5 + .32 * np.sin(xx / w * 3.2 + yy / h * 2.2) + .2 * np.sin(yy / h * 5 - xx / w * 2), 0, 1)[..., None]
Image.fromarray((np.array((26, 52, 150)) * (1 - t) + np.array((92, 158, 250)) * t).astype(np.uint8)).save(out / "nuovo.png")
app = Image.open(sch / "14_fine_import.png").convert("RGB")
fin = Image.new("RGB", (app.width, app.height + 64), (226, 231, 241)); fin.paste(app, (0, 64))
d = ImageDraw.Draw(fin); d.text((fin.width / 2, 14), "Universal Migration Tool", font=f("SemiBold", 30), fill=(50, 58, 78), anchor="ma")
fin.save(out / "app.png")
