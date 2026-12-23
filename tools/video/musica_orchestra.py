"""Musica del video promozionale suonata con strumenti campionati veri (pianoforte a coda, archi, arpa).

Uso: python tools/video/musica_orchestra.py <proposta> <file.wav>      proposta: elegante | dinamica
Serve: mido, numpy, scipy, fluidsynth e il SoundFont MuseScore_General (pacchetti fluidsynth e
musescore-general-soundfont: licenza MIT, campioni di pianoforte di pubblico dominio e archi CC0).

Brani originali scritti qui come una partitura (MIDI) a 120 BPM, una battuta = 2 secondi, con le parti allineate alle
scene di video.html: intro 0–8 s · strofa 8–24 s · ritornello 24–56 s (seconda metà più piena) · pausa 56–62 s ·
finale 62–68 s · accordo conclusivo 68–75 s.
- elegante: Re maggiore, pianoforte con arpeggio della mano sinistra e melodia, archi che entrano nel ritornello,
  basso che scende per gradi (Re, Do#, Si, La, Sol, Fa#, Mi, La).
- dinamica: Fa maggiore, arpa in crome, pizzicato degli archi, archi legati, melodia al pianoforte raddoppiata dai
  violini nel ritornello, timpani in crescendo prima degli stacchi.
"""
import os
import subprocess
import sys
import tempfile
import wave

import mido
import numpy as np
from scipy import signal

SF = "/usr/share/sounds/sf3/MuseScore_General.sf3"
SR = 44100
TPB = 480
BEATS = 4            # per battuta
TOTAL = 75.0
RNG = np.random.default_rng(7)

# struttura: per ogni battuta (sezione, indice dell'accordo nel giro di 8)
PLAN = ([("intro", i) for i in range(4)] + [("strofa", i) for i in range(8)] + [("rit1", i) for i in range(8)]
        + [("rit2", i) for i in range(8)])

PROPOSTE = {
    "elegante": {
        # mano sinistra: quattro note dal basso verso l'alto
        "chords": [[50, 57, 62, 66], [49, 57, 61, 64], [47, 54, 57, 62], [45, 52, 57, 61],
                   [43, 50, 54, 59], [42, 50, 54, 57], [40, 47, 50, 55], [45, 52, 57, 61]],
        "sus": [45, 52, 57, 62],                       # La sospeso nella prima metà dell'ultima battuta
        "end": [38, 45, 50, 54, 57, 61, 64],           # Re maggiore con la nona
        "pausa": [2, 3, 4], "finale": [5, 6, 7],
        "mel": {
            "base": {0: [(0, 81, 2), (2, 78, 1), (3, 79, 1)], 1: [(0, 81, 3), (3, 76, 1)],
                     2: [(0, 78, 2), (2, 74, 1), (3, 76, 1)], 3: [(0, 73, 4)],
                     4: [(0, 71, 1), (1, 74, 1), (2, 78, 2)], 5: [(0, 81, 1), (1, 79, 1), (2, 78, 2)],
                     6: [(0, 79, 1), (1, 78, 1), (2, 76, 1), (3, 74, 1)], 7: [(0, 76, 2), (2, 73, 2)]},
            "alta": {0: [(0, 78, .5), (.5, 81, .5), (1, 86, 2), (3, 85, 1)], 1: [(0, 88, 2), (2, 85, 1), (3, 81, 1)],
                     2: [(0, 86, 3), (3, 83, 1)], 3: [(0, 81, 2), (2, 78, 1), (3, 81, 1)],
                     4: [(0, 83, 3), (3, 81, .5), (3.5, 79, .5)], 5: [(0, 78, 2), (2, 81, 2)],
                     6: [(0, 79, 1), (1, 83, 1), (2, 88, 1), (3, 86, 1)], 7: [(0, 85, 4)]},
            "pausa": {2: [(0, 83, 2), (2, 81, 2)], 3: [(0, 78, 4)], 4: [(0, 79, 2), (2, 81, 2)]},
            "finale": {5: [(0, 81, 1), (1, 86, 1), (2, 90, 2)], 6: [(0, 88, 2), (2, 86, 1), (3, 83, 1)],
                       7: [(0, 85, 4)]},
            "end": [(0, 86, 8)],
        },
        "style": "pianoforte",
    },
    "dinamica": {
        "chords": [[41, 48, 52, 57], [38, 45, 50, 53], [46, 53, 57, 62], [48, 55, 60, 64],
                   [45, 52, 55, 60], [38, 45, 48, 53], [43, 50, 53, 58], [48, 55, 60, 64]],
        "sus": [48, 55, 60, 65],
        "end": [41, 48, 52, 55, 57, 60, 64],
        "pausa": [4, 1, 2], "finale": [5, 6, 7],
        "mel": {
            "base": {0: [(0, 72, 1), (1, 76, 1), (2, 79, 1.5), (3.5, 77, .5)], 1: [(0, 76, 2), (2, 74, 1), (3, 72, 1)],
                     2: [(0, 74, 1), (1, 77, 1), (2, 81, 1.5), (3.5, 79, .5)], 3: [(0, 79, 2), (2, 76, 2)],
                     4: [(0, 76, 1), (1, 79, 1), (2, 84, 2)], 5: [(0, 81, 1.5), (1.5, 79, .5), (2, 77, 2)],
                     6: [(0, 74, 1), (1, 77, 1), (2, 82, 1), (3, 81, 1)], 7: [(0, 79, 4)]},
            "alta": {0: [(0, 84, 1), (1, 88, 1), (2, 91, 1.5), (3.5, 89, .5)], 1: [(0, 88, 2), (2, 86, 1), (3, 84, 1)],
                     2: [(0, 86, 1), (1, 89, 1), (2, 93, 1.5), (3.5, 91, .5)], 3: [(0, 91, 2), (2, 88, 2)],
                     4: [(0, 88, 2), (2, 84, 1), (3, 86, 1)], 5: [(0, 89, 2), (2, 88, 1), (3, 86, 1)],
                     6: [(0, 86, 1), (1, 82, 1), (2, 86, 1), (3, 89, 1)], 7: [(0, 88, 4)]},
            "pausa": {4: [(0, 76, 4)], 1: [(0, 77, 2), (2, 76, 2)], 2: [(0, 74, 4)]},
            "finale": {5: [(0, 81, 1), (1, 84, 1), (2, 89, 2)], 6: [(0, 86, 2), (2, 82, 1), (3, 86, 1)],
                       7: [(0, 88, 4)]},
            "end": [(0, 81, 8)],
        },
        "style": "orchestra",
    },
}

# canali MIDI e strumenti General MIDI
CH = {"piano": (0, 0), "archi": (1, 48), "celli": (2, 42), "violini": (3, 49), "arpa": (4, 46), "pizz": (5, 45),
      "timpani": (6, 47)}
DYN = {"intro": 46, "strofa": 56, "rit1": 64, "rit2": 74, "pausa": 54, "finale": 84, "end": 70}


class Score:
    def __init__(self):
        self.ev = []        # (tempo in battiti, priorità, messaggio)

    def note(self, ch, beat, m, dur, vel, jitter=0.02):
        b = max(0.0, beat + (RNG.uniform(-jitter, jitter) if jitter else 0))
        v = int(np.clip(vel + RNG.integers(-5, 6), 1, 127))
        self.ev.append((b, 1, mido.Message("note_on", channel=ch, note=int(m), velocity=v)))
        self.ev.append((b + dur, 0, mido.Message("note_off", channel=ch, note=int(m), velocity=0)))

    def cc(self, ch, beat, ctl, val):
        self.ev.append((max(0.0, beat), 0, mido.Message("control_change", channel=ch, control=ctl, value=int(np.clip(val, 0, 127)))))

    def swell(self, ch, b0, b1, v0, v1, steps=16):
        for k in range(steps + 1):
            self.cc(ch, b0 + (b1 - b0) * k / steps, 11, v0 + (v1 - v0) * k / steps)

    def save(self, path, programs=None):
        mid = mido.MidiFile(ticks_per_beat=TPB)
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))
        for ch, prog in (programs or CH).values():
            if ch == 9:          # batteria: nessun cambio di programma
                continue
            tr.append(mido.Message("program_change", channel=ch, program=prog))
            tr.append(mido.Message("control_change", channel=ch, control=91, value=0))   # riverbero interno spento
            tr.append(mido.Message("control_change", channel=ch, control=93, value=0))
            tr.append(mido.Message("control_change", channel=ch, control=7, value=100))
            tr.append(mido.Message("control_change", channel=ch, control=11, value=100))
        last = 0
        for b, _, msg in sorted(self.ev, key=lambda e: (e[0], e[1])):
            tick = int(round(b * TPB))
            tr.append(msg.copy(time=tick - last))
            last = tick
        mid.save(path)


def pedal(s, ch, b0, b1):
    s.cc(ch, b0 + 0.06, 64, 127)
    s.cc(ch, b1 - 0.04, 64, 0)


def compose(name):
    P = PROPOSTE[name]
    s = Score()
    plan = list(PLAN) + [("pausa", i) for i in P["pausa"]] + [("finale", i) for i in P["finale"]]
    pi, ar, ce, vi, hp, pz, ti = (CH[k][0] for k in ("piano", "archi", "celli", "violini", "arpa", "pizz", "timpani"))
    for ch in (ar, ce, vi):
        s.cc(ch, 0, 11, 0)
    for bar, (sec, idx) in enumerate(plan):
        b0 = bar * BEATS
        lh = P["chords"][idx]
        dyn = DYN[sec]
        pedal(s, pi, b0, b0 + BEATS)
        # accompagnamento in crome (arpeggio a onda), in semiminime nell'intro
        pattern = [0, 1, 2, 3, 2, 1, 2, 3]
        if sec == "intro" and bar < 2:
            steps = [(k, [0, 2, 3, 2][k]) for k in range(4)]
            unit = 1.0
        else:
            steps = list(enumerate(pattern))
            unit = 0.5
        for k, j in steps:
            notes = P["sus"] if idx == 7 and k * unit < 2 and sec != "intro" else lh
            vel = dyn - 8 + (10 if k == 0 else 4 if k * unit == 2 else 0) - 6 * (j == 3)
            if P["style"] == "orchestra" and sec not in ("intro", "pausa"):
                s.note(hp, b0 + k * unit, notes[j] + 12, 1.5, vel - 6)
                if k % 2 == 0:
                    s.note(pi, b0 + k * unit, notes[j], unit * 0.9, vel - 22)
            else:
                s.note(pi, b0 + k * unit, notes[j], unit * 0.95, vel - 4)
        if sec in ("rit2", "finale"):                                  # ottava grave sul primo tempo
            s.note(pi, b0, lh[0] - 12, 3.8, dyn - 10, jitter=0)
        # melodia
        mel = {"strofa": "base", "rit1": "base", "rit2": "alta", "pausa": "pausa", "finale": "finale"}.get(sec)
        if mel and idx in P["mel"][mel]:
            for beat, m, d in P["mel"][mel][idx]:
                v = dyn + 6 + (4 if beat == 0 else 0)
                s.note(pi, b0 + beat, m, d * 0.98, v, jitter=0.025)
                if sec in ("rit2", "finale"):
                    s.note(pi, b0 + beat + 0.01, m - 12, d * 0.98, v - 16, jitter=0)
                if P["style"] == "orchestra" and sec in ("rit2", "finale"):
                    s.note(vi, b0 + beat, m - 12, d, 70)
        # archi
        if sec in ("rit1", "rit2", "pausa", "finale") or (sec == "strofa" and P["style"] == "orchestra"):
            top = 12 if sec in ("rit2", "finale") else 0
            voices = [lh[1], lh[2], lh[3]] if idx != 7 else [P["sus"][1], P["sus"][2], P["sus"][3]]
            for m in voices:
                s.note(ar, b0, m + top, BEATS * 0.98, 72, jitter=0)
            s.note(ce, b0, lh[0] - 12, BEATS * 0.98, 70, jitter=0)
            lvl = {"strofa": 50, "rit1": 62, "rit2": 82, "pausa": 48, "finale": 100}[sec]
            s.swell(ar, b0, b0 + 2, lvl - 12, lvl)
            s.swell(ar, b0 + 2, b0 + 4, lvl, lvl - 6)
            s.swell(ce, b0, b0 + 4, lvl - 8, lvl)
            if P["style"] == "orchestra" and sec in ("rit2", "finale"):
                s.cc(vi, b0, 11, lvl)
        # pizzicato dei bassi (proposta dinamica)
        if P["style"] == "orchestra" and sec in ("strofa", "rit1", "rit2", "finale"):
            for k, off in enumerate([0, 0, 1, 0]):
                s.note(pz, b0 + k, lh[0] - 12 + [0, 0, 7, 12][k] * off + [0, 12, 0, 0][k], 0.5, dyn + 4 - 6 * (k % 2))
    # timpani e crescendo prima degli stacchi (proposta dinamica)
    if P["style"] == "orchestra":
        for at in (12, 31):
            start = at * BEATS - 4
            for k in range(32):                      # rullo sulla tonica (Fa2)
                s.note(ti, start + k / 8, P["chords"][0][0], 0.12, 30 + k * 2, jitter=0)
    # accordo finale
    endbar = len(plan)
    b0 = endbar * BEATS
    s.cc(pi, b0 - 0.04, 64, 0)
    s.cc(pi, b0 + 0.05, 64, 127)
    for k, m in enumerate(P["end"]):
        s.note(pi, b0 + k * 0.09, m, 12, DYN["end"] - 2 * k, jitter=0)
    for _beat, m, d in P["mel"]["end"]:
        s.note(pi, b0 + 0.7, m, d, 72, jitter=0)
    for m in P["end"][1:4]:
        s.note(ar, b0, m + 12, 10, 70, jitter=0)
    s.note(ce, b0, P["end"][0] - 12, 10, 70, jitter=0)
    s.swell(ar, b0, b0 + 3, 90, 70)
    s.swell(ar, b0 + 3, b0 + 12, 70, 0)
    s.swell(ce, b0, b0 + 12, 85, 0)
    s.cc(pi, b0 + 13.5, 64, 0)
    return s


# ---------- resa audio ----------
def render(midi_path, wav_path):
    subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.5", "-r", str(SR), "-F", wav_path,
                    SF, midi_path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def read_wav(path):
    with wave.open(path) as w:
        d = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels())
    return d.astype(float) / 32768


def hall(seconds, seed):
    r = np.random.default_rng(seed)
    t = np.arange(int(seconds * SR)) / SR
    lo = signal.sosfilt(signal.butter(2, 3500, fs=SR, output="sos"), r.standard_normal(len(t)))
    hi = signal.sosfilt(signal.butter(2, 3500, "high", fs=SR, output="sos"), r.standard_normal(len(t)))
    ir = lo * np.exp(-t * 2.1) + 0.35 * hi * np.exp(-t * 5)
    ir *= np.minimum(1, t / 0.04)                 # prime riflessioni più morbide
    ir[: int(0.022 * SR)] = 0
    return ir / np.sqrt(np.sum(ir ** 2))


def convolve(x, ir):
    nfft = 1 << (len(x) + len(ir) - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[: len(x)]


def master(x, wet=0.28):
    n = int(TOTAL * SR)
    x = np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]
    wetL = convolve(x[:, 0], hall(3.2, 1))
    wetR = convolve(x[:, 1], hall(3.2, 2))
    y = x + wet * np.stack([wetL, wetR], axis=1)
    y = signal.sosfilt(signal.butter(2, 28, "high", fs=SR, output="sos"), y, axis=0)
    fo = int(4.0 * SR)
    y[-fo:] *= (np.linspace(1, 0, fo) ** 1.5)[:, None]
    return y / np.max(np.abs(y)) * 0.9


def save(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "elegante"
    out = sys.argv[2] if len(sys.argv) > 2 else f"musica_{name}.wav"
    with tempfile.TemporaryDirectory() as tmp:
        mid = os.path.join(tmp, "brano.mid")
        raw = os.path.join(tmp, "grezzo.wav")
        compose(name).save(mid)
        render(mid, raw)
        save(out, master(read_wav(raw)))
