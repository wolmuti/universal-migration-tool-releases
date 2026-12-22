"""Video di presentazione (IT/EN) con le schermate vere del programma.
Uso: python docs/video/genera_video.py CARTELLA_SCHERMATE_2X it|en USCITA.mp4
Le schermate (a doppia risoluzione) si fanno con:
  QT_SCALE_FACTOR=2 UMT_LINGUA=it python tools/schermate.py CARTELLA/it"""
import math, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
FONT = "/usr/share/fonts/opentype/inter/Inter-{}.otf"
f = lambda peso, dim: ImageFont.truetype(FONT.format(peso), dim)
BLU, SCURO, CHIARO, GIALLO = (36, 87, 230), (20, 27, 43), (244, 246, 251), (246, 201, 69)

SCENE = {
 "it": [
  ("titolo", "Universal Migration Tool", "Dal vecchio al nuovo computer · Windows, Mac e Linux · gratis", 4.5),
  ("02_benvenuto", "Due passaggi", "Sul computer vecchio raccogli i dati, sul nuovo li importi", 6),
  ("03_scelta", "Scegli cosa portare", "File, browser, posta, sfondo, programmi e impostazioni.\nSu Windows anche l'intero profilo utente, AppData compresa", 7.5),
  ("04_destinazione", "Un pacchetto cifrato", "Su un disco esterno o in rete, protetto con password AES-256", 6),
  ("05_anteprima_export", "Prima l'anteprima", "Vedi cosa verrà copiato e lo spazio che serve", 5.5),
  ("06_errore_copia", "Un file bloccato?", "Riprova, ignora o annulla: decidi tu, senza perdere il lavoro fatto", 6),
  ("12_scelta_import", "Sul computer nuovo", "Apri il pacchetto: cartelle e nomi dei file si adattano al nuovo sistema", 6.5),
  ("14_fine_import", "Niente viene sovrascritto", "I programmi si reinstallano con winget, Homebrew o Flatpak.\nIl riepilogo dice cosa completare a mano", 7),
  ("09_dominio", "Profilo, account e dominio", "Assegna il profilo copiato a un account locale,\nActive Directory o Entra ID", 7),
  ("testo", "Il vecchio PC non si avvia più?", "Collega il suo disco al nuovo computer\ne prendi i dati direttamente da lì", 5.5),
  ("fine", "Scaricalo gratis su wolmuti.com", "Versione BETA: fai sempre un backup prima di usarlo.\nEseguibili non ancora firmati: la firma arriverà con la versione definitiva", 7),
 ],
 "en": [
  ("titolo", "Universal Migration Tool", "From the old to the new computer · Windows, Mac and Linux · free", 4.5),
  ("02_benvenuto", "Two steps", "Collect the data on the old computer, import it on the new one", 6),
  ("03_scelta", "Choose what to bring", "Files, browsers, email, wallpaper, programs and settings.\nOn Windows even the whole user profile, AppData included", 7.5),
  ("04_destinazione", "An encrypted package", "On an external drive or network share, protected with AES-256", 6),
  ("05_anteprima_export", "Preview first", "See what will be copied and the space needed", 5.5),
  ("06_errore_copia", "A locked file?", "Retry, ignore or cancel: you decide, without losing the work done", 6),
  ("12_scelta_import", "On the new computer", "Open the package: folders and file names adapt to the new system", 6.5),
  ("14_fine_import", "Nothing is overwritten", "Programs are reinstalled with winget, Homebrew or Flatpak.\nThe summary lists what to finish by hand", 7),
  ("09_dominio", "Profile, account and domain", "Assign the copied profile to a local,\nActive Directory or Entra ID account", 7),
  ("testo", "Old PC won't start?", "Connect its disk to the new computer\nand take the data straight from there", 5.5),
  ("fine", "Download it free at wolmuti.com", "BETA version: always make a backup first.\nExecutables not signed yet: signing comes with the final release", 7),
 ]}


def sfondo():
    y = np.linspace(0, 1, H)[:, None, None]
    x = np.linspace(0, 1, W)[None, :, None]
    a, b = np.array(SCURO, float), np.array((28, 48, 110), float)
    g = a + (b - a) * (0.55 * x + 0.45 * y)
    return Image.fromarray(g.astype(np.uint8).repeat(1, 0) if False else np.broadcast_to(g, (H, W, 3)).astype(np.uint8))


def testo_centrato(d, y, s, font, colore):
    for riga in s.split("\n"):
        w = d.textlength(riga, font=font)
        d.text(((W - w) / 2, y), riga, font=font, fill=colore)
        y += font.size * 1.35
    return y


def scena(tipo, titolo, sotto, cartella: Path, lingua):
    im = sfondo().convert("RGBA")
    d = ImageDraw.Draw(im)
    if tipo in ("titolo", "testo", "fine"):
        y = 330 if tipo != "titolo" else 360
        if tipo == "titolo":
            d.rounded_rectangle((W / 2 - 52, 250, W / 2 + 52, 290), 8, fill=GIALLO)
            d.text((W / 2 - 38, 254), "BETA", font=f("Bold", 28), fill=SCURO)
        y = testo_centrato(d, y, titolo, f("Bold", 84 if tipo == "titolo" else 72), CHIARO)
        y = testo_centrato(d, y + 30, sotto, f("Regular", 40), (190, 200, 225))
        if tipo == "fine":
            testo_centrato(d, y + 50, "wolmuti.com  ·  support@wolmuti.com", f("SemiBold", 40), GIALLO)
        testo_centrato(d, H - 90, "by wolmuti · GPL v3", f("Medium", 28), (130, 145, 180))
        return im.convert("RGB")
    sh = Image.open(cartella / lingua / f"{tipo}.png").convert("RGB")
    hh = 800
    ww = round(sh.width * hh / sh.height)
    sh = sh.resize((ww, hh), Image.LANCZOS)
    x0, y0 = 110, (H - hh) // 2
    ombra = Image.new("RGBA", (ww + 80, hh + 80), (0, 0, 0, 0))
    ImageDraw.Draw(ombra).rounded_rectangle((40, 50, ww + 40, hh + 50), 16, fill=(0, 0, 0, 150))
    im.alpha_composite(ombra.filter(ImageFilter.GaussianBlur(22)), (x0 - 40, y0 - 40))
    m = Image.new("L", (ww, hh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, ww, hh), 14, fill=255)
    im.paste(sh, (x0, y0), m)
    d = ImageDraw.Draw(im)
    tx = x0 + ww + 80
    larg = W - tx - 90
    d.rounded_rectangle((tx, 330, tx + 64, 338), 4, fill=GIALLO)
    y = 370
    for riga in _a_capo(d, titolo, f("Bold", 60), larg):
        d.text((tx, y), riga, font=f("Bold", 60), fill=CHIARO); y += 76
    y += 24
    for par in sotto.split("\n"):
        for riga in _a_capo(d, par, f("Regular", 36), larg):
            d.text((tx, y), riga, font=f("Regular", 36), fill=(196, 205, 228)); y += 50
        y += 14
    d.text((tx, H - 120), "Universal Migration Tool BETA", font=f("Medium", 26), fill=(130, 145, 180))
    return im.convert("RGB")


def _a_capo(d, s, font, larg):
    righe, cur = [], ""
    for p in s.split():
        prova = (cur + " " + p).strip()
        if d.textlength(prova, font=font) <= larg:
            cur = prova
        else:
            righe.append(cur); cur = p
    return righe + [cur]


def musica(durata, file):
    sr = 44100
    t = np.arange(int(durata * sr)) / sr
    accordi = [(220.0, 277.18, 329.63), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (196.0, 246.94, 329.63)]
    out = np.zeros_like(t)
    passo = 4.0
    for i in range(int(durata // passo) + 1):
        a = accordi[i % 4]; s0 = i * passo
        idx = (t >= s0) & (t < s0 + passo + 1.5)
        tt = t[idx] - s0
        inv = np.minimum(1, tt / 1.2) * np.exp(-np.maximum(0, tt - passo) * 2.5)
        for fr in a:
            out[idx] += inv * (np.sin(2 * np.pi * fr * tt) + 0.3 * np.sin(2 * np.pi * fr * 2 * tt)) / 6
        # arpeggio leggero
        for k, fr in enumerate(a * 2):
            s1 = k * passo / 6
            j = (tt >= s1) & (tt < s1 + 1.2)
            q = tt[j] - s1
            out[np.where(idx)[0][j]] += 0.12 * np.sin(2 * np.pi * fr * 2 * q) * np.exp(-q * 4)
    fade = np.minimum(1, np.minimum(t / 1.5, (durata - t) / 2.5))
    out = out * fade
    out = (out / np.abs(out).max() * 0.35 * 32767).astype(np.int16)
    with wave.open(str(file), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(out.tobytes())


def main():
    cartella, lingua, uscita = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    tmp = Path(tempfile.mkdtemp())
    elenco = []
    for i, (tipo, ti, so, dur) in enumerate(SCENE[lingua]):
        png = tmp / f"s{i}.png"
        scena(tipo, ti, so, cartella, lingua).save(png)
        mp4 = tmp / f"s{i}.mp4"; parz = tmp / f"s{i}.parz.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(png), "-vf",
                        f"format=yuv420p,loop=-1:1,trim=duration={dur},fade=t=in:st=0:d=0.5,fade=t=out:st={dur - 0.5}:d=0.5",
                        "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                        "-r", str(FPS), str(parz)], check=True)
        parz.rename(mp4)
        elenco.append(mp4)
    (tmp / "lista.txt").write_text("".join(f"file '{p}'\n" for p in elenco))
    muto = tmp / "muto.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt"),
                    "-c", "copy", str(muto)], check=True)
    durata = sum(s[3] for s in SCENE[lingua])
    musica(durata, tmp / "musica.wav")
    parz = uscita.with_suffix(".parz.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(muto), "-i", str(tmp / "musica.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    "-movflags", "+faststart", str(parz)], check=True)
    parz.rename(uscita)
    print(uscita, durata, "s")


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[4] == "anteprima":   # solo i fotogrammi, per controllarli
        c, l, o = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); o.mkdir(parents=True, exist_ok=True)
        for i, s in enumerate(SCENE[l]):
            scena(s[0], s[1], s[2], c, l).save(o / f"f{i:02d}.jpg", quality=85)
    else:
        main()
