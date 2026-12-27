"""Finitura e montaggio: alone, vignettatura, grana, bande cinema, sottotitoli, audio.
Uso: python montaggio.py CARTELLA_FOTOGRAMMI AUDIO.wav USCITA.mp4 [--solo N,N,... CARTELLA_PNG]"""
import subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

W, H, HV, FPS = 1920, 1080, 804, 24
DURATE = [5.5, 6.0, 7.5, 6.5, 7.5, 8.5]
INIZI = np.cumsum([0] + DURATE)
ALONE = [.28, .34, .75, .95, .16, .7]     # intensità dell'alone luminoso per scena
SOTTOTITOLI = [
    (1.5, 5.2, "Dentro il tuo vecchio computer c'è un pezzo della tua vita."),
    (6.1, 8.55, "Le foto. I documenti. La posta."), (8.55, 10.9, "Anni di lavoro e di ricordi."),
    (12.2, 13.95, "Scegli cosa portare con te."), (13.95, 18.5, "Lo raccogliamo in un unico pacchetto, che puoi cifrare con una password."),
    (19.7, 21.0, "E lo porti dove vuoi tu."), (21.0, 23.25, "Windows. Mac. Linux."), (23.25, 25.2, "In ogni direzione."),
    (26.3, 29.7, "Sul nuovo computer, ogni cosa ritrova il suo posto."), (29.7, 32.3, "Senza sovrascrivere nulla."),
    (36.0, 41.0, "Versione beta: fai sempre un backup prima di usarla  ·  Licenza GPL v3")]
font = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 36)
y, x = np.mgrid[0:HV, 0:W]
vign = (1 - .34 * np.clip((((x / W - .5) * 1.05) ** 2 + ((y / HV - .5) * .8) ** 2) * 2.6, 0, 1) ** 1.3)[..., None].astype(np.float32)
r2 = (((x / W - .5) * W / HV) ** 2 + (y / HV - .42) ** 2)[..., None].astype(np.float32)
raggio = lambda k: np.exp(-r2 / k)
rng = np.random.default_rng(1)
grane = [gaussian_filter(rng.standard_normal((HV, W)).astype(np.float32), .7)[..., None] * .017 for _ in range(6)]
bande = lambda t, a, b, r: np.clip((t - a) / r, 0, 1) * np.clip((b - t) / r, 0, 1)

def fotogramma(cart, g):
    t = g / FPS; s = min(5, int(np.searchsorted(INIZI, t + 1e-6, "right")) - 1); f = g - round(INIZI[s] * FPS)
    im = Image.open(Path(cart) / f"s{s + 1}_{f:04d}.png").convert("RGB")
    if im.size != (W, HV): im = im.resize((W, HV), Image.LANCZOS)
    a = (np.asarray(im, np.float32) / 255) ** 2.2
    # alone: solo le parti luminose, tre raggi, leggermente azzurrato
    p = np.asarray(im.resize((W // 4, HV // 4), Image.BOX), np.float32) / 255; p = p ** 2.2
    l = p.max(-1, keepdims=True); p = p * np.clip((l - .32) / .5, 0, 1)
    b = sum(np.stack([gaussian_filter(p[..., c], r) for c in range(3)], -1) * k for r, k in ((3, .5), (11, .35), (34, .4)))
    b = np.stack([np.asarray(Image.fromarray(b[..., c].astype(np.float32), "F").resize((W, HV), Image.BICUBIC)) for c in range(3)], -1)  # in virgola mobile: niente bande
    tinta = np.array([.38, .66, 1.3] if s in (2, 3, 5) else [1.08, 1, .92], np.float32)
    a = a + b * tinta * ALONE[s] * (1 - .6 * a)
    # lampi: scatto del lucchetto, uscita dal tunnel, arrivo del titolo
    if abs(t - 16.36) < .4: a = a + .35 * np.exp(-((t - 16.36) / .12) ** 2) * raggio(.10) * np.array([.35, .6, 1.], np.float32)
    if 24.3 < t < 25.5: k = (t - 24.3) / 1.2; a = a + (2.2 * k ** 2.4 * raggio(.03 + .5 * k ** 3) + k ** 9) * np.array([.62, .82, 1.1], np.float32)
    if 25.5 <= t < 26.4: a = a + 1.2 * (1 - (t - 25.5) / .9) ** 2.2
    nero = np.clip(t / .9, 0, 1) * np.clip((41.4 - t) / .9, 0, 1)
    if 11.2 < t < 11.85: nero *= abs(t - 11.5) / .35 if abs(t - 11.5) < .35 else 1
    if 32.55 < t < 33.45: nero *= min(1, abs(t - 33.0) / .42)
    a = np.clip(a * vign * nero, 0, 1) ** (1 / 2.2)
    a = a + grane[g % 6] * (.35 + .65 * (1 - a)) * min(1, nero + .2)
    out = np.zeros((H, W, 3), np.uint8); q = (H - HV) // 2; out[q:q + HV] = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    for t0, t1, s_ in SOTTOTITOLI:
        k = bande(t, t0, t1, .18)
        if k > 0:
            o = Image.fromarray(out); ImageDraw.Draw(o).text((W / 2, H - q / 2), s_, font=font, fill=tuple(int(v * k) for v in (226, 231, 242)), anchor="mm"); out = np.asarray(o)
    return out

if __name__ == "__main__":
    cart, audio, usc = sys.argv[1:4]
    if "--solo" in sys.argv:
        k = sys.argv.index("--solo"); d = Path(sys.argv[k + 2]); d.mkdir(exist_ok=True)
        for g in map(int, sys.argv[k + 1].split(",")): Image.fromarray(fotogramma(cart, g)).save(d / f"{g:04d}.png")
        sys.exit()
    n = round(INIZI[-1] * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", audio,
        "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", usc], stdin=subprocess.PIPE)
    for g in range(n): ff.stdin.write(fotogramma(cart, g).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
