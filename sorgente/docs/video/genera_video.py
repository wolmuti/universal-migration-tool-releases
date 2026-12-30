"""Video di presentazione e «Come iniziare» nelle 5 lingue: MP4, sottotitoli, miniature e testi per YouTube.

1. Schermate a doppia risoluzione, una volta per lingua:
     QT_SCALE_FACTOR=2 UMT_LINGUA=it python tools/schermate.py CARTELLA/it
2. python docs/video/genera_video.py CARTELLA USCITA [--solo-testi] [--lingua it]
   (--solo-testi: sottotitoli, miniature e youtube.md senza rifare gli MP4)

I testi stanno in testi/<lingua>.json: titolo della scena e sottotitolo, che si vede nel video e va
anche nel file .srt. I tempi si calcolano sulla lingua più lunga e sono uguali per tutte, così ogni .srt
va bene su ogni video. Servono ffmpeg, Pillow, numpy e quello che chiede musica.py.
I video e la musica non vanno nel repository: si rigenerano."""
import argparse
import json
import math
import subprocess
import sys
import tempfile
import textwrap
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont

QUI = Path(__file__).resolve().parent
DATI = QUI.parents[1] / "umt" / "dati"
sys.path.insert(0, str(QUI.parents[1]))
sys.path.insert(0, str(QUI))
import musica  # noqa: E402
from umt import __version__  # noqa: E402

LINGUE = {"it": "Italiano", "en": "English", "fr": "Français", "pt": "Português", "es": "Español"}
W, H, FPS = 1920, 1080, 30
# Policy 11, tema scuro (e l'etichetta BETA)
FONDO, TESTO, TENUE, LINEA, CHIARO, NOTTE = ("#081629", "#F3F7FC", "#B4C6DE", "#23416B",
                                                    "#5BB8FF", "#0B1F3A")
# Zone da evidenziare, in frazioni della schermata (x, y, larghezza, altezza)
VOCE_1, VOCE_2, VOCE_3 = ((0.241, y, 0.737, 0.103) for y in (0.160, 0.274, 0.388))
PRIMARIO = "primario"   # il pulsante principale, cercato dal suo colore

# Per ogni scena: posa di Wolmuti, schermata (o «carta»: solo testo) e zone da evidenziare
SCENE = {
    "presentazione": [
        ("saluto", "carta"), ("indica", "02_benvenuto", VOCE_1, VOCE_2), ("indica", "03_scelta"),
        ("indica", "04_destinazione"), ("indica", "05_anteprima_export"), ("domanda", "06_errore_copia"),
        ("indica", "12_scelta_import"), ("pollice", "14_fine_import"), ("indica", "09_dominio"),
        ("domanda", "02_benvenuto", VOCE_3), ("saluto", "carta")],
    "come-iniziare": [
        ("saluto", "carta"), ("domanda", "carta"), ("indica", "carta"), ("indica", "01_condizioni", PRIMARIO),
        ("indica", "02_benvenuto", VOCE_1), ("indica", "03_scelta", PRIMARIO), ("domanda", "04_destinazione", PRIMARIO),
        ("indica", "05_anteprima_export", PRIMARIO), ("pollice", "07_fine_export"), ("indica", "02_benvenuto", VOCE_2),
        ("indica", "11_pacchetto", PRIMARIO), ("indica", "13_anteprima_import", PRIMARIO), ("pollice", "14_fine_import"),
        ("saluto", "carta")],
}
# Scena in cui comincia ogni capitolo (YouTube li vuole di almeno 10 secondi)
CAPITOLI = {"presentazione": (0, 2, 3, 6, 9), "come-iniziare": (0, 2, 4, 6, 9, 12)}
CARATTERI_AL_SECONDO = 14


def f(peso, dim):
    nome = {"titolo": "Montserrat-ExtraBold.ttf", "forte": "Inter-SemiBold.otf", "testo": "Inter-Regular.otf"}[peso]
    return ImageFont.truetype(str(DATI / "caratteri" / nome), dim)


def testi():
    return {l: json.loads((QUI / "testi" / f"{l}.json").read_text(encoding="utf-8")) for l in LINGUE}


def durate(video, tutti):
    """Secondi di ogni scena: quanto basta per leggere il sottotitolo più lungo."""
    return [max(5.0, math.ceil((max(len(t[video]["scene"][i]["sottotitolo"]) for t in tutti.values())
                                / CARATTERI_AL_SECONDO + 1) * 2) / 2)
            for i in range(len(SCENE[video]))]


# ---- immagini ---------------------------------------------------------------------------

def _a_capo(d, s, font, larg):
    righe = []
    for par in s.split("\n"):
        cur = ""
        for p in par.split(" "):
            prova = f"{cur} {p}".strip()
            if cur and d.textlength(prova, font=font) > larg:
                righe.append(cur); cur = p
            else:
                cur = prova
        righe.append(cur)
    return righe


def _paragrafi(d, x, y, s, font, colore, larg, stacco=16):
    for par in s.split("\n"):
        for riga in _a_capo(d, par, font, larg):
            d.text((x, y), riga, font=font, fill=colore); y += font.size * 1.38
        y += stacco
    return y


def _adatta(d, s, peso, dim, larg, righe):
    """Il carattere più grande (fino a dim) con cui il testo sta nelle righe previste."""
    while len(_a_capo(d, s, f(peso, dim), larg)) > righe or \
            max(d.textlength(p, font=f(peso, dim)) for p in s.split()) > larg:
        dim -= 2
    return f(peso, dim)


def _beta(d, x, y, dim=26, testo="BETA"):
    font = f("titolo", dim)
    larg = d.textlength(testo, font=font)
    d.rounded_rectangle((x, y, x + larg + dim, y + dim * 1.6), 5, fill=CHIARO)
    d.text((x + dim / 2, y + dim * 0.8), testo, font=font, fill=NOTTE, anchor="lm")
    return x + larg + dim


def _marchio(im, x, y, dim, larg_max=None):
    """Logo (mai ingrandito oltre l'originale), nome e BETA."""
    logo = Image.open(DATI / "marchio" / "logo-scuro.png").convert("RGBA")
    logo = logo.resize((dim, dim), Image.LANCZOS)
    im.alpha_composite(logo, (x, y))
    d = ImageDraw.Draw(im)
    font = f("titolo", round(dim * 0.5))
    d.text((x + dim * 1.3, y + dim / 2), "Wolmuti Migration Tool", font=font, fill=TESTO, anchor="lm")
    _beta(d, x + dim * 1.3 + d.textlength("Wolmuti Migration Tool", font=font) + dim * 0.35, y + dim * 0.2,
          round(dim * 0.36))


def _con_ombra(im, sh, x, y, raggio=12):
    ww, hh = sh.size
    ombra = Image.new("RGBA", (ww + 100, hh + 100), (0, 0, 0, 0))
    ImageDraw.Draw(ombra).rounded_rectangle((50, 60, ww + 50, hh + 60), raggio, fill=(0, 0, 0, 170))
    ombra = ombra.filter(ImageFilter.GaussianBlur(22))
    im.alpha_composite(ombra.crop((0, 0, min(ombra.width, im.width - x + 50), min(ombra.height, im.height - y + 50))),
                       (x - 50, y - 50))
    m = Image.new("L", (ww, hh), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, ww - 1, hh - 1), raggio, fill=255)
    im.paste(sh, (x, y), m)


def _primario(sh):
    """Riquadro del pulsante principale (#1C74BD), in basso a destra."""
    a = np.asarray(sh).astype(int)
    y0, x0 = int(sh.height * 0.8), int(sh.width * 0.5)
    m = np.abs(a[y0:, x0:] - (0x1C, 0x74, 0xBD)).max(2) < 6
    righe, colonne = np.where(m.sum(1) > 20)[0], np.where(m.sum(0) > 10)[0]
    if not len(righe):
        raise SystemExit("Pulsante principale non trovato nella schermata")
    return (x0 + colonne[0], y0 + righe[0], colonne[-1] - colonne[0], righe[-1] - righe[0])


def _sfondo(w, h):
    """Fondo delle policy, appena più chiaro dietro a Wolmuti."""
    y, x = np.mgrid[0:h, 0:w] / h
    k = np.clip(1 - np.hypot(x - 0.3, y - 0.6) / 0.8, 0, 1)[..., None]
    a, b = (np.array(ImageColor.getrgb(c), float) for c in (FONDO, LINEA))
    return Image.fromarray((a + (b - a) * k + 0.5).astype(np.uint8)).convert("RGBA")


def _wolmuti(im, posa, dim, x):
    """Il personaggio, fermo, appoggiato al bordo in basso: non si ridisegna e non si specchia."""
    p = Image.open(QUI / "wolmuti" / f"{posa}.webp").convert("RGBA").resize((dim, dim), Image.LANCZOS)
    im.alpha_composite(p.crop((max(0, -x), 0, dim, dim)), (max(0, x), im.height - dim))


def scena(video, i, lingua, cartella, tutti):
    """Due immagini: la scena e, trasparente, il riquadro che evidenzia (None se non c'è)."""
    posa, tipo, *zone = SCENE[video][i]
    voce = tutti[lingua][video]["scene"][i]
    im = _sfondo(W, H)
    if tipo == "carta":
        _wolmuti(im, posa, 860, -30)
        x, larg = 820, 1010
        _marchio(im, x, 110, 76)
        d = ImageDraw.Draw(im)
        y = _paragrafi(d, x, 240, voce["titolo"], _adatta(d, voce["titolo"], "titolo", 76, larg, 2), TESTO, larg, 0) + 36
        y = _paragrafi(d, x, y, voce["testo"], f("testo", 40), TENUE, larg, 16)
        if i == len(SCENE[video]) - 1:
            d.text((x, y + 24), "wolmuti.com  ·  support@wolmuti.com", font=f("forte", 40), fill=CHIARO)
            y += 80
        if i in (0, len(SCENE[video]) - 1):
            d.text((x, 860), tutti[lingua]["youtube"]["ia"], font=_adatta(
                d, tutti[lingua]["youtube"]["ia"], "testo", 26, larg, 1), fill=TENUE)
        assert y < 850, (video, i, lingua, y)
        return im.convert("RGB"), None
    sh = Image.open(cartella / lingua / f"{tipo}.png").convert("RGB")
    zone = [_primario(sh) if z == PRIMARIO else [v * k for v, k in zip(z, (sh.width, sh.height) * 2)] for z in zone]
    k = min(1270 / sh.width, 826 / sh.height)
    sh = sh.resize((round(sh.width * k), round(sh.height * k)), Image.LANCZOS)
    x0, y0 = 590 + (1270 - sh.width) // 2, 60 + (826 - sh.height) // 2
    _con_ombra(im, sh, x0, y0)
    _wolmuti(im, posa, 600, -20)
    _marchio(im, 50, 60, 46)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((50, 150, 122, 158), 4, fill=CHIARO)
    y = _paragrafi(d, 50, 182, voce["titolo"], _adatta(d, voce["titolo"], "titolo", 60, 510, 4), TESTO, 510, 0)
    assert y < 520, (video, i, lingua, y)
    if not zone:
        return im.convert("RGB"), None
    luce = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dl = ImageDraw.Draw(luce)
    for zx, zy, zw, zh in zone:
        a, b = x0 + zx * k - 9, y0 + zy * k - 9
        dl.rounded_rectangle((a - 3, b - 3, a + zw * k + 21, b + zh * k + 21), 15, outline=NOTTE, width=12)
        dl.rounded_rectangle((a, b, a + zw * k + 18, b + zh * k + 18), 12, outline=CHIARO, width=6)
    return im.convert("RGB"), luce


def striscia(testo):
    """Un blocco di sottotitoli, sotto la finestra e a destra di Wolmuti."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    font, righe = f("forte", 44), testo.split("\n")
    larg = max(d.textlength(r, font=font) for r in righe) + 56
    alto = 58 * len(righe) + 20
    y = 978 - alto / 2
    d.rounded_rectangle((1225 - larg / 2, y, 1225 + larg / 2, y + alto), 12, fill=FONDO)
    for n, r in enumerate(righe):
        d.text((1225, y + 10 + 58 * n + 29), r, font=font, fill=TESTO, anchor="mm")
    return im


def miniatura(video, lingua, tutti, file):
    """1280x720, meno di 2 MB (limite di YouTube)."""
    testo, etichetta = tutti[lingua][video]["miniatura"]
    im = _sfondo(1280, 720)
    _wolmuti(im, "domanda" if video == "presentazione" else "indica", 640, -45)
    d = ImageDraw.Draw(im)
    x, larg = 580, 660
    _marchio(im, x, 56, 58)
    dim = 104
    while max(d.textlength(r, font=f("titolo", dim)) for r in testo.split("\n")) > larg:
        dim -= 2
    y = _paragrafi(d, x, 175, testo, f("titolo", dim), TESTO, larg + 20, 0)
    d.text((x, y + 30), "Windows · Mac · Linux", font=f("forte", 52), fill=CHIARO)
    _beta(d, x, y + 125, 38, etichetta)
    im.convert("RGB").save(file, quality=90)


# ---- sottotitoli e testi ------------------------------------------------------------------

def _blocchi(testo):
    """Divide un sottotitolo in blocchi di al massimo due righe da 42 caratteri."""
    # gli spazi prima di : ? ! e dentro « » non si spezzano (francese)
    for a, b in ((" :", "\u00a0:"), (" ?", "\u00a0?"), (" !", "\u00a0!"), ("« ", "«\u00a0"), (" »", "\u00a0»")):
        testo = testo.replace(a, b)
    def righe(larg):
        return textwrap.wrap(testo, larg, break_long_words=False, break_on_hyphens=False)
    if len(righe(42)) <= 2:
        larg = 42
        while len(righe(larg - 1)) == len(righe(42)) and max(map(len, righe(larg - 1))) < larg:
            larg -= 1       # due righe di lunghezza simile
        return ["\n".join(righe(larg))]
    parole = testo.split(" ")
    meta = len(testo) / 2

    def costo(n):
        sin = " ".join(parole[:n])
        return abs(len(sin) - meta) - (30 if sin[-1] in ".?!" else 15 if sin[-1] in ",:" else 0) \
            + (20 if len(parole[n - 1]) <= 3 else 0)    # non si chiude con «di», «sur», «the»
    n = min(range(1, len(parole)), key=costo)
    return _blocchi(" ".join(parole[:n])) + _blocchi(" ".join(parole[n:]))


def _tempo(s):
    ms = round(s * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def tempi_scena(testo, d):
    """Blocchi di una scena con inizio e fine, in secondi dall'inizio della scena."""
    blocchi = _blocchi(testo)
    voci, inizio = [], 0.4
    for b in blocchi:
        fine = inizio + (d - 0.8) * len(b) / sum(map(len, blocchi))
        voci.append((inizio, fine - 0.05, b)); inizio = fine
    return voci


def sottotitoli(video, lingua, tutti, dur):
    voci, t = [], 0.0
    for s, d in zip(tutti[lingua][video]["scene"], dur):
        voci += [(t + a, t + b, x) for a, b, x in tempi_scena(s["sottotitolo"], d)]
        t += d
    return "\n".join(f"{n}\n{_tempo(a)} --> {_tempo(b)}\n{s}\n" for n, (a, b, s) in enumerate(voci, 1))


def capitoli(video, lingua, tutti, dur):
    inizi = [sum(dur[:i]) for i in CAPITOLI[video]]
    for a, b in zip(inizi, inizi[1:] + [sum(dur)]):
        assert b - a >= 10, f"Capitolo troppo breve in {video}: {b - a} s"
    return [f"{int(s) // 60}:{int(s) % 60:02d} {n}" for s, n in zip(inizi, tutti[lingua][video]["capitoli"])]


def testo_youtube(tutti, tempi):
    pagine = json.loads((DATI / "wolmuti.json").read_text(encoding="utf-8"))
    r = [f"# YouTube: Wolmuti Migration Tool {__version__}", "",
         "File creato da `genera_video.py`: per cambiarlo si modificano i testi in `testi/`.",
         "A ogni video si caricano la sua miniatura e tutti e 5 i sottotitoli (`.srt`): hanno gli stessi tempi.", ""]
    for l, nome in LINGUE.items():
        y = tutti[l]["youtube"]
        for v in SCENE:
            t = tutti[l][v]
            descr = "\n".join([t["descrizione"], "", f"{y['scarica']} {pagine[f'pagina_{l}']}", "", y["capitoli"],
                               *capitoli(v, l, tutti, tempi[v]), "", y["fa"], *(f"• {p}" for p in y["punti"]), "",
                               y["avviso"], "", y["aiuto"], "", y["ia"], "", y["hashtag"]])
            assert len(t["titolo"]) <= 100 and len(descr) <= 5000 and len(y["tag"]) <= 500, (l, v, len(t["titolo"]))
            r += [f"## {nome}: {v}", "", f"Video `{nome_file(v, l)}.mp4`, miniatura `{nome_file(v, l)}.jpg`", "",
                  "**Titolo**", "```", t["titolo"], "```", "**Descrizione**", "```", descr, "```", "**Tag**", "```",
                  y["tag"], "```", ""]
    return "\n".join(r)


def nome_file(video, lingua):
    return f"wolmuti-migration-tool-{video}-{lingua}"


# ---- montaggio ----------------------------------------------------------------------------

def ffmpeg(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def monta(video, lingua, cartella, uscita, tutti, dur, brano):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for i, d in enumerate(dur):
            base, luce = scena(video, i, lingua, cartella, tutti)
            strati = [(luce, "fade=in:st=1.2:d=0.4:alpha=1", 1.2, d)] if luce else []
            strati += [(striscia(s), "null", a, b)
                       for a, b, s in tempi_scena(tutti[lingua][video]["scene"][i]["sottotitolo"], d)]
            base.save(tmp / "base.png")
            ingressi = ["-loop", 1, "-framerate", FPS, "-t", d, "-i", tmp / "base.png"]
            filtro, prima = "", "0"
            for n, (img, effetto, a, b) in enumerate(strati, 1):
                img.save(tmp / f"l{n}.png")
                ingressi += ["-loop", 1, "-framerate", FPS, "-t", d, "-i", tmp / f"l{n}.png"]
                filtro += (f"[{n}]format=rgba,{effetto}[l{n}];"
                           f"[{prima}][l{n}]overlay=format=rgb:enable='between(t,{a:.3f},{b:.3f})'[o{n}];")
                prima = f"o{n}"
            filtro += (f"[{prima}]fade=in:st=0:d=0.3:color={FONDO},fade=out:st={d - 0.3}:d=0.3:color={FONDO},"
                       "format=yuv420p[v]")
            ffmpeg(*ingressi, "-filter_complex", filtro, "-map", "[v]", "-c:v", "libx264", "-crf", 18,
                   "-preset", "veryfast", "-tune", "stillimage", "-threads", 2, "-r", FPS, "-t", d, tmp / f"s{i}.mp4")
        (tmp / "lista.txt").write_text("".join(f"file 's{i}.mp4'\n" for i in range(len(dur))))
        finito = tmp / "finito.mp4"
        ffmpeg("-f", "concat", "-i", tmp / "lista.txt", "-i", brano, "-map", "0:v", "-map", "1:a",
               "-af", "loudnorm=I=-20:TP=-2:LRA=11", "-ar", 48000,
               "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", finito)
        meta = uscita / f"{nome_file(video, lingua)}.mp4"
        meta.write_bytes(finito.read_bytes())
    print(meta, sum(dur), "s", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("schermate", type=Path); p.add_argument("uscita", type=Path)
    p.add_argument("--solo-testi", action="store_true"); p.add_argument("--lingua", choices=LINGUE)
    a = p.parse_args()
    tutti = testi()
    for l in LINGUE:
        for v in SCENE:
            assert len(tutti[l][v]["scene"]) == len(SCENE[v]) and len(tutti[l][v]["capitoli"]) == len(CAPITOLI[v]), (l, v)
    tempi = {v: durate(v, tutti) for v in SCENE}
    a.uscita.mkdir(parents=True, exist_ok=True)
    scelte = [(v, l) for v in SCENE for l in LINGUE if a.lingua in (None, l)]
    for v, l in scelte:
        miniatura(v, l, tutti, a.uscita / f"{nome_file(v, l)}.jpg")
        (a.uscita / f"{nome_file(v, l)}.srt").write_text(sottotitoli(v, l, tutti, tempi[v]), encoding="utf-8")
    (a.uscita / "youtube.md").write_text(testo_youtube(tutti, tempi), encoding="utf-8")
    if not a.solo_testi:
        with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(3) as ex:
            brani = {v: Path(tmp) / f"{v}.wav" for v in SCENE}
            for v in SCENE:
                musica.crea(brani[v], sum(tempi[v]))
            list(ex.map(lambda c: monta(*c, a.schermate, a.uscita, tutti, tempi[c[0]], brani[c[0]]), scelte))


if __name__ == "__main__":
    main()
