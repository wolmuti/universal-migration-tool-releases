"""Colonna sonora originale (sintesi con numpy) + voce. Uso: python audio.py it|en USCITA.wav"""
import subprocess, sys, wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from parlato import PARLATO

SR, DUR = 48000, 41.5
N = int(SR * DUR); rng = np.random.default_rng(7)
SCENE = [0, 5.5, 11.5, 19.0, 25.5, 33.0]
BATTUTE = PARLATO[sys.argv[1]]
mus, fx = np.zeros((N, 2)), np.zeros((N, 2))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
passa = lambda x, f, tipo="low", o=2: sosfilt(butter(o, np.array(f) / (SR / 2), tipo, output="sos"), x, axis=0)

def metti(dst, s, t, g=1., pan=0.):
    i = int(t * SR); j = max(0, -i); i = max(0, i); n = min(len(s) - j, N - i)
    if n > 0:
        a = (pan + 1) * np.pi / 4
        dst[i:i + n] += (s[j:j + n, None] if s.ndim == 1 else s[j:j + n]) * g * (np.array([np.cos(a), np.sin(a)]) * 1.414 if s.ndim == 1 else 1)

def inv(n, a, r):
    e = np.ones(n); a, r = int(a * SR), int(r * SR)
    e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2; return e

def archi(note, dur, lum=1400, a=1.2, r=1.6):
    n = int((dur + r) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2))
    for m in note:
        for c in range(2):
            for d in (-.09, -.03, .04, .1):
                f = hz(m + d + rng.uniform(-.02, .02)); ph = rng.uniform(0, 6.28) + 2 * np.pi * f * t + .004 * f / 5 * np.sin(2 * np.pi * 5 * t + rng.uniform(0, 6))
                out[:, c] += sum(np.sin(k * ph) / k for k in range(1, 8) if k * f < 9000) / 4
    return passa(out, lum) * inv(n, a, r)[:, None] / len(note) ** .6

def piano(m, dur=3.2, vel=1.):
    n = int(dur * SR); t = np.arange(n) / SR; f = hz(m); s = np.zeros(n)
    for k in range(1, 9):
        s += np.sin(2 * np.pi * f * k * np.sqrt(1 + .0004 * k * k) * t) * np.exp(-t * (1.0 + .55 * k) * (f / 330) ** .4) / k ** (1.5 - .3 * vel)
    s[:96] *= np.linspace(0, 1, 96); s[-2400:] *= np.linspace(1, 0, 2400); return s * vel

def colpo(dur=3., f0=95, f1=30, rumore=.35):
    t = np.arange(int(dur * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t * 9)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2) + passa(rng.standard_normal(len(t)), 500) * np.exp(-t * 7) * rumore * 3
    s[-4800:] *= np.linspace(1, 0, 4800); return np.tanh(s * 1.6)

def soffio(dur, picco=.7, f=(300, 5000), ris=1.):
    n = int(dur * SR); x = np.linspace(0, 1, n); e = np.where(x < picco, (x / picco) ** 2.2, ((1 - x) / (1 - picco)) ** 1.5); r = rng.standard_normal((n, 2))
    lo = passa(r, [f[0], f[0] * 3], "band"); hi = passa(r, [f[1] * .4, f[1]], "band"); return (lo * (1 - e)[:, None] + hi * e[:, None]) * e[:, None] * ris

def metallo(dur=1.2, base=1900, dec=9):
    t = np.arange(int(dur * SR)) / SR; return sum(np.sin(2 * np.pi * base * k * t + k) * np.exp(-t * dec * (1 + .4 * i)) / (i + 1) for i, k in enumerate((1, 1.51, 2.27, 2.94, 4.1)))

def campana(m, dur=2.):
    t = np.arange(int(dur * SR)) / SR; f = hz(m); s = np.sin(2 * np.pi * f * t + 1.5 * np.sin(2 * np.pi * f * 3.5 * t) * np.exp(-t * 6)) * np.exp(-t * 3); s[-4800:] *= np.linspace(1, 0, 4800); return s

# --- musica: re minore -> re maggiore quando si accende il computer nuovo
for t, d, note, lum, g in [
    (0, 5.5, (38, 45, 53, 57), 700, .20), (5.5, 3, (34, 46, 53, 58, 62), 1000, .22), (8.5, 3, (36, 48, 55, 60, 64), 1200, .22),
    (11.5, 2.5, (38, 50, 57, 62, 65), 1300, .22), (14, 2.4, (34, 46, 58, 62, 65), 1500, .23), (16.4, 2.6, (33, 45, 57, 61, 64), 1700, .23),
    (19, 1.7, (38, 50, 57, 62, 65, 69), 2200, .27), (20.7, 1.5, (34, 46, 58, 62, 65, 70), 2500, .28), (22.2, 1.5, (41, 53, 60, 65, 69, 72), 2800, .29), (23.7, 1.8, (36, 48, 60, 64, 67, 72), 3400, .31),
    (25.5, 2.5, (38, 50, 57, 62, 66, 69), 2600, .24), (28, 2.5, (43, 50, 59, 62, 67, 71), 2600, .24), (30.5, 2.5, (45, 52, 57, 61, 64, 69), 2800, .25),
    (33, 2.6, (35, 47, 54, 59, 62, 66), 2600, .27), (35.6, 2.2, (43, 50, 55, 59, 62, 67), 2800, .27), (37.8, 3.4, (38, 50, 57, 62, 66, 69, 74), 3000, .29)]:
    metti(mus, archi(note, d, lum, .25 if t >= 19 else .8, 1.2 if t < 37 else 1.6), t, g)
for t, m in [(1.0, 69), (1.75, 74), (2.5, 77), (3.75, 76), (4.5, 72), (5.5, 74), (6.25, 77), (7.0, 82), (7.75, 81), (8.5, 79), (9.25, 76), (10, 72), (10.75, 76)]:
    metti(mus, piano(m), t, .16, rng.uniform(-.4, .4)); metti(mus, piano(m - 12), t, .07)
for t, m in [(25.5, 74), (26.1, 78), (26.75, 81), (27.4, 86), (28, 83), (28.6, 79), (29.25, 83), (29.9, 86), (30.5, 85), (31.1, 81), (31.75, 88), (32.4, 85), (33.6, 78), (34.9, 83), (36.2, 79), (37.8, 86), (38.4, 81), (39, 90)]:
    metti(mus, piano(m), t, .15, rng.uniform(-.4, .4)); metti(mus, piano(m - 12), t, .08)
# ostinato e percussioni nella parte centrale
acc = {11.5: (50, 57, 62, 65), 14: (46, 53, 58, 65), 16.4: (45, 52, 57, 61), 19: (50, 57, 62, 69), 20.7: (46, 58, 62, 70), 22.2: (53, 57, 60, 69), 23.7: (48, 55, 60, 67)}
for i, t in enumerate(np.arange(11.5, 25.4, .1875)):
    a = acc[max(k for k in acc if k <= t + 1e-6)]; cre = .35 + .65 * (t - 11.5) / 14
    metti(mus, passa(piano(a[(i * 3) % 4] + 12, .7, 1.2), 2600 + 2500 * cre), t, .10 * cre, .5 * (-1) ** i)
    if i % 4 == 0 and t > 14: metti(mus, colpo(.7, 80, 42, .2), t, .16 * cre)
    if t > 19 and i % 2: n = int(.05 * SR); metti(mus, passa(rng.standard_normal(n), 6000, "high") * np.exp(-np.arange(n) / 400), t, .05, .3)

# --- effetti
n = int(5.6 * SR); t = np.arange(n) / SR; ronzio = (np.sin(2 * np.pi * 50 * t) + .5 * np.sin(2 * np.pi * 100 * t)) * .02 + passa(rng.standard_normal(n), 300) * .06
metti(fx, ronzio * inv(n, 1, 1.5), 0, .5)
metti(fx, metallo(.12, 2600, 60), .88, .10); metti(fx, colpo(.6, 140, 60, .1), .9, .22)          # accensione
metti(fx, passa(rng.standard_normal(int(.35 * SR)), [1500, 7000], "band") * np.linspace(1, 0, int(.35 * SR)), .92, .05)
metti(fx, soffio(1.5, .75), 4.9, .30)
for t0 in (.45, .65, .9, 1.4, 1.65, 2.2, 2.45, 2.6, 2.8, 3.05, 3.3, 3.55, 3.8, 4.05): metti(fx, soffio(.65, .35, (500, 4200)), 5.5 + t0, .11, 0); metti(fx, campana(rng.choice([74, 77, 81, 86, 89])), 5.5 + t0, .028, rng.uniform(-.7, .7))
metti(fx, soffio(1.6, .8), 10.5, .30)
for i in range(16): metti(fx, campana([74, 77, 81, 84][i % 4] + 12 * (i // 8)), 11.5 + max(.2, -.7 + i * .165 + 1.8), .035, rng.uniform(-.5, .5))
metti(fx, soffio(.7, .85), 14.6, .20); metti(fx, colpo(1.6, 130, 38, .7), 15.25, .5)                # coperchio
metti(fx, metallo(.5, 1300, 16), 16.33, .14); metti(fx, metallo(.9, 2100, 11), 16.36, .12); metti(fx, colpo(3, 100, 28, .5), 16.36, .65)   # lucchetto
metti(fx, soffio(1.7, .12, (200, 3000)), 16.36, .22)
metti(fx, soffio(1.5, .85), 17.8, .32)
for k, tp in enumerate((1.75, 2.75, 3.5)): metti(fx, soffio(1.1, .5, (250, 6000)), 19 + tp - .45, .24); metti(fx, colpo(2, 110, 34, .3), 19 + tp + .08, .32); metti(fx, campana(74 + 5 * k), 19 + tp, .06)
metti(fx, soffio(2.6, .96, (300, 9000)), 23.0, .42); metti(fx, colpo(4, 80, 26, .3), 25.5, .75)
for i in range(16): metti(fx, campana([74, 78, 81, 86, 90][i % 5], 1.4), max(25.6, 25.5 - .75 + i * .2 + 1.65), .035, rng.uniform(-.6, .6))
metti(fx, campana(86), 28.95, .10); metti(fx, campana(93), 29.08, .08)                             # finestra "Importazione completata"
metti(fx, soffio(1.3, .85), 31.8, .32); metti(fx, colpo(4, 90, 27, .4), 33.05, .8); metti(fx, soffio(1.1, .5, (400, 7000)), 33.9, .22)
metti(fx, campana(81), 35.4, .05); metti(fx, campana(86), 36.6, .08); metti(fx, campana(90), 36.75, .06)

# --- riverbero, voce, missaggio
n = int(3 * SR); ir = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR * 2.4)[:, None]; ir = passa(passa(ir, 5500), 180, "high"); ir /= np.sqrt((ir ** 2).sum(0))
river = lambda x: np.stack([fftconvolve(x[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
letto = mus + .38 * river(mus) + fx + .30 * river(fx)
voce = np.zeros(N); guida = np.zeros(N)
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(Path(__file__).parent / f"voce/{sys.argv[1]}.mp3"), "-ar", str(SR), "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
v = passa(np.frombuffer(pcm, np.float32).astype(float), 75, "high"); v *= .125 / np.sqrt((v[np.abs(v) > .02] ** 2).mean())
for i, (a, b, t0, _) in enumerate(BATTUTE):
    prima = (a - BATTUTE[i - 1][1]) / 2 if i else 0; dopo = (BATTUTE[i + 1][0] - b) / 2 if i + 1 < len(BATTUTE) else .1
    a1, b1 = a - min(.05, prima), b + min(.14, dopo); q = v[int(a1 * SR):int(b1 * SR)].copy()
    forte = q[np.abs(q) > .02]; q *= (.125 / np.sqrt((forte ** 2).mean())) ** .8   # frasi tutte allo stesso livello
    q[:480] *= np.linspace(0, 1, 480); q[-1920:] *= np.linspace(1, 0, 1920)
    p = int((t0 - (a - a1)) * SR); voce[p:p + len(q)] += q; guida[p:p + len(q)] = 1
k = int(.35 * SR); guida = np.clip(fftconvolve(guida, np.hanning(k) / np.hanning(k).sum(), "same"), 0, 1)
v2 = np.stack([voce, voce], 1); v2 = v2 + .07 * river(v2)
x = np.arange(N) / SR
tot = letto * .62 * (1 - .6 * guida)[:, None]; tot *= np.clip(x / .4, 0, 1)[:, None] * np.clip((DUR - x) / 1.6, 0, 1)[:, None] ** 1.3
tot += v2 * 1.6 * np.clip((DUR - x) / .15, 0, 1)[:, None]
tot = np.tanh(tot * 1.15); tot *= .89 / np.abs(tot).max()
with wave.open(sys.argv[2], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((tot * 32767).astype("<i2").tobytes())
db = lambda q: 20 * np.log10(np.sqrt((q ** 2).mean()) + 1e-9)
for a, b, t0, _ in BATTUTE:
    z = slice(int(t0 * SR), int((t0 + b - a) * SR)); print(f"{t0:5.2f}s: voce {db(v2[z] * 1.6):.1f} dB, sottofondo {db(letto[z] * .62 * .4):.1f} dB")
