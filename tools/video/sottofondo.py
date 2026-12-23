"""Musica di sottofondo del tutorial: accordi lenti e morbidi (archi, pianoforte a note lunghe, violoncelli), senza
melodia, così non si sovrappone alla voce. Usa gli strumenti campionati di musica_orchestra.py (fluidsynth).

Uso: python tools/video/sottofondo.py <uscita.wav> <durata in secondi>
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musica_orchestra as mo  # noqa: E402

# re maggiore, un accordo ogni due battute (4 secondi a 120 battiti al minuto)
GIRO = [
    (50, [62, 66, 69]), (47, [62, 66, 71]), (43, [62, 67, 71]), (45, [61, 64, 69]),
    (50, [62, 66, 69]), (42, [61, 66, 69]), (43, [59, 62, 67]), (45, [61, 64, 69]),
]
PROG = {"archi": (1, 49), "piano": (0, 0), "celli": (2, 42)}


def compose(seconds: float) -> mo.Score:
    s = mo.Score()
    bars = int(seconds / 2) + 2
    for k in range(0, bars, 2):
        root, chord = GIRO[(k // 2) % len(GIRO)]
        b = k * 4
        giro = (k // 16) % 2           # ogni 32 secondi il pianoforte cambia disegno
        for m in chord:
            s.note(PROG["archi"][0], b, m, 8.2, 38, jitter=0)
        s.note(PROG["celli"][0], b, root, 8.0, 40, jitter=0)
        notes = [chord[0], chord[2], chord[1] + 12, chord[2]] if giro == 0 else [chord[1], chord[2], chord[0] + 12, chord[1] + 12]
        for i, m in enumerate(notes):
            s.note(PROG["piano"][0], b + i * 2, m, 2.6, 34)
        mo.pedal(s, PROG["piano"][0], b, b + 8)
    s.swell(PROG["archi"][0], 0, 8, 40, 96)
    return s


def main():
    out, seconds = sys.argv[1], float(sys.argv[2])
    mo.TOTAL = seconds
    with tempfile.TemporaryDirectory() as tmp:
        mid, wav = f"{tmp}/sottofondo.mid", f"{tmp}/sottofondo.wav"
        compose(seconds).save(mid, PROG)
        mo.render(mid, wav)
        x = mo.read_wav(wav)
    y = mo.master(x, wet=0.35)
    n = int(3 * mo.SR)
    y[:n] *= mo.np.linspace(0, 1, n)[:, None]
    mo.save(out, y)


if __name__ == "__main__":
    main()
